# Data schema

All files are UTF-8 CSV, comma-separated, with `\n` line ends. They must stay round-trippable
through Excel and Google Sheets. A list cell holds comma-separated codes, the main code first.
A link list (`linkuri`) holds space-separated URLs.

| File | Edited by | Read by |
|---|---|---|
| `data/publicatii.csv` | people, `/add-new-url` | `validate.py`, `build.py`, `profile.py` |
| `data/vocabular.csv` | people | `validate.py`, `build.py` |
| `data/urmaritori.csv` | people | `validate.py`, `build.py` |
| `data/colectare-interzisa.csv` | people | `common.forbidden()` (every script that makes a request) |
| `data/profil.csv` | `profile.py` only | `build.py` |

## `data/publicatii.csv`

One row per outlet. Column order is the order below; `common.PUBLICATII_COLS` holds it.

| Column | Required | Content |
|---|---|---|
| `slug` | yes | Lowercase letters, digits and hyphens. Unique. The key in every other file. |
| `nume` | yes | The name that the outlet uses. |
| `url` | yes | Canonical address (homepage, Substack page or social profile). The domain is unique, except for shared hosts (`substack.com`, `facebook.com`, `instagram.com`, `youtube.com`, `patreon.com`); there the full URL path is unique. |
| `categorie` | yes | One code from `vocabular.csv` field `categorie`. The class of the outlet. |
| `tip` | no | Codes from field `tip`. Themes and genres, the main one first. |
| `format` | yes | Codes from field `format`. |
| `acoperire` | yes | One code from field `acoperire`. |
| `judete` | no | Codes from field `judet`. Required when `acoperire` is `local` or `regional`. Empty for `national`. |
| `limba` | yes | Codes from field `limba`. |
| `descriere_scurta` | no | One line, at most 90 characters, Romanian with diacritics, no slogans. |
| `descriere` | no | Two or three sentences: what the outlet covers, how, who runs it. |
| `editor` | no | The publishing organisation or the people that the site names. |
| `an_infiintare` | no | Four-digit year, from the site or a cited source. |
| `pagina_despre` | no | URL of the "about" page. |
| `pagina_echipa` | no | URL of the team page. |
| `pagina_donatii` | no | URL of the donation or subscription page. |
| `metode_donatii` | no | Codes from field `metoda_donatie`. |
| `linkuri` | no | Extra URLs: social profiles, newsletter, podcast feeds. The profiler finds most social links; add here only the ones that the site does not link. |
| `stare` | no | Empty, or one code from field `stare` (`arhivat`, `offline`, `ascuns`). A manual value overrides the profiler. |
| `clasificare_stare` | yes | `propus` or `acceptat`. Only the owner sets `acceptat`. |
| `nota` | no | Free text: ownership changes, doubts, sources. Public. |
| `data_adaugarii` | yes | `YYYY-MM-DD`, the day the row was added. |

The public build includes a row only when `clasificare_stare` is `acceptat` and `stare` is not
`ascuns`. `validate.py --publication` fails when a `propus` row exists.

For a curated column and the profiler column with the same meaning (`pagina_despre` and
`about_url`, for example), the build shows the curated value. It shows the profiler value
only when the curated cell is empty.

## `data/vocabular.csv`

Columns: `camp`, `cod`, `eticheta`, `descriere`. One row per allowed code. Fields:
`categorie`, `tip`, `format`, `acoperire`, `limba`, `stare`, `clasificare_stare`, `retea`,
`metoda_donatie`, `judet`. The site shows `eticheta`; the data holds `cod`.

To add a class of outlets (for example `cultural`), add a row with `camp` = `categorie`. No
code change is necessary. The `judet` rows are a copy of `core-assets/data/geo/judete.csv`
(`cod`, `nume`).

## `data/urmaritori.csv`

Follower counts, entered by hand. Platforms block automated reads, so no script collects them.

| Column | Content |
|---|---|
| `slug` | A slug from `publicatii.csv`. |
| `retea` | A code from field `retea`. |
| `valoare` | Integer, the exact number of followers or subscribers. |
| `data` | `YYYY-MM-DD`, the day of the reading. |
| `sursa` | `manual` (read from the public profile), `foaia-initiala` (the first spreadsheet), or a URL. |

Add a new row for a new reading. Do not overwrite an older row: the rows are the history. The
build shows the newest row per `slug` and `retea`, with its date.

## `data/colectare-interzisa.csv`

Hosts that forbid automated access. Columns: `gazda`, `motiv`, `data`, `nota`. A host covers
its subdomains. `common.forbidden(url)` is the one check. Every script calls it before each
request and for each redirect. A listed host gets no request; its profile `status` is
`colectare-interzisa`.

## `data/profil.csv` (generated)

Written by `scripts/profile.py`. Never edit it by hand. Flat, except `social` (a JSON object
`{retea: url}`).

| Column | Content |
|---|---|
| `slug` | Key. |
| `status` | `online`, `redirect`, `offline`, `eroare`, `colectare-interzisa`. |
| `http_code`, `final_url` | Result of the homepage request. |
| `title`, `meta_desc`, `og_title`, `og_desc`, `lang` | From the homepage HTML. |
| `og_image` | Local path under `site/img/og/`, or empty. |
| `screenshot` | `1` when `og_image` is a screenshot and not the site's image. |
| `icon` | Local path under `site/img/icon/`, or empty. |
| `social` | JSON: social profiles found in the homepage links (share buttons excluded). |
| `about_url`, `team_url`, `donate_url`, `contact_url`, `newsletter_url`, `rss_url` | Found in the homepage links by path and anchor text. |
| `donation_methods` | Codes from field `metoda_donatie`, found by host on the homepage and the donation page. |
| `latest_post` | `YYYY-MM-DD` of the newest item: RSS, WordPress REST, then sitemap. |
| `first_capture` | `YYYY-MM-DD` of the first Wayback Machine capture. |
| `cert_first` | `YYYY-MM-DD` of the first certificate for the host (crt.sh). |
| `profiled_at` | `YYYY-MM-DD` of the run. |
