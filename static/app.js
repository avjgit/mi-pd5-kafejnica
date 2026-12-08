"use strict";

const menuContainer = document.getElementById("edienkarte-saturs");
const orderForm = document.getElementById("pasutijuma-forma");
const customerInput = document.getElementById("klients");
const totalLabel = document.getElementById("kopsumma");
const orderMessage = document.getElementById("pasutijuma-pazinojums");
const statusForm = document.getElementById("statusa-forma");
const orderNumberInput = document.getElementById("pasutijuma-numurs");
const statusResult = document.getElementById("statusa-rezultats");

let menuItems = [];
let confirmationTimer;

function formatPrice(cents) {
    const amount = (cents / 100).toLocaleString("lv-LV", {
        minimumFractionDigits: 2,
        maximumFractionDigits: 2
    });
    return `${amount} €`;
}

function showMessage(element, text, kind) {
    element.textContent = text;
    element.hidden = !text;
    element.className = text ? `message message-${kind}` : "message";
}

async function readApiResponse(response) {
    let data;
    try {
        data = await response.json();
    } catch (error) {
        throw new Error("Neizdevās nolasīt servera atbildi.");
    }

    if (!response.ok) {
        const message = data && data.kluda
            ? data.kluda
            : "Pieprasījumu neizdevās izpildīt.";
        const apiError = new Error(message);
        apiError.status = response.status;
        throw apiError;
    }

    return data;
}

function renderMenu(items) {
    menuItems = items;
    menuContainer.replaceChildren();

    if (items.length === 0) {
        const emptyMessage = document.createElement("p");
        emptyMessage.className = "muted";
        emptyMessage.textContent = "Pašlaik nav pieejamu ēdienu.";
        menuContainer.append(emptyMessage);
        updateTotal();
        return;
    }

    const categories = new Map();
    for (const item of items) {
        if (!categories.has(item.kategorija)) {
            categories.set(item.kategorija, []);
        }
        categories.get(item.kategorija).push(item);
    }

    for (const [category, categoryItems] of categories) {
        const categorySection = document.createElement("section");
        categorySection.className = "menu-category";

        const heading = document.createElement("h3");
        heading.textContent = category;
        categorySection.append(heading);

        const list = document.createElement("div");
        list.className = "menu-list";

        for (const item of categoryItems) {
            const row = document.createElement("article");
            row.className = "menu-item";

            const details = document.createElement("div");
            const name = document.createElement("p");
            name.className = "menu-item-name";
            name.textContent = item.nosaukums;

            const price = document.createElement("p");
            price.className = "menu-item-price";
            price.textContent = formatPrice(item.cena_centi);
            details.append(name, price);

            const quantityLabel = document.createElement("label");
            quantityLabel.className = "quantity-label";
            quantityLabel.textContent = "Daudzums";

            const quantityInput = document.createElement("input");
            quantityInput.className = "quantity-input";
            quantityInput.type = "number";
            quantityInput.min = "0";
            quantityInput.max = "10";
            quantityInput.step = "1";
            quantityInput.value = "0";
            quantityInput.inputMode = "numeric";
            quantityInput.dataset.id = String(item.id);
            quantityInput.setAttribute("aria-label", `Daudzums: ${item.nosaukums}`);
            quantityLabel.append(quantityInput);

            row.append(details, quantityLabel);
            list.append(row);
        }

        categorySection.append(list);
        menuContainer.append(categorySection);
    }

    updateTotal();
}

function selectedLines() {
    const lines = [];
    for (const input of menuContainer.querySelectorAll(".quantity-input")) {
        const quantity = input.valueAsNumber;
        if (Number.isInteger(quantity) && quantity > 0) {
            lines.push({
                ediena_id: Number(input.dataset.id),
                daudzums: quantity
            });
        }
    }
    return lines;
}

function updateTotal() {
    const pricesById = new Map(menuItems.map((item) => [item.id, item.cena_centi]));
    const total = selectedLines().reduce((sum, line) => {
        return sum + line.daudzums * pricesById.get(line.ediena_id);
    }, 0);
    totalLabel.textContent = `Kopā: ${formatPrice(total)}`;
}

async function loadMenu() {
    try {
        const response = await fetch("/api/edieni");
        const items = await readApiResponse(response);
        if (!Array.isArray(items)) {
            throw new Error("Servera ēdienkartes atbilde nav derīga.");
        }
        renderMenu(items);
    } catch (error) {
        const message = document.createElement("p");
        message.className = "message message-error";
        message.setAttribute("role", "alert");
        message.textContent = error instanceof TypeError
            ? "Neizdevās ielādēt ēdienkarti. Pārbaudi savienojumu ar serveri."
            : error.message;
        menuContainer.replaceChildren(message);
    }
}

menuContainer.addEventListener("input", (event) => {
    if (event.target.matches(".quantity-input")) {
        updateTotal();
        showMessage(orderMessage, "", "");
    }
});

orderForm.addEventListener("submit", async (event) => {
    event.preventDefault();
    showMessage(orderMessage, "", "");

    const quantityInputs = menuContainer.querySelectorAll(".quantity-input");
    for (const input of quantityInputs) {
        if (!input.checkValidity()) {
            input.reportValidity();
            return;
        }
    }

    const lines = selectedLines();
    if (lines.length === 0) {
        showMessage(orderMessage, "Izvēlies vismaz vienu ēdienu.", "error");
        return;
    }

    const submitButton = orderForm.querySelector('button[type="submit"]');
    submitButton.disabled = true;
    submitButton.textContent = "Nosūta…";

    try {
        const response = await fetch("/api/pasutijumi", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({
                klients: customerInput.value,
                rindas: lines
            })
        });
        const order = await readApiResponse(response);

        showMessage(
            orderMessage,
            `Pasūtījums Nr. ${order.id} pieņemts. Kopā ${formatPrice(order.kopsumma_centi)}.`,
            "success"
        );
        customerInput.value = "";
        for (const input of quantityInputs) {
            input.value = "0";
        }
        updateTotal();

        window.clearTimeout(confirmationTimer);
        confirmationTimer = window.setTimeout(() => {
            showMessage(orderMessage, "", "");
        }, 5000);
    } catch (error) {
        const message = error instanceof TypeError
            ? "Neizdevās nosūtīt pasūtījumu. Pārbaudi savienojumu ar serveri."
            : error.message;
        showMessage(orderMessage, message, "error");
    } finally {
        submitButton.disabled = false;
        submitButton.textContent = "Pasūtīt";
    }
});

function renderOrderStatus(order) {
    statusResult.replaceChildren();

    const summary = document.createElement("p");
    summary.className = "status-summary";
    const customer = document.createElement("strong");
    customer.textContent = `Pasūtījums Nr. ${order.id}`;
    summary.append(customer, document.createTextNode(` · ${order.klients} · Statuss: ${order.statuss}`));
    statusResult.append(summary);

    const list = document.createElement("ul");
    list.className = "status-lines";
    for (const line of order.rindas) {
        const item = document.createElement("li");
        item.textContent = `${line.nosaukums} — ${line.daudzums} × ${formatPrice(line.cena_centi)}`;
        list.append(item);
    }
    statusResult.append(list);

    const total = document.createElement("p");
    total.className = "status-total";
    total.textContent = `Kopā: ${formatPrice(order.kopsumma_centi)}`;
    statusResult.append(total);
}

statusForm.addEventListener("submit", async (event) => {
    event.preventDefault();
    statusResult.replaceChildren();

    if (!orderNumberInput.checkValidity()) {
        orderNumberInput.reportValidity();
        return;
    }

    const orderNumber = Number(orderNumberInput.value);
    if (!Number.isInteger(orderNumber) || orderNumber < 1) {
        statusResult.textContent = "Ievadi derīgu pasūtījuma numuru.";
        return;
    }

    try {
        const response = await fetch(`/api/pasutijumi/${encodeURIComponent(orderNumber)}`);
        const order = await readApiResponse(response);
        renderOrderStatus(order);
    } catch (error) {
        if (error.status === 404) {
            statusResult.textContent = "Pasūtījums nav atrasts";
        } else {
            statusResult.textContent = error instanceof TypeError
                ? "Neizdevās pārbaudīt pasūtījumu. Pārbaudi savienojumu ar serveri."
                : error.message;
        }
    }
});

loadMenu();
