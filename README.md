# Jurnalism independent din România

O listă curatoriată a publicațiilor independente din România, cu accent pe jurnalismul de
investigație. Pentru fiecare publicație găsești descrierea, rețelele sociale, pagina „despre”,
echipa, modul în care o poți susține și cât de activă este.

**Site:** https://gov2.ro/liste/jurnalism/ · parte din [gov2.ro](https://gov2.ro/), în
aceeași familie cu [civtech.gov2.ro](https://civtech.gov2.ro/).

Lista începe cu publicațiile de investigație. Urmează alte categorii: presă locală,
verificarea faptelor, publicații culturale.

## Ce intră în listă

O publicație intră în listă când îndeplinește toate condițiile:

- **Independentă.** Nu aparține unui partid, unei instituții publice sau unui grup de afaceri
  care îi dictează linia editorială. Spune deschis cine o publică și din ce bani.
- **Produce conținut propriu.** Anchete, reportaje, analize, verificări. Nu doar preia știri.
- **Activă.** Publică în continuare. O publicație închisă rămâne în listă cu starea „arhivat”,
  dacă arhiva ei este online.

Când proprietarul sau finanțarea se schimbă, scriem asta în nota publicației (exemplu:
G4Media, preluată în august 2025).

## Categorii

| Cod | Categorie |
|---|---|
| `investigatie` | Investigație |
| `local` | Local |
| `tematic` | Tematic (culte, politică, mediu etc.) |
| `generalist` | Generalist, cu componentă de investigație |
| `opinie` | Opinie și analiză |
| `fact-checking` | Verificare și dezinformare |
| `cultural` | Cultural |

Lista completă a codurilor (teme, formate, rețele, metode de donație, județe) este în
[`data/vocabular.csv`](data/vocabular.csv).

## Cum propui o publicație

1. Deschide un [issue](../../issues/new) cu adresa publicației și, pe scurt, de ce se
   potrivește în listă.
2. Sau trimite un pull request care adaugă un rând în
   [`data/publicatii.csv`](data/publicatii.csv), cu `clasificare_stare` = `propus`.
   Coloanele sunt descrise în [`docs/DATA-SCHEMA.md`](docs/DATA-SCHEMA.md).

O corectură (adresă schimbată, publicație închisă, link greșit) este la fel de binevenită.

## Datele

| Fișier | Conținut |
|---|---|
| `data/publicatii.csv` | Lista, un rând pe publicație. Editat de oameni. |
| `data/vocabular.csv` | Codurile permise în fiecare coloană. |
| `data/urmaritori.csv` | Numărul de urmăritori pe rețele, introdus de mână, cu data citirii. |
| `data/profil.csv` | Generat automat: titlul și imaginea site-ului, linkurile găsite pe pagină, data ultimului articol, prima arhivare în Wayback Machine. |

Scriptul de profilare citește doar pagini publice, încet, și nu accesează site-urile care
interzic colectarea automată ([`data/colectare-interzisa.csv`](data/colectare-interzisa.csv)).
Nu colectăm automat numărul de urmăritori.

## Pentru dezvoltatori

```sh
python3 scripts/validate.py         # verifică datele
python3 scripts/build.py            # scrie site/data.json
python3 -m http.server -d site 8000 # previzualizare la http://localhost:8000
uv run scripts/profile.py --only recorder   # profilează o publicație
```

Detalii pentru agenți și editori: [`CLAUDE.md`](CLAUDE.md).

## Vezi și

- [republica.funky.ong/jurnalism](https://republica.funky.ong/jurnalism/) — altă listă de
  publicații independente.
- [PressPay](https://presspay.ro/) — platformă de susținere a presei independente.
- [civtech.gov2.ro](https://civtech.gov2.ro/) — catalogul proiectelor civic tech din România.

## Istoric

- Versiunea alfa: [gov2-ro.github.io/repository/jurnalism-independent](https://gov2-ro.github.io/repository/jurnalism-independent/).
- Foaia de calcul inițială (învechită) este în `docs/tmp/`.

## Licență

De confirmat: datele sub [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/deed.ro),
codul sub MIT.
