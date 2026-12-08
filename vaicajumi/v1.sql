SELECT
    nosaukums, -- Izvēlas ēdiena nosaukumu.
    kategorija, -- Izvēlas ēdiena kategoriju.
    cena_centi -- Izvēlas cenu centos.
FROM edieni -- Nolasa datus no ēdienu tabulas.
WHERE pieejams = 1 -- Atstāj tikai pieejamos ēdienus.
ORDER BY kategorija ASC, cena_centi ASC; -- Kārto pēc kategorijas un tad cenas augošā secībā.
