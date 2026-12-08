import sqlite3
from contextlib import contextmanager
from pathlib import Path

from flask import Flask, jsonify, request, send_from_directory


BASE_DIR = Path(__file__).resolve().parent
STATIC_DIR = BASE_DIR / "static"

app = Flask(__name__)
app.config["KAFEJNICA_DB"] = str(BASE_DIR / "kafejnica.db")

STATUSI = ("jauns", "gatavo", "gatavs", "izsniegts")


@contextmanager
def db_savienojums():
    db_cels = Path(app.config["KAFEJNICA_DB"])
    jauna_datubaze = not db_cels.exists()
    db = sqlite3.connect(str(db_cels))
    db.row_factory = sqlite3.Row
    db.execute("PRAGMA foreign_keys = ON")

    try:
        if jauna_datubaze:
            db.executescript((BASE_DIR / "shema.sql").read_text(encoding="utf-8"))
            db.executescript((BASE_DIR / "sakuma_dati.sql").read_text(encoding="utf-8"))
            db.commit()
        yield db
    finally:
        db.close()


def kludas_atbilde(teksts, statuss):
    return jsonify({"kluda": teksts}), statuss


def pasutijuma_dati(db, pasutijuma_id):
    pasutijums = db.execute(
        "SELECT id, klients, statuss, izveidots "
        "FROM pasutijumi WHERE id = ?",
        (pasutijuma_id,),
    ).fetchone()
    if pasutijums is None:
        return None

    rindas = db.execute(
        "SELECT e.nosaukums, pr.daudzums, pr.cena_centi "
        "FROM pasutijuma_rindas AS pr "
        "JOIN edieni AS e ON e.id = pr.ediena_id "
        "WHERE pr.pasutijuma_id = ? "
        "ORDER BY pr.id",
        (pasutijuma_id,),
    ).fetchall()
    rindas_dati = [
        {
            "nosaukums": rinda["nosaukums"],
            "daudzums": rinda["daudzums"],
            "cena_centi": rinda["cena_centi"],
        }
        for rinda in rindas
    ]

    return {
        "id": pasutijums["id"],
        "klients": pasutijums["klients"],
        "statuss": pasutijums["statuss"],
        "izveidots": pasutijums["izveidots"],
        "rindas": rindas_dati,
        "kopsumma_centi": sum(
            rinda["daudzums"] * rinda["cena_centi"] for rinda in rindas_dati
        ),
    }


@app.get("/")
def sakne():
    return send_from_directory(STATIC_DIR, "index.html")


@app.get("/style.css")
def style_css():
    return send_from_directory(STATIC_DIR, "style.css")


@app.get("/app.js")
def app_js():
    return send_from_directory(STATIC_DIR, "app.js")


@app.get("/api/edieni")
def get_edieni():
    with db_savienojums() as db:
        edieni = db.execute(
            "SELECT id, nosaukums, kategorija, cena_centi "
            "FROM edieni WHERE pieejams = ? "
            "ORDER BY kategorija ASC, cena_centi ASC",
            (1,),
        ).fetchall()
        return jsonify(
            [
                {
                    "id": ediens["id"],
                    "nosaukums": ediens["nosaukums"],
                    "kategorija": ediens["kategorija"],
                    "cena_centi": ediens["cena_centi"],
                }
                for ediens in edieni
            ]
        )


@app.post("/api/pasutijumi")
def izveidot_pasutijumu():
    dati = request.get_json(silent=True)
    if not isinstance(dati, dict):
        return kludas_atbilde("Pieprasījuma dati nav derīgs JSON objekts.", 400)

    klients = dati.get("klients")
    if not isinstance(klients, str):
        return kludas_atbilde("Jānorāda klienta vārds.", 400)
    klients = klients.strip()
    if not klients:
        return kludas_atbilde("Klienta vārds nedrīkst būt tukšs.", 400)
    if len(klients) > 40:
        return kludas_atbilde("Klienta vārds nedrīkst pārsniegt 40 rakstzīmes.", 400)

    rindas = dati.get("rindas")
    if not isinstance(rindas, list) or not rindas:
        return kludas_atbilde("Pasūtījumā jābūt vismaz vienai rindai.", 400)

    daudzumi = {}
    with db_savienojums() as db:
        for rinda in rindas:
            if not isinstance(rinda, dict):
                return kludas_atbilde("Katrai pasūtījuma rindai jābūt objektam.", 400)

            ediena_id = rinda.get("ediena_id")
            daudzums = rinda.get("daudzums")
            if (
                not isinstance(ediena_id, int)
                or isinstance(ediena_id, bool)
                or ediena_id <= 0
            ):
                return kludas_atbilde("Ēdiena numurs nav derīgs.", 400)
            if (
                not isinstance(daudzums, int)
                or isinstance(daudzums, bool)
                or not 1 <= daudzums <= 10
            ):
                return kludas_atbilde("Daudzumam jābūt veselam skaitlim no 1 līdz 10.", 400)

            ediens = db.execute(
                "SELECT cena_centi FROM edieni WHERE id = ? AND pieejams = ?",
                (ediena_id, 1),
            ).fetchone()
            if ediens is None:
                return kludas_atbilde(
                    "Ēdiens neeksistē vai nav pieejams.", 400
                )

            daudzumi[ediena_id] = daudzumi.get(ediena_id, 0) + daudzums
            if daudzumi[ediena_id] > 10:
                return kludas_atbilde(
                    "Apvienotais ēdiena daudzums nedrīkst pārsniegt 10.", 400
                )

        pasutijuma_rindas = []
        for ediena_id, daudzums in daudzumi.items():
            ediens = db.execute(
                "SELECT cena_centi FROM edieni WHERE id = ? AND pieejams = ?",
                (ediena_id, 1),
            ).fetchone()
            if ediens is None:
                return kludas_atbilde(
                    "Ēdiens neeksistē vai nav pieejams.", 400
                )
            pasutijuma_rindas.append((ediena_id, daudzums, ediens["cena_centi"]))

        kopsumma = sum(
            daudzums * cena_centi
            for _, daudzums, cena_centi in pasutijuma_rindas
        )

        with db:
            kursors = db.execute(
                "INSERT INTO pasutijumi (klients, statuss) VALUES (?, ?)",
                (klients, "jauns"),
            )
            pasutijuma_id = kursors.lastrowid
            for ediena_id, daudzums, cena_centi in pasutijuma_rindas:
                db.execute(
                    "INSERT INTO pasutijuma_rindas "
                    "(pasutijuma_id, ediena_id, daudzums, cena_centi) "
                    "VALUES (?, ?, ?, ?)",
                    (pasutijuma_id, ediena_id, daudzums, cena_centi),
                )

    return (
        jsonify(
            {
                "id": pasutijuma_id,
                "klients": klients,
                "statuss": "jauns",
                "kopsumma_centi": kopsumma,
            }
        ),
        201,
    )


@app.get("/api/pasutijumi/<int:pasutijuma_id>")
def get_pasutijums(pasutijuma_id):
    with db_savienojums() as db:
        dati = pasutijuma_dati(db, pasutijuma_id)
        if dati is None:
            return kludas_atbilde("Pasūtījums nav atrasts.", 404)
        return jsonify(dati)


@app.patch("/api/pasutijumi/<int:pasutijuma_id>")
def mainit_pasutijuma_statusu(pasutijuma_id):
    dati = request.get_json(silent=True)
    if not isinstance(dati, dict) or dati.get("statuss") not in STATUSI:
        return kludas_atbilde("Norādīts neatļauts pasūtījuma statuss.", 400)

    jaunais_statuss = dati["statuss"]
    with db_savienojums() as db:
        pasutijums = db.execute(
            "SELECT statuss FROM pasutijumi WHERE id = ?",
            (pasutijuma_id,),
        ).fetchone()
        if pasutijums is None:
            return kludas_atbilde("Pasūtījums nav atrasts.", 404)

        nakamais_indekss = STATUSI.index(pasutijums["statuss"]) + 1
        if (
            nakamais_indekss >= len(STATUSI)
            or jaunais_statuss != STATUSI[nakamais_indekss]
        ):
            return kludas_atbilde(
                "Statusu drīkst mainīt tikai par vienu soli uz priekšu.", 400
            )

        with db:
            db.execute(
                "UPDATE pasutijumi SET statuss = ? WHERE id = ?",
                (jaunais_statuss, pasutijuma_id),
            )
        atbilde = pasutijuma_dati(db, pasutijuma_id)

    return jsonify(atbilde)


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5000)
