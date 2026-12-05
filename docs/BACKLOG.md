# Backlog

Statuses: `[ ]` open, `[~]` in progress, `[x]` done, `[-]` dropped.

## v0.1 — first public list

- [x] Specs: `CLAUDE.md`, `docs/DATA-SCHEMA.md`, `data/vocabular.csv`, `README.md`, `/add-new-url`.
- [x] Seed migration from the spreadsheet (`docs/brief-v0.1.md` §1).
- [x] `common.py`, `validate.py`, `build.py` and their tests (§2–4, §6).
- [x] `profile.py` and a first run over all rows (§5).
- [x] Site with the gov2ro design system v0.9.1 (§7).
- [x] Workflows `validate.yml` and `deploy.yml` (§8).
- [x] `scripts/deploy.sh` replaces `deploy.yml`: rsync over SSH to the host in `.env` (2026-11-17).

- [x] Review of v0.1 by Opus (`docs/ACTIVITY.md`, 2026-11-16 build entry).

## Owner tasks

- [x] Confirm the GitHub repo name: `gov2-ro/awesome-jurnalism-investigatie` (owner, 2026-11-16).
- [ ] Confirm that `facebook.com` and `instagram.com` stay in `data/colectare-interzisa.csv` (the builder added them).
- [x] Dark mode: none until the design system has one (owner, 2026-11-16).
- [ ] Choose social icons: the site draws six simple glyphs, the rest show a letter.

- [ ] Create the GitHub repo (`gov2-ro/...`) and push.
- [-] Create a deploy key on `gov2-ro/gov2-alpha-sunrise`. Dropped: that repo is a hand-copied index with no deployment; `scripts/deploy.sh` replaces the workflow.
- [ ] Write `.env` (`DEPLOY_HOST`, `DEPLOY_PATH`), then run `scripts/deploy.sh --dry-run` and `scripts/deploy.sh`.
- [ ] Confirm the licence (data CC BY 4.0, code MIT?).
- [ ] Decide the counties of Átlátszó Erdély (`acoperire=regional`).
- [ ] Review the `propus` rows (genstiri, politicalaminut, daredeseama).
- [ ] Decide on `romania-te-iubesc` (ProTV): hidden with `stare=ascuns` on 2026-11-16, because it does not meet the independence criterion. Remove the row or keep it hidden.
- [ ] gov2.ro: link the list from `index.html` and `llms.txt` (project `gov2.ro`).
- [ ] gov2-ro.github.io: redirect `repository/jurnalism-independent/` to `https://gov2.ro/liste/jurnalism/`.

## Later

- [ ] Add `descriere_scurta` to the 16 accepted rows that lack it (validate warns). The alpha page gave 16 of 32.
- [ ] Owner: review the 5 long alpha texts moved to `descriere` (captura, ctrlf (was drepturisistrambe), explicativ, factual, investigatiimedia). Write a short text of 90 characters or less for each.
- [ ] Owner: decide the donation page of Snoop. `data/publicatii.csv` has `/sustine/`; the alpha page has `/cum-ne-finantam/`.
- [ ] Owner: review `stiri-craiova` ("Craiova") and `starea-natiei` ("Dragoș Pătraru. Vasile Nicolae ..."). The alpha text is a weak description.
- [ ] Deploy: `site/img/` holds images of hidden and `propus` rows; the deploy copies them. Copy only the images of published rows, or accept it.
- [ ] Profiler: `dw-romania` screenshot shows a consent dialog; `liber-in-teleorman` shows an advert; `republica` image is blank grey; `iscoada` image is a broken render.
- [ ] Site: a keyboard user opens the panel with Enter on a focused row. Check this with a screen reader.
- [x] Profiler: `de-braila` timed out in the browser pass; fixed in v0.2 (wait for `domcontentloaded`).
- [ ] Profiler: `dw-romania`, `investigatiimedia`, `romania-te-iubesc` have no `latest_post`.

- [x] Site: the filter block filled the first screen. v0.2 has a list table, one filter row and an optional sidebar.
- [ ] Átlátszó Erdély has `categorie=local` and `acoperire=national` as a stopgap. Set `regional` and the counties when the owner decides.
- [ ] Clean `.gitignore`: it is a copy from another project. It works (`!/data/*.csv` keeps the data), but most rules do not apply here.

- [ ] Upgrade the design system from v0.9.1 to the newest tag (v0.17.1 on 2026-11-17). From v0.10.0 the fonts are local files: copy `fonts.css` and `fonts/` too. v0.9.1 was chosen by a wrong tag sort.
- [ ] Turn on `SHOW_ACTIVITY` in `site/app.js` when a scheduled profiler run keeps `latest_post` fresh.
- [ ] Turn on `SHOW_FOLLOWERS` in `site/app.js` when `ecou` updates `urmaritori.csv`.
- [ ] Turn on the "Date actualizate la …" note in the footer (`#generated` in `site/index.html`, text in `app.js` `init`) with the two flags above.
- [ ] Re-render `site/img/share.png` (`uv run scripts/share_image.py`) when the list grows.
- [ ] Snoop donation page: `snoop.ro/sustine/` (data) or `snoop.ro/cum-ne-finantam/` (alpha)? Owner decides.
- [ ] Rewrite the weak alpha descriptions: `stiri-craiova` ("Craiova"), `starea-natiei`, `bihoreanul` (ends in "- eBihoreanul.ro").

- [ ] Profiler: Rise Project's icon is the WordPress logo (a default site icon). Prefer `apple-touch-icon` or the og image when the favicon is a platform default.
- [ ] Mobile (360 px): the header, the toolbar, 7 filter buttons and the jump links fill the first screen. Put the filters behind one "Filtre" button on phones.
- [ ] Remove the dead CSS of the old cards and of the table header (`.jl-card`, `.jl-cover`, `thead`, `.jl-sorthead`).
- [ ] Add the first `cultural` outlets.
- [ ] Refresh follower counts with `~/devbox/scraping/ecou`. It appends dated rows to `data/urmaritori.csv` with `sursa` = `ecou`. Read its README first, and check that `sursa` = `ecou` passes `validate.py`. Until then, counts are entered by hand.
- [ ] Scheduled profiler run (monthly) that opens a PR with `profil.csv` changes.

## Verified limits

- [-] Automated follower counts: Facebook, Instagram, TikTok and X block automated reads or forbid them in their terms. No script in this repo collects counts. The external tool `ecou` will collect them later (see *Later*).
