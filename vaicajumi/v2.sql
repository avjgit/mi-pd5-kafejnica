SELECT
    p.id, -- Izvēlas pasūtījuma numuru.
    p.klients, -- Izvēlas klienta vārdu.
    COALESCE(SUM(pr.daudzums * pr.cena_centi), 0) AS kopsumma_centi -- Saskaita rindu summas centos; tukšam pasūtījumam atgriež 0.
FROM pasutijumi AS p -- Nolasa visus pasūtījumus.
LEFT JOIN pasutijuma_rindas AS pr ON pr.pasutijuma_id = p.id -- Pievieno pasūtījuma rindas, saglabājot arī pasūtījumus bez rindām.
GROUP BY p.id, p.klients -- Aprēķina atsevišķu kopsummu katram pasūtījumam.
ORDER BY p.id ASC; -- Kārto pasūtījumus pēc numura augošā secībā.
