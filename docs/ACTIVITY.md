# Activity

## 2026-12-11 — Compact view rhythm (Sonnet)

**Done**
- `compact()` in `site/app.js` now has three lines: name, status, social icons and heart; description; tags. Cards have a minimum height of 76 px.
- Checked in Chrome at 1300 px width, two columns.

**Decided**
- The compact card no longer shows the donation methods as text. Rationale: their length made the rows uneven. The heart tooltip, the list view and the panel still show them. Cost: the reader needs one hover or click for the methods.
- Equal minimum height, not fixed lines. Fixed lines left large gaps. Cost: cards without a description have blank space below the title.
- Not checked: the 3-column and the mobile layout.

## 2026-12-05 — Rename drepturisistrambe to ctrlf (Sonnet)

**Done**
- The row `drepturisistrambe` (Substack newsletter) is now `ctrlf` (`https://ctrlf.media/`, a live site). Filled about and team pages, founding year, social links, and the old Substack in `linkuri`.
- Renamed the images by re-running `profile.py --only ctrlf`; removed the old `profil.csv` row and the old images. `urmaritori.csv` had no rows for the old slug.
- Added `SLUG_ALIASES` in `site/app.js`: an old `?p=drepturisistrambe` link opens the `ctrlf` panel.

**Hard**
- `/sustine-ne/` and `/support-us/` return 404 on the site, so `pagina_donatii` and `metode_donatii` stay empty.

**Decided**
- Redirect in the client, as a constant in `app.js`. Rationale: the site is static and a panel link is only `?p=<slug>`. Cost of a data column: a schema change in four files for one alias.
- `an_infiintare` = 2024: the about page dates the first newsletter to December 2024; the site launched in 2026.

## 2026-11-17 — Deploy by rsync instead of a workflow (Opus)

**Done**
- `scripts/deploy.sh` and `.env.example`, after `ro-alert/tools/deploy.sh`. Steps: clean-tree check, `validate.py`, `build.py --site-dir <temp>`, rsync to `DEPLOY_HOST:DEPLOY_PATH`.
- Removed `.github/workflows/deploy.yml`. Updated `CLAUDE.md` (Deployment) and the backlog.
- Measured: a run to a local folder copied the complete site (index, app.js, style.css, data.json, llms.txt, img/, vendor/). A dry run to the host over SSH listed 82 files.

**Decided**
- Deploy by hand with rsync over SSH. Rationale: gov2.ro (`gov2-ro/gov2-alpha-sunrise`) has no deployment procedure; the owner copies its index by hand. The workflow would push to a repo that publishes nothing. Cost: no deploy on push; the owner runs the script.
- The build goes to a temporary folder, not to `site/`. The tracked `site/data.json` stays untouched, and the target matches the commit.
- The deploy runs `validate.py`, not `validate.py --publication`. Rationale: the owner keeps the 3 `propus` rows unpublished for now, and `build.py` already leaves them out. Cost: the deploy no longer forces a decision on pending rows.
- `DEPLOY_DELETE` defaults to 0, so a wrong `DEPLOY_PATH` cannot remove files of gov2.ro.

**Hard**
- The deploy also copies the images of rows that the site does not show (daredeseama, politicalaminut, romania-te-iubesc), because the build copies all of `site/img/`. No page links them.

**Assumed**
- `liste/jurnalism/` under the gov2.ro document root serves at `https://gov2.ro/liste/jurnalism/`. Not checked on the host.

## 2026-11-17 — Spacing tweaks (Opus)

**Done**
- Compact: no line between the items; the icon is 34 px and centred on the text block.
- Grid: no border on the cards. The text column is centred on the cover; the link icons no longer sit below the image (measured: the text ends 12–52 px above the bottom of the image in the first 6 cards at 1280 px).
- 2.5rem between the category sections.
- No overflow and no page error at the 8 checked widths and modes.

## 2026-11-17 — Donation icon, side-by-side grid cards (Opus)

**Done**
- Donation link: a red heart icon in all three views; the page URL and the methods are in its `title`. The list and compact views still show the methods as small text, on one line with an ellipsis.
- Grid: the square tiles with text on the cover were hard to read on busy images. The card now has the cover on the left and the text on the right, each half the card. The cover is 4:3 (25% lower than a square): 185×138 px at 1280 px, 3 cards per row. A click on the card opens the panel; the name links to the site.
- Browser check: no overflow and no page error at 1600, 1280, 720 and 360 px in all modes; 21 donation icons; a click opens the panel in compact and grid.

**Hard**
- Replacing the grid CSS cut off the compact-footer rules that I had added after it. The icons wrapped again; the screenshot showed it, and I added the rules back.

## 2026-11-17 — Three view modes, square tiles (Opus)

**Done**
- View modes: `Compact` (default, no `view` in the URL), `Listă` (`view=lista`), `Grilă` (`view=grila`). Compact shows the list row as a small card, in 3 columns at 1280 and 1600 px, 2 with the sidebar, 1 at 720 px and below.
- Grid: square tiles with the cover image as background. The name, the short description and the link icons sit on white inline backgrounds (`box-decoration-break: clone`), so the text is readable on any image. A tile without an image shows the icon.
- List: no column header row. The sort select is the only sort control now. The Din cell has a `title` that explains the year.
- The search box is 20rem wide; the sidebar toggle moved to the right end of the toolbar.
- Added 3 links for Explicativ (Instagram, Facebook, YouTube).
- Browser check: no overflow and no page error at 1600, 1280, 720 and 360 px in the three modes and in sidebar mode. A click on a compact card opens the panel and sets `?p=`.

**Decided**
- Compact is the default: it shows the same facts as the list in about half the height at 1280 px.

## 2026-11-17 — Sections by category, more social links (Opus)

**Done**
- The list and the grid are now in sections, one per `categorie`, in the order of `vocabular.csv`. The sort applies inside each section. A row of jump links with counts sits next to the result count; it hides when only one section is left.
- `build.py` writes `order` (the codes of each field in vocabulary order), because `data.json` sorts its keys. Test: `test_vocab_order_follows_the_csv`.
- Rows no longer show the category tag, and a tag never repeats (Starea Nației had "Video" twice).
- Added 21 social links from the owner to `linkuri` for 8 outlets (hotnews, investigatoria, newscenter, pressone, republica, spotmedia, starea-natiei, stiri-craiova). Skipped Biziday's Facebook link: the profiler had found it.
- Browser check: 6 sections, 6 jump links, no overflow and no page error at 1280 (list, grid, sidebar), 720 and 360 px. A jump link puts the section 12 px from the top.

**Decided**
- The category filter stays in the filter row next to the jump links. The jump links move the page; the filter hides the other sections.

## 2026-11-17 — UI trims, meta and share image (Opus)

**Done**
- Hid the columns Activ and Urmăritori, their sort options, and the activity and follower data in the cards and the panel. Two flags in `site/app.js` (`SHOW_ACTIVITY`, `SHOW_FOLLOWERS`) control them.
- Made the link icons smaller (20 px targets, 14 px glyphs). All outside links open in a new tab.
- Footer: a GitHub icon replaces "Cod și date pe GitHub". Removed the visible `llms.txt` link and added `<link rel="alternate" type="text/markdown" href="llms.txt">` in the head. Hid the "Date actualizate" note.
- Meta: title, Open Graph and Twitter tags, `og:image` `img/share.png` (1200×630, rendered by the new `scripts/share_image.py`), `img/favicon.svg`.
- Moved the two social links that the owner added to `profil.csv` (investigatiimedia: Facebook, X) into `linkuri` in `publicatii.csv`.
- Relaxed the column breakpoints, because two columns are gone. Publicație width: 776 px (1280), 512 px (1280, sidebar), 317 px (720). No overflow and no page error at 8 widths.

**Hard**
- I first read v0.9.1 as the newest design-system tag. `git tag | tail` sorts as text; `--sort=-v:refname` gives v0.17.1.

**Decided**
- Hide stale data instead of showing it with a warning. Rationale: the latest post and the follower counts are not refreshed yet, and a wrong date reads as a fact. Cost: the list loses its best signal of activity until the cron exists.
- `llms.txt` is not discovered under a subpath. A head link costs nothing; the real discovery path is the gov2.ro root `llms.txt` (owner task).

## 2026-11-16 — Review of the v0.2 UI (Opus)

**Done**
- Looked at the builder's screenshots. At 720 px the Publicație column was 0 px wide: the six fixed columns took the full width. The builder had checked 720 px for overflow only and had not looked at the screenshot.
- Fixed it in `site/style.css`. The columns hide in this order as the page gets narrower: Din (<1100 px), Urmăritori (<960 px), Susține (<820 px). The sidebar mode hides them earlier (<1400, <1200, <1060 px). The link icons now wrap, so six icons do not run into Activ.
- Measured the width of Publicație with Playwright: 536 px (1280), 352 px (1280, sidebar), 292 px (1100, sidebar), 363 px (1024), 437 px (720). There was no horizontal overflow and no page error at the 8 widths. The tests pass (59 OK, 12 skipped without selectolax).

**Decided**
- The Publicație column keeps priority over Din, Urmăritori and Susține. The details panel shows those values.

## 2026-11-16 — v0.2: list mode, dense UI, alpha descriptions (Sonnet, brief-v0.2-ui.md §1–6)

**Done**
- Site: a list table is the default (sticky header; columns Publicație, Linkuri, Susține, Activ, Urmăritori, Din). The grid has smaller cards. The toolbar has search (`/` shortcut), `Listă | Grilă`, sort and a filter layout toggle. One row of dropdown filters is the default. The toggle moves the same filters to a left sidebar of collapsible groups. URL keys: `view=grila`, `filtre=lateral`, `sort=din`. The default values do not appear in the URL. Under 720 px the sidebar falls back to the row.
- Category is a `Categorie` dropdown, not a row of buttons: nine buttons and six dropdowns do not fit in one row at 1280 px.
- Data: 16 `descriere_scurta` cells filled from the alpha page; 5 long texts went to `descriere`. Warnings of `validate.py`: 32 to 16.
- Profiler: the Bihoreanul defect and the `de-braila` timeout are fixed (see Hard).
- Browser check (Playwright, Chromium): 12 rows visible at 1280x800; no horizontal scroll and no console error at 1280, 1024, 720 and 360 px. Closing the panel (button or Escape) removes `p=` from the URL.

**Hard**
- Bihoreanul: the cause was not a wrong host. The site answers the headless browser with HTTP 403 and an Apache "Testing 123" page (Cloudflare, origin default page). The browser pass took a screenshot of any response. A browser with a normal user agent gets HTTP 200. The profiler fix: no screenshot when the HTTP code is 400 or more, or when the title is a default or parked page (`is_default_page`). The profiler does not fake a user agent. `bihoreanul` has no cover image now and shows its icon.
- `de-braila`: `load` never fires. The browser pass now waits for `domcontentloaded`, then up to 8 s for `load`. The row has a screenshot now.
- The brief asks for tags below the description. At 1280x800 this gave 8 rows. The tags sit on the name line; this gave 12 rows.

**Decided**
- A row with `format=site` only shows no format tag, because all rows have it.
- The Județ dropdown shows when the data has two or more counties. A filter with one value is hidden.
- The alpha text "Craiova" (stiri-craiova) is copied as is; the owner curates it.

## 2026-11-16 — Review of the v0.1 build (Opus)

**Done**
- Ran `validate.py` again: 0 errors, 32 warnings. Ran the tests: 57 OK, 10 skipped without `selectolax`. `build.py` gives 37 items, and two builds give the same `data.json` (same MD5).
- Read `deploy.yml`. It touches only `liste/jurnalism/`, commits only when the files changed, and runs in a concurrency group.
- Looked at the screenshots at 1280 px and 360 px (the list and the details panel).

**Decided**
- Accepted the build against `docs/brief-v0.1.md`.
- Removed the builder's backlog item about `.gitignore`. Its claim was wrong: rule 79 (`!/data/*.csv`) keeps the CSV files. The builder also said the folder was not a git repo; it is one, with no commits yet.
- Kept `facebook.com` and `instagram.com` in `colectare-interzisa.csv` until the owner confirms them.

## 2026-11-16 — v0.1 build (Sonnet, brief-v0.1.md §1–9)

**Done**
- Seed: `data/publicatii.csv` (40 rows: 37 `acceptat`, 3 `propus`), `data/urmaritori.csv` (20 rows). The migration script stayed in the scratchpad.
- `scripts/common.py`, `validate.py`, `build.py`, `profile.py`; tests in `scripts/test_*.py` (57 tests; 10 need `selectolax` and skip without it).
- Site in `site/` with design system v0.9.1 (`site/vendor/gov2-ds/`); workflows `validate.yml` and `deploy.yml`.
- Profiler run on all 40 rows: 37 `online`, 1 `redirect` (europa-libera), 2 `colectare-interzisa`. 273 httpx requests, 20 browser navigations, 939 s. Rows without image: de-braila, genstiri, judecata-de-acum. 19 images are screenshots.
- Browser check (Playwright, Chromium) at 1280 and 360 px, at `/` and under a `/liste/jurnalism/` prefix: 37 cards, no horizontal scroll, no console errors.

**Hard**
- Brief conflict: `acoperire=regional` needs `judete` (validate rule), but the brief leaves the counties of Átlátszó Erdély empty. Set `national` with a `nota` until the owner decides.
- The design system has no dark mode and no logo files at v0.9.1. The site is light only; the header uses the wordmark and the tricolour corner.
- `actionlint` is not installed; the workflows were only parsed as YAML.
- crt.sh and Wayback make the run slow (one request at a time per host, 2-3 s gap).

**Decided**
- Added `facebook.com` and `instagram.com` to `data/colectare-interzisa.csv`. Rationale: the platforms forbid automated reads (BACKLOG, Verified limits). Cost: 2 rows (judecata-de-acum, genstiri) get no profile. The owner confirms.
- Profiler status rules: 401/403/429/5xx or timeout = `eroare` then browser recheck; 404 or no answer = `offline`; other domain = `redirect`.
- `rss_url` also holds the feed that the profiler found by path when the page links none.

## 2026-11-16 — Specs and plan (Opus)

**Done**
- Read the owner's spreadsheet (`docs/tmp/lista jurnalism independent.xlsx`: 37 outlet rows, 1 duplicate; 2 more in sheet `misc`) and civtech's `CLAUDE.md` and `/add-new-url`.
- Wrote `CLAUDE.md`, `README.md` (Romanian), `docs/DATA-SCHEMA.md`, `data/vocabular.csv` (106 rows, 42 counties), `data/colectare-interzisa.csv` (header), `.claude/commands/add-new-url.md`, `docs/brief-v0.1.md`.

**Hard**
- gov2.ro is served from another repo (`gov2-alpha-sunrise`), so this repo cannot publish to `/liste/jurnalism/` by itself.

**Decided**
- Hosting: a GitHub Action copies `site/` into `gov2-alpha-sunrise` under `liste/jurnalism/`. Rationale: one public URL family for all gov2 lists. Cost: a deploy key with write access to the gov2.ro repo.
- Source of truth: one CSV in the repo, no Google Sheet sync. Rationale: civtech's sync costs three scripts, credentials and scheduled PRs. Cost: editors need GitHub or the agent.
- Categories are vocabulary rows, not code. Rationale: the list will grow to cultural and local outlets without a code change.
- Follower counts are manual and dated (`urmaritori.csv`, long format). Rationale: the platforms forbid scraping; the rows keep the history.
- County codes are copied into `vocabular.csv` from `core-assets/data/geo/judete.csv`. Rationale: CI cannot read the sibling repo; 42 stable codes. Cost: a copy to keep in step if core-assets changes a code.
- Not borrowed from civtech: taxonomy v2, relations, Sheets/Form sync, paid search, LLM review, inventory, per-entry pages, score.
