# Brief v0.1 — seed data, scripts, site, workflows

Owner of the brief: Opus. Builder: Sonnet. Date: 2026-11-16.

Read first: `CLAUDE.md`, `docs/DATA-SCHEMA.md`, `data/vocabular.csv`, `README.md`.
Reference project (read, never edit): `../awesome-civetch` — mainly `scripts/common.py`,
`scripts/profile.py`, `scripts/validate.py`, `scripts/build.py`, `site/app.js`,
`.github/workflows/`. Copy and cut code; do not import across repos.

The specs (`docs/DATA-SCHEMA.md`, `CLAUDE.md`, the vocabulary) are fixed. Stop and ask when a
step needs a new column, a new vocabulary code, or a change outside this repo.

## 1. Seed migration (one-off; the script stays in the scratchpad, not in the repo)

Source: `docs/tmp/lista jurnalism independent.xlsx` (read with `uv run --with openpyxl`; the
cells hold cached formula values — use `data_only=True`).

- Sheet `publications` → `data/publicatii.csv`, `clasificare_stare` = `acceptat`,
  `data_adaugarii` = `2026-11-16`.
  - `url` → `url` (normalise the scheme to lower case: `Https://biziday.ro`). Drop the second
    `https://iscoada.com` row.
  - Cached `title` → `nume`: use the short brand (`Recorder`, not `Acasa - Recorder`).
  - Cached `desc` → `descriere_scurta` only when it is a real description under 90 characters
    in Romanian; else leave empty. Do not invent text. (Átlátszó's description is Hungarian:
    leave empty. PressHUB's is an article teaser: leave empty.)
  - `type` → `categorie` (first value) and `tip`:
    `investigație` → `investigatie`; `investigație, video` → `investigatie` + `tip=investigatie,video`;
    `local` → `local`; `tematic` → `tematic`; `generalist` → `generalist`; `opinie` → `opinie`;
    `video` → `categorie=generalist`, `tip=video`, `format=site,video`; `disinfo` → `fact-checking` +
    `tip=dezinformare`. Empty type: Veridica → `fact-checking` + `dezinformare`; Iscoada → `investigatie`;
    NewsCenter → `generalist`. Să Fie Lumină → `tip=culte`; Factual → `tip=politic`.
  - `format`: `site` by default; Substack URLs (`substack.com`, Misreport, Explicativ) →
    `newsletter`; Judecata de Acum (Facebook) → `social,video`.
  - `acoperire`: `local` rows → `local` with `judete`: Info Sud-Est → `CT,TL` (check the site);
    Bihoreanul → `BH`; Buletin de București → `B`; Liber în Teleorman → `TR`; Turnul Sfatului
    → `SB`; Știri Craiova → `DJ`; De Brăila → `BR`; Átlátszó Erdély → `regional` with the
    Transylvanian counties left empty and a `nota` (ask the owner in the report). All others
    → `national`.
  - `limba`: `ro`; Átlátszó → `hu,ro`.
  - `pagină donații` → `pagina_donatii` (`-NA-` → empty). Dela0's donation link points to
    safielumina.ro: keep it and say so in `nota`. Átlátszó's points to a `dev2.` host: leave
    empty and say so in `nota`.
  - `tip donații` → `metode_donatii`: `Paypal`→`paypal`, `PressPay`→`presspay`,
    `Patreon`→`patreon`, `bancar`→`bancar`, `web form`→`formular`, `Stripe`→`stripe`,
    `Braintree`→`braintree`, `SMS`→`sms`, `euplatesc.ro`→`euplatesc`.
  - `obs` → `nota`.
  - `drepturisistrambe` Substack: `nume` = `Drepturi și strâmbe`, `nota` = "Va deveni
    CtrlF.media (după descrierea newsletterului)".
- Columns `fb (k)`, `ig (k)`, `yt`, `x`, `tt` → `data/urmaritori.csv`: `valoare` =
  round(value × 1000), `retea` = `facebook`/`instagram`/`youtube`/`x`/`tiktok`,
  `data` = `2025-10-31` (approximate: the spreadsheet holds no date), `sursa` = `foaia-initiala`.
  Header: `slug,retea,valoare,data,sursa`.
- Sheet `misc`: `genstiri` (instagram.com/genstiri, genstiri.vista.page) and
  `politicalaminut` (politicalaminut.ro, instagram) → rows with `clasificare_stare` = `propus`,
  only the cells you can fill from the spreadsheet; `nota` = "Din foaia inițială, neverificat".
- `daredeseama.ro` (no other cells) → `propus`, same note.
- Sort rows by `slug`. Write with `csv` (`lineterminator="\n"`).

Report the rows where you made a judgement call.

## 2. `scripts/common.py`

- `ROOT`, `DATA`, `SITE` paths; `PUBLICATII_COLS`, `URMARITORI_COLS`, `PROFIL_COLS` (from
  `docs/DATA-SCHEMA.md`, in that order).
- `read_csv(path) -> list[dict]`, `write_csv(path, rows, cols)` (`lineterminator="\n"`).
- `vocab() -> dict[camp, dict[cod, row]]`; `split_list(cell)` for comma lists and
  `split_links(cell)` for space/newline-separated links.
- `domain_of(url)` (lowercase host without `www.`), `SHARED_HOSTS`, and `identity(url)`
  (domain, or domain + first path segment for a shared host).
- `forbidden(url) -> dict | None` from `data/colectare-interzisa.csv` (host and subdomains).
- `SOCIAL_HOSTS` (host → `retea` code) and the `SHARE` regex: adapt from civtech
  `common.py` lines 56–66 and its `taxonomy.json` roles.
- `DONATION_HOSTS` (host → `metoda_donatie` code): paypal.com/paypal.me, patreon.com,
  presspay.ro, stripe.com/buy.stripe.com, revolut.me, euplatesc.ro, buymeacoffee.com.

## 3. `scripts/validate.py` (stdlib)

Errors (exit 1): missing required column or cell; bad `slug`; duplicate `slug`; duplicate
`identity(url)`; a code not in the vocabulary (per field, list fields included); `judete`
missing for `local`/`regional`, or set for `national`; bad date; `an_infiintare` not a
four-digit year; a URL cell that does not start with `http`; `descriere_scurta` over 90
characters; `urmaritori.csv` row with unknown `slug`, unknown `retea`, non-integer `valoare`
or bad `data`; bad `colectare-interzisa.csv` row. `--publication` also fails on a `propus`
row. Warnings (exit 0): `acceptat` row with empty `descriere_scurta`. Emit GitHub annotations
when `GITHUB_ACTIONS=true` (see civtech `validate.py`). Flag `--data-dir` for tests.

## 4. `scripts/build.py` (stdlib)

Writes `site/data.json`: `{generated, vocab: {camp: {cod: eticheta}}, items: [...]}`. One item
per public row (`acceptat`, not `ascuns`; `--allow-draft` adds `propus`), with the curated
columns, `profil` fields merged by the rule "curated first, profiler when empty", `social`
(profiler `social` + `linkuri` classified by `SOCIAL_HOSTS`), `urmaritori` (newest per
`retea`: `{retea: {valoare, data}}`), `urmaritori_total`, `status` (manual `stare` overrides
the profiler), `og_image`, `icon`. Writes `site/llms.txt` (one line per item: name, URL,
category, short description). Flags `--data-dir`, `--site-dir`, `--allow-draft`. Output must
be byte-stable when the input does not change (sorted keys; `generated` = the newest
`profiled_at` or `data_adaugarii`, not the clock).

## 5. `scripts/profile.py` (uv, PEP 723: httpx, selectolax, Pillow, playwright)

Copy and cut from civtech `profile.py`: `fetch_page`, `meta`, `save_image`, `icon_candidates`,
`fetch_icon`, `wayback`, `cert_first`, `feed_latest`, `wp_latest`, `sitemap_info`,
`screenshots`, `refuse_route`, the forbidden guard on each request and redirect. Drop GitHub,
Open PageRank, Wikipedia, link icons, archive months, `classify` beyond the statuses in the
schema. Add:
- `find_pages(tree, base)`: about / team / donate / contact / newsletter / rss URLs by path
  and anchor text (`despre`, `about`, `cine-suntem`, `echipa`, `redactia`, `team`, `sustine`,
  `doneaza`, `donatii`, `donate`, `abonare`, `contact`, `newsletter`; `<link rel=alternate
  type=application/rss+xml>`), same-site only except Patreon/Substack/PressPay.
- `donation_methods`: hosts from `DONATION_HOSTS` found on the homepage and on the donation
  page (one extra request when `donate_url` is same-site).
- Polite: one request at a time per host, a clear `User-Agent` without personal data
  (`gov2.ro jurnalism-list profiler (+https://gov2.ro/liste/jurnalism/)`), timeouts, no retries
  beyond one.
- Output `data/profil.csv` (all rows rewritten, sorted by slug), `site/img/og/<slug>.webp`
  (max width 800), `site/img/icon/<slug>.png` (64 px). Screenshot only when no og image.
- Flags: `--only`, `--force`, `--no-shots`. Default: rows missing from `profil.csv`.

Run it on all rows once at the end. Report counts per `status`, and the rows with no image.

## 6. Tests (stdlib `unittest`, offline)

`scripts/test_validate.py` (fixtures in `scripts/fixtures/`: one valid root and one case per
error class above), `scripts/test_build.py` (public filter, merge rule, newest follower row,
byte-stable output), `scripts/test_common.py` (`identity`, `forbidden`, `split_links`),
`scripts/test_profile_parse.py` (`find_pages` and social extraction on saved HTML fixtures;
import guarded so that it skips when `selectolax` is absent).

## 7. Site (`site/`)

- Install gov2ro-design-system **v0.9.1** into `site/vendor/gov2-ds/` by its README's "Install
  from an exact tag" steps (`git -C ../gov2ro-design-system show v0.9.1:<path>`). Read its
  `GUIDELINES.md` and `COMPONENTS.md`; use its classes. Project styles go in `site/style.css`.
- `index.html` (lang `ro`, title "Jurnalism independent", og tags for
  `https://gov2.ro/liste/jurnalism/`), `app.js` (vanilla, no build step), `style.css`.
- Header with the gov2 mark, one-paragraph intro (inclusion criteria, link to the README on
  GitHub and to "propune o publicație" — an issue link).
- Controls: search (name, description, editor, notes; diacritics-insensitive); filter chips
  for `categorie`, `tip`, `format`, `acoperire`, `limba`, plus `judet` when `local` is on;
  sort: nume (default), ultima publicare, urmăritori. Counts on chips.
- Card: og image (lazy; icon + name placeholder when absent), icon, name, category label,
  `descriere_scurta`, social icons (inline SVG or the design system's icons), donation button
  with methods, latest post date ("activ acum 3 zile" style), status badge for `arhivat` /
  `offline`.
- Card click opens a details panel (`<dialog>`): `descriere`, editor, founding year, about /
  team / donation / contact / newsletter / RSS links, followers per network with dates,
  first Wayback capture, `nota`. Panel state in the URL (`?p=<slug>`).
- All state in URL query params. Relative paths only (the site runs under
  `/liste/jurnalism/`). Works at 360 px width; light and dark per the design system.
- No per-entry pages, no feed.xml.

## 8. Workflows

- `.github/workflows/validate.yml`: on `pull_request` and `push` touching `data/`, `scripts/`,
  `site/`, `.github/`: Python 3.12, `validate.py`, `build.py --site-dir $RUNNER_TEMP/site`,
  unit tests.
- `.github/workflows/deploy.yml`: on `push` to `main` and `workflow_dispatch`:
  `validate.py --publication`, `build.py`; `actions/checkout` of
  `gov2-ro/gov2-alpha-sunrise` into `gov2ro/` with `ssh-key: ${{ secrets.GOV2RO_DEPLOY_KEY }}`;
  `rsync -a --delete site/ gov2ro/liste/jurnalism/`; commit as `github-actions[bot]` only when
  the tree changed, message `liste/jurnalism: <short sha>`; push. `concurrency` group so two
  deploys never race. Pin action versions by tag.
- Check both with `actionlint` if it is installed; say so if it is not.

## 9. Process files

Add the `docs/ACTIVITY.md` entry for this work (Done / Hard / Decided, with measured numbers:
rows, profiler statuses, request count, run time), and flip the items in `docs/BACKLOG.md`.
Do not commit; Opus reviews first.

## Done when

- `python3 scripts/validate.py --publication` fails only because of the `propus` rows, and
  `python3 scripts/validate.py` passes.
- `python3 scripts/build.py` writes `site/data.json` with all `acceptat` rows.
- All tests pass.
- The site works at `http://localhost:8000/` and under a `/liste/jurnalism/` prefix
  (serve a parent folder that holds `liste/jurnalism` → `site` symlink).
- Report: judgement calls in the seed, profiler statistics, what you could not do.
