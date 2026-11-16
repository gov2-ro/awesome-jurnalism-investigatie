---
description: Audit a news outlet's site and add it to data/publicatii.csv, then profile and validate it
argument-hint: <url> [notes]
---

Add this outlet to the list: $ARGUMENTS

Read these first: `docs/DATA-SCHEMA.md` (columns) and `data/vocabular.csv` (allowed codes).
The owner allows direct edits to `data/publicatii.csv` and `data/urmaritori.csv`.

## 1. Check for a duplicate

- Compare the URL's domain with `url` and `linkuri` in `data/publicatii.csv`. Use
  `domain_of` in `scripts/common.py`. For a shared host (Substack, Facebook, YouTube),
  compare the full path.
- Also compare the outlet's name with `nume`.
- If the outlet exists, stop. Report the row. Say what the new URL changes (moved site,
  extra link). Do not add a second row.

## 2. Audit the site

- First check the host with `forbidden(url)` in `scripts/common.py`. If the host is in
  `data/colectare-interzisa.csv`, do not fetch it. Say so, and ask the owner for pages saved
  by hand.
- Fetch the homepage, and the about, team, donation and contact pages if they exist. If a
  page needs JavaScript, render it with Playwright.
- Record what the site says. Do not guess. Leave a cell empty when the site does not say it.
- Look for these facts: who publishes the outlet (`editor`), the founding year, the team, the
  funding (donations, grants, ads, owner), the editorial line, the area it covers.
- If the site is down, parked or redirects elsewhere, say so. Ask before you add it.
- If the outlet does not meet the criteria in `README.md` (independent, original content,
  active), say why. Ask before you add it.

## 3. Write the row

Append one row to `data/publicatii.csv`. Take the column order from its header.

- `slug`: lowercase, digits, hyphens; unique. Prefer the short name (`recorder`, `snoop`).
- `nume`: the name that the outlet uses.
- `url`: the canonical homepage.
- `categorie`, `tip`, `format`, `acoperire`, `judete`, `limba`, `metode_donatii`: codes
  from `data/vocabular.csv` only. If no code fits, do not invent one. Propose the new code in
  the report.
- `descriere_scurta`: one line under 90 characters, Romanian with diacritics, no slogans.
- `descriere`: two or three sentences: what the outlet covers, how, who runs it.
- `pagina_despre`, `pagina_echipa`, `pagina_donatii`: the URLs that you opened in step 2.
- `linkuri`: social profiles and newsletter links that the homepage does not link. No share
  buttons, no funder links, no other outlet of the same people.
- `clasificare_stare`: `propus`. Leave `stare` empty.
- `nota`: what the site does not say (owner, funding), and doubts. Public text.
- `data_adaugarii`: today, `YYYY-MM-DD`.
- Write with Python's `csv` module (`lineterminator="\n"`) in append mode, so that other rows
  keep their bytes. Check with `git diff --stat` that only the new row changed.

## 4. Profile and validate

```sh
uv run scripts/profile.py --only <slug>
python3 scripts/validate.py
```

Compare `profil.csv` with your row. The profiler can find social profiles, an about page or a
donation page that you missed. Copy a value into `publicatii.csv` only when you checked it.

## 5. Follower counts

Do not scrape follower counts. Ask the owner for them, or read them by hand from the public
profile pages. Add one row per network to `data/urmaritori.csv` with today's date and
`sursa` = `manual`.

## 6. Check the build

`python3 scripts/build.py --allow-draft --site-dir <scratchpad>/site` builds a preview with the
`propus` row.

## 7. Report

- The new row, cell by cell, with the source of each value (page text, link, your inference).
- The profiler result: status, image, latest post, first capture.
- The codes that you proposed, and the cells that you left empty, with the reason.
- Do not commit. Do not set `acceptat`: the owner decides.

## When the owner asks to publish

1. Set `clasificare_stare` to `acceptat`. Say so in the reply.
2. Run `python3 scripts/validate.py --publication` and `python3 scripts/build.py`.
3. Commit `data/`, the new images in `site/img/`, `site/data.json` and `site/llms.txt`.
4. Push only when the owner asks. Then check that the `validate` and `deploy` runs pass
   (`gh run list`).
