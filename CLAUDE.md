# CLAUDE.md

This file gives guidance to Claude Code when it works in this repository.

Jurnalism independent: a curated list of Romanian independent news outlets, published as a
static site at https://gov2.ro/liste/jurnalism/. The list starts with investigative outlets.
It will grow to other classes (local, fact-checking, cultural). It is the small sibling of
`../awesome-civetch` (civtech.gov2.ro): same habits, far fewer features.

User-facing text (site UI, README, column names, vocabulary codes) is in Romanian with
diacritics. Code, comments and agent docs are in English.

## Commands

```sh
python3 scripts/validate.py                 # check the data (CI on every PR); --publication fails on `propus` rows
python3 scripts/build.py                    # write site/data.json and site/llms.txt (acceptat rows only)
python3 scripts/build.py --allow-draft --site-dir <dir>   # preview with `propus` rows, outside site/
python3 -m http.server -d site 8000         # preview at http://localhost:8000
uv run scripts/profile.py                   # profile rows missing from profil.csv
uv run scripts/profile.py --only slug,slug  # profile some rows (--force: all rows, --no-shots: no screenshots)
python3 -m unittest discover -s scripts -p "test_*.py" -v   # all tests (CI runs this)
uv run scripts/share_image.py               # render site/img/share.png (og image) from site/data.json; run after a large list change
scripts/deploy.sh --dry-run                 # show what a deploy copies to the host in .env; drop --dry-run to deploy
```

`validate.py` and `build.py` are stdlib-only (CI uses Python 3.12). `profile.py` declares its
dependencies inline (PEP 723) and must run with `uv run`. It uses Playwright for screenshots.
After a change to the scripts, run `validate.py`, then `build.py`, then the tests.

## Data pipeline

```
data/publicatii.csv, vocabular.csv, urmaritori.csv   (human-edited)
        │  scripts/profile.py → data/profil.csv + site/img/{og,icon}/   (generated)
        ▼
scripts/build.py → site/data.json, site/llms.txt → site/app.js (vanilla JS)
```

- Columns and rules: `docs/DATA-SCHEMA.md`. `scripts/common.py` holds the column lists and
  the loaders. A new column needs a change in `common.py`, `validate.py`, `build.py` and
  `docs/DATA-SCHEMA.md`.
- Codes come from `data/vocabular.csv` only. Do not invent a code in a data row. To add a
  class of outlets, add a `categorie` row to the vocabulary; the code needs no change.
- Never hand-edit generated files: `data/profil.csv`, `site/data.json`, `site/llms.txt`,
  `site/img/`.
- `profile.py` never writes `publicatii.csv`. It proposes about, team and donation pages in
  `profil.csv`. A person copies a value into `publicatii.csv` when it is correct.
- Follower counts (`data/urmaritori.csv`) are entered by hand, with the date. No script
  collects them, because the platforms forbid automated reads.
- Hosts that forbid automated access are in `data/colectare-interzisa.csv`.
  `common.forbidden(url)` is the one check. Call it before every request and every redirect.
  A new request path in a script must call it too.
- `site/vendor/gov2-ds/` is a copy of `gov2ro-design-system` at a pinned tag. Do not edit it;
  replace it with a newer tag.
- The site runs under `/liste/jurnalism/`. Use relative paths only in `site/`.
- Hand-added links (social profiles, newsletters) go into `linkuri` in `publicatii.csv`, never into `profil.csv`. The next profiler run rewrites `profil.csv`.
- `site/app.js` has two flags: `SHOW_ACTIVITY` (latest post) and `SHOW_FOLLOWERS` (follower counts). Both are `false` until the data is refreshed on a schedule. Stale dates and counts mislead readers.
- Links to outside sites open in a new tab (`target="_blank" rel="noopener"`).
- To add an outlet, use `/add-new-url <url>` (`.claude/commands/add-new-url.md`).

## Deployment

- `scripts/deploy.sh [--dry-run]` deploys by hand. It runs `validate.py`, builds into a
  temporary folder (`acceptat` rows only) and copies it with rsync to the host in `.env`
  (`DEPLOY_HOST`, `DEPLOY_PATH`; see `.env.example`). Git ignores `.env`.
- The script refuses to run when `data/`, `scripts/` or `site/` has uncommitted changes.
- gov2.ro has no deployment procedure of its own. The owner copies its index by hand.
  `liste/jurnalism/` on the host holds this list only.
- `.github/workflows/validate.yml` runs `validate.py`, `build.py` and the tests on PRs and
  pushes. No workflow deploys.
- The links to this list from gov2.ro (`index.html`, `llms.txt`) and the redirect from the
  old page (`gov2-ro.github.io/repository/jurnalism-independent/`) belong to other projects.
  Report a change there to the owner; do not edit those repos.

## Tone of voice

Follow Simplified Technical English (ASD-STE100) for docs, error messages and agent-facing
text:

- One instruction per sentence; at most ~20 words (procedures), ~25 (descriptive).
- Active voice; name the actor.
- Simple tenses.
- One word, one meaning; the same term every time.
- No noun clusters over three words; keep the articles.
- Keep every condition and qualifier.

## Process notes

Two files carry the project's memory between sessions. Read both before you start.

**`docs/BACKLOG.md`** — roadmap, tasks, bugs. Statuses: `[ ]` open, `[~]` in progress, `[x]`
done, `[-]` dropped.
- Flip an item to `[x]` in the same change that finishes it.
- Add a defect or deferred work when you find it.
- Mark a dead end `[-]` **with the reason**, under *Verified limits*, so that nobody
  investigates it again.

**`docs/ACTIVITY.md`** — dated entries, newest first, each with **Done / Hard / Decided**.
- Add an entry when a chunk of work lands.
- A decision carries its rationale and the cost of the alternative.
- Record wrong turns, and say what was measured and what was assumed.

**Versions follow the work.** After each committed chunk, check what changed since the last
tag. For a new capability or a decision that changes a spec, bump the minor version; for a
correction only, bump the patch. Add a line to `docs/RELEASES.md`, commit, and tag the commit
`vX.Y.Z`. Do this without asking, and say when you did. Pushing and publishing happen only
when the owner asks.

## Opus designs, Sonnet builds

- **Opus** writes specs and briefs (`docs/brief-*.md`), makes and records decisions, and
  reviews Sonnet's results against the brief.
- **Sonnet** carries out a brief: code, measurements, data changes, and the activity and
  backlog entries for that work.
- **Opus does the work itself** when the task is a few lines, or when the design still moves.

**Sonnet stops and asks** when a step would change a spec, a column, the vocabulary, or a
file outside this repo. It reports what it measured and what it assumed.
