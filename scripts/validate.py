"""Check the data before it is merged (CI on every PR). Stdlib only.

    python3 scripts/validate.py                 # check data/
    python3 scripts/validate.py --publication   # also fail on `propus` rows (the deploy gate)
    python3 scripts/validate.py --data-dir DIR  # check another data folder (tests)

Exit 1 on an error. A warning does not fail. Messages are `file:line: level: text`;
with GITHUB_ACTIONS=true they are GitHub annotations.
"""
import argparse
import csv
import os
import re
import sys
from datetime import date
from pathlib import Path

from common import (DATA, INTERZIS_COLS, PUBLICATII_COLS, URMARITORI_COLS, identity, split_links, split_list,
                    vocab)

SLUG = re.compile(r"^[a-z0-9]+(-[a-z0-9]+)*$")
GH = os.environ.get("GITHUB_ACTIONS") == "true"
URL_FIELDS = ("url", "pagina_despre", "pagina_echipa", "pagina_donatii")
# (column, vocabulary field, is a list)
CODE_FIELDS = [
    ("categorie", "categorie", False), ("tip", "tip", True), ("format", "format", True),
    ("acoperire", "acoperire", False), ("judete", "judet", True), ("limba", "limba", True),
    ("metode_donatii", "metoda_donatie", True), ("stare", "stare", False),
    ("clasificare_stare", "clasificare_stare", False),
]
REQUIRED = ("slug", "nume", "url", "categorie", "format", "acoperire", "limba", "clasificare_stare", "data_adaugarii")


class Report:
    def __init__(self):
        self.errors = 0
        self.warnings = 0

    def add(self, level: str, path: Path, line: int, msg: str):
        if level == "error":
            self.errors += 1
        else:
            self.warnings += 1
        try:
            shown = path.relative_to(Path.cwd())
        except ValueError:
            shown = path
        print(f"::{level} file={shown},line={line}::{msg}" if GH else f"{shown}:{line}: {level}: {msg}")


def good_date(s: str) -> bool:
    if not re.fullmatch(r"\d{4}-\d\d-\d\d", s):
        return False
    try:
        date.fromisoformat(s)
    except ValueError:
        return False
    return True


def is_url(s: str) -> bool:
    return bool(re.match(r"^https?://\S+$", s))


def read_rows(path: Path, cols: list[str], rep: Report):
    """Rows as (line, dict), or None when the file or its header is wrong."""
    if not path.exists():
        rep.add("error", path, 1, "fișierul lipsește")
        return None
    with open(path, encoding="utf-8-sig", newline="") as f:
        reader = csv.DictReader(f)
        header = reader.fieldnames or []
        missing = [c for c in cols if c not in header]
        extra = [c for c in header if c not in cols]
        if missing:
            rep.add("error", path, 1, f"lipsesc coloanele: {', '.join(missing)}")
        if extra:
            rep.add("error", path, 1, f"coloane necunoscute: {', '.join(extra)}")
        if missing or extra:
            return None
        return [(reader.line_num, {k: (v or "").strip() for k, v in r.items() if k}) for r in reader]


def check_publicatii(path: Path, voc: dict, rep: Report, publication: bool):
    rows = read_rows(path, PUBLICATII_COLS, rep)
    if rows is None:
        return set()
    slugs: dict[str, int] = {}
    idents: dict[str, str] = {}
    for line, r in rows:
        tag = r["slug"] or "?"
        err = lambda m: rep.add("error", path, line, f"{tag}: {m}")
        for c in REQUIRED:
            if not r[c]:
                err(f"lipsește {c}")
        if r["slug"] and not SLUG.match(r["slug"]):
            err("slug invalid (litere mici, cifre, cratime)")
        if r["slug"]:
            if r["slug"] in slugs:
                err(f"slug duplicat (rândul {slugs[r['slug']]})")
            slugs.setdefault(r["slug"], line)
        for c in URL_FIELDS:
            if r[c] and not is_url(r[c]):
                err(f"{c} nu începe cu http: {r[c]}")
        for link in split_links(r["linkuri"]):
            if not is_url(link):
                err(f"link invalid în linkuri: {link}")
        if is_url(r["url"]):
            ident = identity(r["url"])
            if ident in idents:
                err(f"domeniu duplicat '{ident}' (ca {idents[ident]})")
            idents.setdefault(ident, r["slug"])
        for col, field, is_list in CODE_FIELDS:
            codes = split_list(r[col]) if is_list else ([r[col]] if r[col] else [])
            for code in codes:
                if code not in voc.get(field, {}):
                    err(f"cod necunoscut în {col}: '{code}'")
        judete = split_list(r["judete"])
        if r["acoperire"] in ("local", "regional") and not judete:
            err(f"acoperire {r['acoperire']} fără județe")
        if r["acoperire"] == "national" and judete:
            err("acoperire națională cu județe")
        if r["data_adaugarii"] and not good_date(r["data_adaugarii"]):
            err(f"data_adaugarii invalidă: {r['data_adaugarii']}")
        if r["an_infiintare"] and not re.fullmatch(r"\d{4}", r["an_infiintare"]):
            err(f"an_infiintare nu are patru cifre: {r['an_infiintare']}")
        if len(r["descriere_scurta"]) > 90:
            err(f"descriere_scurta are {len(r['descriere_scurta'])} caractere (maximum 90)")
        if publication and r["clasificare_stare"] == "propus":
            err("rând propus; publicarea cere doar rânduri acceptate")
        if r["clasificare_stare"] == "acceptat" and not r["descriere_scurta"]:
            rep.add("warning", path, line, f"{tag}: rând acceptat fără descriere_scurta")
    return set(slugs)


def check_urmaritori(path: Path, slugs: set, voc: dict, rep: Report):
    rows = read_rows(path, URMARITORI_COLS, rep)
    if rows is None:
        return
    for line, r in rows:
        tag = f"{r['slug'] or '?'}/{r['retea']}"
        err = lambda m: rep.add("error", path, line, f"{tag}: {m}")
        if r["slug"] not in slugs:
            err("slug necunoscut")
        if r["retea"] not in voc.get("retea", {}):
            err(f"rețea necunoscută: '{r['retea']}'")
        if not re.fullmatch(r"\d+", r["valoare"]):
            err(f"valoare nu este număr întreg: '{r['valoare']}'")
        if not good_date(r["data"]):
            err(f"dată invalidă: '{r['data']}'")
        if not r["sursa"]:
            err("lipsește sursa")


def check_interzis(path: Path, rep: Report):
    if not path.exists():
        return
    rows = read_rows(path, INTERZIS_COLS, rep)
    for line, r in rows or []:
        err = lambda m: rep.add("error", path, line, f"{r['gazda'] or '?'}: {m}")
        if not r["gazda"]:
            err("lipsește gazda")
        elif not re.fullmatch(r"[a-z0-9.-]+\.[a-z]{2,}", r["gazda"]):
            err("gazda trebuie să fie un nume de gazdă, fără schemă și fără cale")
        if not r["motiv"]:
            err("lipsește motivul")
        if r["data"] and not good_date(r["data"]):
            err(f"dată invalidă: '{r['data']}'")


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--data-dir", type=Path, default=DATA, help="data folder (default: data/)")
    ap.add_argument("--publication", action="store_true", help="fail on `propus` rows, as the deploy does")
    args = ap.parse_args(argv)
    d = args.data_dir.resolve()
    rep = Report()
    voc = vocab(d) if (d / "vocabular.csv").exists() else {}
    if not voc:
        rep.add("error", d / "vocabular.csv", 1, "vocabularul lipsește sau este gol")
    slugs = check_publicatii(d / "publicatii.csv", voc, rep, args.publication)
    check_urmaritori(d / "urmaritori.csv", slugs, voc, rep)
    check_interzis(d / "colectare-interzisa.csv", rep)
    print(f"{rep.errors} erori, {rep.warnings} avertismente", file=sys.stderr)
    return 1 if rep.errors else 0


if __name__ == "__main__":
    sys.exit(main())
