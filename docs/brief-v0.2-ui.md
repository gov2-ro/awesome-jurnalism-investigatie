# Brief v0.2 — list mode, dense UI, alpha descriptions

Owner of the brief: Opus. Builder: Sonnet. Date: 2026-11-16.

Read first: `CLAUDE.md`, `docs/DATA-SCHEMA.md`, `docs/brief-v0.1.md` §7, and the current
`site/index.html`, `site/app.js`, `site/style.css`.

## Problem

The owner's feedback on v0.1: the page uses space badly. The title, intro and five filter
groups fill the first screen, so the list starts on the second screen. The cards are tall and
need a lot of scrolling. The information density is low.

## References (read, never edit)

- **civtech.gov2.ro** (`../awesome-civetch/site/`): list mode as a table. Each row has a
  thumbnail, the icon and name, a one-line description, small tags, link icons, and short
  date columns ("15Z"). The filters are in a left sidebar of collapsed groups. There is a
  grid/list toggle next to the sort control.
- **posturi.gov2.ro** (`../posturi.gov.ro`; find the web app there): one toolbar row with
  search, the view toggle `Listă | Grilă | Tabel` and the sort control. The filters are one
  row of compact dropdown buttons (`JUDEȚ ▾`). A row of quick-filter links has counts.
- **The alpha page** (`../gov2-ro.github.io/repository/jurnalism-independent/index.html`):
  one compact table (icon + name, description, type tags, donation link, methods) and one row
  of category buttons above it. The owner wants the default view "not too far from" this.

## 1. Layout (desktop, 1280 px)

The first screen must show the toolbar and at least 10 list rows.

- **Header:** keep the gov2 bar. Put the title "Jurnalism independent din România" and a
  one-line intro on at most two lines. Keep the "criterii" and "propune" links. The full
  intro goes to "Despre listă" (an anchor section at the bottom of the page or a `<dialog>`).
- **Toolbar (one row):** search (with the `/` shortcut), view toggle `Listă | Grilă` (the
  default is `Listă`), and sort. Put the result count at the left of the list header.
- **Category row:** one row of quick buttons, with counts: `Toate`, then each `categorie`.
  The row is a single-choice shortcut for the `categorie` filter.
- **Other filters:** one row of dropdown buttons in the style of posturi: `Temă ▾`,
  `Format ▾`, `Acoperire ▾`, `Județ ▾`, `Limbă ▾`, `Donații ▾` (`metode_donatii`). Each opens a
  checkbox list with counts. The counts take the other active filters into account. A button
  shows the number of selected values. A "Șterge filtrele" link appears when a filter is on.
  Do not show a filter group that has only one value.
- **Owner change (2026-11-16): one horizontal filter row is the default.** Put the category
  quick buttons and the dropdown buttons in a single row (the category row may become a
  `Categorie ▾` dropdown if both do not fit). Add a toggle (`⇤ Bară laterală` or an icon
  button) that pivots the same filters into a left sidebar of collapsible groups, as on
  civtech. The sidebar shows the checkbox lists open, with counts. Keep the choice in the URL
  (`filtre=lateral`; the default row does not appear in the URL). Under 720 px the sidebar
  mode falls back to the row (or a "Filtre" drawer).

## 2. List mode (default)

A table with a sticky header row. Columns:

| Column | Content |
|---|---|
| Publicație | Icon (24 px) + name (link to the site) + status badge (`arhivat`, `offline`). Below it, `descriere_scurta` on one line, clipped with an ellipsis. Below that, small tags: category, then `tip`, `format`, and the county for local outlets. |
| Linkuri | Social icons, 16 px, in one line. |
| Susține | The donation link (the host and path, short) and the methods as small text. Empty → `–`. |
| Activ | Latest post, relative and short (`azi`, `3z`, `5săpt`, `8l`, `2a`), with the full date in `title`. Old (over 6 months) is grey. |
| Urmăritori | The total, short (`612k`, `1,2M`), with the per-network detail in `title`. |
| Din | The year of the first Wayback capture, or `an_infiintare` when set. |

- The columns Activ, Urmăritori and Din can be sorted with a click on the header. The sort
  control and the header stay in step.
- A click on a row (not on a link) opens the existing details panel.
- No thumbnail in list mode. The row height is about 56–64 px.
- Under 720 px: hide Susține, Urmăritori and Din. Under 480 px: each row becomes a block of
  icon + name + description + tags + a line with Activ and the link icons. There is no
  horizontal scroll.

## 3. Grid mode

Keep the cards, but make them smaller: a 16:9 thumbnail with a max height of about 140 px,
4 columns at 1280 px, 3 at 1024 px, 2 at 720 px and 1 at 480 px. Show the name, the short
description (two lines at most), the tags, and a footer line with the link icons and Activ.

## 4. State and behaviour

- Add `view=lista|grila` to the URL state. The default is `lista`, so it does not appear in
  the URL.
- Keep the existing filters, sort and `?p=` in the URL. Check that closing the panel removes
  `p=`; this was not confirmed in v0.1.
- Use the classes of the design system (v0.9.1) where they exist. Project styles go in
  `site/style.css`. Do not edit `site/vendor/`.

## 5. Data: import the alpha descriptions

The alpha page holds a `publications` array with a `description` for each outlet. The owner
wrote these descriptions; they are curated text.

- Match the rows by `identity(url)` from `scripts/common.py`.
- Fill only the empty `descriere_scurta` cells. Do not overwrite a value.
- Correct the cedilla diacritics (ş, ţ → ș, ț). Trim the spaces. Remove a description that
  only repeats the name (PressOne: "PressOne").
- Text of 90 characters or less goes to `descriere_scurta`. Longer text goes to `descriere`,
  if that cell is empty, and `descriere_scurta` stays empty. Report these rows.
- Also compare `pagina_donatii` with the alpha's `donationUrl` (Snoop: `cum-ne-finantam/` in
  the alpha). Report the differences; do not change them.
- Do this with a one-off script in the scratchpad, written with the `csv` module
  (`lineterminator="\n"`). Report the count of filled cells and the new warning count of
  `validate.py`.

## 6. Profiler defect: Bihoreanul

The og image of `bihoreanul` is an Apache "Testing 123" page, so the profiler requested a
wrong host (maybe `www.` against the bare domain, or http against https). Find the cause and
fix it in `profile.py`. Add a test with a fixture if the cause is in a parser. Then run
`uv run scripts/profile.py --only bihoreanul --force`. Look for other rows with the same
defect: check the screenshots and og images for default server pages and parked domains, and
report them. Also report on `de-braila` (no image).

## Done when

- Screenshots at 1280 px, 1024 px, 720 px and 360 px in list mode, and at 1280 px in grid
  mode, are in the scratchpad. At 1280 px, the toolbar and at least 10 rows are visible
  without scrolling.
- At 360 px there is no horizontal scroll and there are no console errors.
- `validate.py`, `build.py` and the tests pass. Add tests if you change `build.py`.
- `docs/ACTIVITY.md` has an entry and `docs/BACKLOG.md` is updated. Do not commit.
- The report gives the screenshot paths, the data changes (counts and judgement calls), the
  profiler fix and its cause, and what you did not do.
