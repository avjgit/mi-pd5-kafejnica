SELECT
    e.nosaukums, -- Izvēlas ēdiena nosaukumu.
    SUM(pr.daudzums) AS pardots -- Saskaita pārdoto vienību daudzumu.
FROM pasutijuma_rindas AS pr -- Nolasa pasūtījumu rindas ar pārdotajiem ēdieniem.
JOIN edieni AS e ON e.id = pr.ediena_id -- Pievieno katras rindas ēdiena nosaukumu.
GROUP BY e.id, e.nosaukums -- Apvieno rindas pa ēdieniem.
ORDER BY pardots DESC, e.nosaukums ASC -- Vispirms kārto pēc pārdotā daudzuma, vienādus rezultātus pēc nosaukuma.
LIMIT 3; -- Atgriež tikai trīs visvairāk pārdotos ēdienus.
