# Kafejnīca „Pupiņa”

Vienkārša kafejnīcas pasūtījumu tīmekļa lietotne. Klients var apskatīt ēdienkarti,
izveidot pasūtījumu un pārbaudīt tā statusu.

## Prasības

- Python 3
- Flask (instalē no `requirements.txt`)

Saskarnei nav vajadzīgas papildu bibliotēkas. Datubāzei lieto Python iebūvēto
`sqlite3` moduli.

## Uzstādīšana un palaišana

Komandas izpildi PowerShell logā no projekta mapes.

1. Izveido un aktivizē virtuālo vidi:

   ```powershell
   python -m venv .venv
   .\.venv\Scripts\Activate.ps1
   ```

2. Uzstādi projektam vajadzīgo Flask versiju:

   ```powershell
   python -m pip install -r requirements.txt
   ```

3. Palaid lietotni:

   ```powershell
   python app.py
   ```

4. Atver pārlūkā [http://127.0.0.1:5000](http://127.0.0.1:5000).

Pirmajā palaišanas reizē lietotne izveido `kafejnica.db`, izpildot `shema.sql` un
pēc tam `sakuma_dati.sql`. Lai apturētu serveri, terminālī nospied `Ctrl+C`.

## Testu palaišana

No projekta mapes palaid visus testus:

```powershell
python testi.py
```

Var palaist arī vienu testu grupu:

```powershell
python testi.py db
python testi.py sql
python testi.py api
python testi.py ui
```

SQL vaicājuma pārbaudei ar sākuma datiem:

```powershell
python palaist_sql.py vaicajumi\v1.sql
```

## Failu struktūra

```text
mi-pd5-kafejnica/
├── app.py                 Flask serveris un REST API
├── shema.sql              SQLite tabulu un ierobežojumu apraksts
├── sakuma_dati.sql        Sākuma ēdieni un parauga pasūtījumi
├── kafejnica.db           Automātiski izveidota SQLite datubāze
├── vaicajumi/
│   ├── v1.sql             Pieejamo ēdienu saraksts
│   ├── v2.sql             Pasūtījumu kopsummas
│   └── v3.sql             Visvairāk pārdotie ēdieni
├── static/
│   ├── index.html         Lapas saturs
│   ├── style.css          Lapas izskats un pielāgošana šauriem ekrāniem
│   └── app.js             Saskarnes darbība un API pieprasījumi
├── testi.py               Projekta automātiskie testi
├── palaist_sql.py         Palīgprogramma SQL vaicājumu izpildei
├── prasibas.md            Projekta prasības
├── requirements.txt       Python atkarību saraksts
└── README.md              Šī dokumentācija
```

`kafejnica.db` tiek izveidota, kad lietotne pirmoreiz atver datubāzi; to nav
nepieciešams izveidot manuāli.

## REST API

Pieprasījumi un atbildes izmanto JSON. Kļūdas atbilde satur latvisku paskaidrojumu,
piemēram, `{"kluda": "Pasūtījums nav atrasts."}`.

| Metode un adrese | Darbība | Veiksmes kods | Kļūdu kodi |
|---|---|---:|---|
| `GET /api/edieni` | Atgriež pieejamos ēdienus, sakārtotus pēc kategorijas un cenas. | `200` | — |
| `POST /api/pasutijumi` | Izveido pasūtījumu no klienta vārda un ēdienu rindām. | `201` | `400` — nederīgi dati, nepieejams vai neesošs ēdiens |
| `GET /api/pasutijumi/<id>` | Atgriež pasūtījuma datus, rindas un kopsummu. | `200` | `404` — pasūtījums nav atrasts |
| `PATCH /api/pasutijumi/<id>` | Maina pasūtījuma statusu par vienu soli uz priekšu. | `200` | `400` — neatļauta statusa maiņa; `404` — pasūtījums nav atrasts |

Jauna pasūtījuma pieprasījuma piemērs:

```json
{
  "klients": "Marta",
  "rindas": [
    {"ediena_id": 2, "daudzums": 2},
    {"ediena_id": 7, "daudzums": 1}
  ]
}
```

Atļautā pasūtījuma statusu secība ir `jauns` → `gatavo` → `gatavs` → `izsniegts`.
Naudas summas API atbildēs ir centos.
