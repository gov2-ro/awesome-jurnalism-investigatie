"""Merge publicatii.csv, urmaritori.csv and profil.csv into site/data.json and site/llms.txt. Stdlib only.

    python3 scripts/build.py                                  # public rows (acceptat, not ascuns) into site/
    python3 scripts/build.py --allow-draft --site-dir DIR      # preview with `propus` rows, outside site/
    python3 scripts/build.py --data-dir DIR --site-dir DIR     # tests

The output is byte-stable: sorted keys, and `generated` is the newest data date, not the clock.
A curated column wins over the profiler column with the same meaning; the profiler fills it when empty.
With --site-dir, the build first copies the static files of site/ there, so the preview is complete.
"""
import argparse
import json
import shutil
import sys
from pathlib import Path

from common import (DATA, SITE, network_of, read_csv, split_links, split_list, vocab)

SITE_URL = "https://gov2.ro/liste/jurnalism/"
GENERATED = ("data.json", "llms.txt")


def load_profil(data_dir: Path) -> dict[str, dict]:
    path = data_dir / "profil.csv"
    return {r["slug"]: r for r in read_csv(path)} if path.exists() else {}


def newest_followers(rows: list[dict]) -> dict[str, dict[str, dict]]:
    """{slug: {retea: {valoare, data}}}: the newest row per slug and network (the rows are the history)."""
    out: dict[str, dict[str, dict]] = {}
    for r in rows:
        try:
            value = int(r["valoare"])
        except ValueError:
            continue
        cur = out.setdefault(r["slug"], {}).get(r["retea"])
        if cur is None or r["data"] > cur["data"]:
            out[r["slug"]][r["retea"]] = {"valoare": value, "data": r["data"]}
    return out


def social_of(profil: dict, linkuri: str) -> dict[str, str]:
    """Profile links by network: the profiler's, then the curated `linkuri` (which win)."""
    social: dict[str, str] = {}
    try:
        found = json.loads(profil.get("social") or "{}")
    except ValueError:
        found = {}
    if isinstance(found, dict):
        social.update({k: v for k, v in found.items() if v})
    for link in split_links(linkuri):
        net = network_of(link)
        if net:
            social[net] = link
    return dict(sorted(social.items()))


def build_item(row: dict, profil: dict, followers: dict) -> dict:
    def pick(curated: str, profiled: str) -> str:
        return row[curated] or profil.get(profiled, "")

    methods = split_list(row["metode_donatii"]) or split_list(profil.get("donation_methods", ""))
    total = sum(v["valoare"] for v in followers.values())
    return {
        "slug": row["slug"],
        "nume": row["nume"],
        "url": row["url"],
        "categorie": row["categorie"],
        "tip": split_list(row["tip"]),
        "format": split_list(row["format"]),
        "acoperire": row["acoperire"],
        "judete": split_list(row["judete"]),
        "limba": split_list(row["limba"]),
        "descriere_scurta": row["descriere_scurta"],
        "descriere": row["descriere"],
        "editor": row["editor"],
        "an_infiintare": row["an_infiintare"],
        "about_url": pick("pagina_despre", "about_url"),
        "team_url": pick("pagina_echipa", "team_url"),
        "donate_url": pick("pagina_donatii", "donate_url"),
        "contact_url": profil.get("contact_url", ""),
        "newsletter_url": profil.get("newsletter_url", ""),
        "rss_url": profil.get("rss_url", ""),
        "metode_donatii": methods,
        "social": social_of(profil, row["linkuri"]),
        "urmaritori": dict(sorted(followers.items())),
        "urmaritori_total": total,
        "status": row["stare"] or profil.get("status", ""),
        "og_image": profil.get("og_image", ""),
        "screenshot": profil.get("screenshot", "") == "1",
        "icon": profil.get("icon", ""),
        "latest_post": profil.get("latest_post", ""),
        "first_capture": profil.get("first_capture", ""),
        "nota": row["nota"],
        "clasificare_stare": row["clasificare_stare"],
        "data_adaugarii": row["data_adaugarii"],
    }


def is_public(row: dict, allow_draft: bool) -> bool:
    if row["stare"] == "ascuns":
        return False
    return row["clasificare_stare"] == "acceptat" or (allow_draft and row["clasificare_stare"] == "propus")


def build_data(data_dir: Path, allow_draft: bool = False) -> dict:
    voc = vocab(data_dir)
    profil = load_profil(data_dir)
    followers = newest_followers(read_csv(data_dir / "urmaritori.csv"))
    rows = [r for r in read_csv(data_dir / "publicatii.csv") if is_public(r, allow_draft)]
    rows.sort(key=lambda r: r["slug"])
    items = [build_item(r, profil.get(r["slug"], {}), followers.get(r["slug"], {})) for r in rows]
    dates = [r["data_adaugarii"] for r in rows] + [profil[r["slug"]]["profiled_at"] for r in rows
                                                    if r["slug"] in profil and profil[r["slug"]].get("profiled_at")]
    return {
        "generated": max(dates, default=""),
        "vocab": {camp: {cod: row["eticheta"] for cod, row in codes.items()} for camp, codes in voc.items()},
        # JSON keys are sorted on write, so the vocabulary order (e.g. of the sections) travels as lists.
        "order": {camp: list(codes) for camp, codes in voc.items()},
        "items": items,
    }


def llms_txt(data: dict) -> str:
    cats = data["vocab"].get("categorie", {})
    lines = [
        "# Jurnalism independent din România",
        "",
        "> Listă curatoriată de publicații independente din România, cu accent pe investigație. "
        f"Pagina: {SITE_URL}",
        "",
    ]
    for it in data["items"]:
        line = f"- [{it['nume']}]({it['url']}) — {cats.get(it['categorie'], it['categorie'])}"
        if it["descriere_scurta"]:
            line += f". {it['descriere_scurta']}"
        lines.append(line)
    return "\n".join(lines) + "\n"


def write_outputs(data: dict, site_dir: Path):
    site_dir.mkdir(parents=True, exist_ok=True)
    (site_dir / "data.json").write_text(
        json.dumps(data, ensure_ascii=False, sort_keys=True, indent=1) + "\n", encoding="utf-8")
    (site_dir / "llms.txt").write_text(llms_txt(data), encoding="utf-8")


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--data-dir", type=Path, default=DATA)
    ap.add_argument("--site-dir", type=Path, default=SITE)
    ap.add_argument("--allow-draft", action="store_true", help="include `propus` rows (never into site/)")
    args = ap.parse_args(argv)
    site_dir = args.site_dir.resolve()
    if args.allow_draft and site_dir == SITE.resolve():
        ap.error("--allow-draft needs a --site-dir outside site/")
    data = build_data(args.data_dir.resolve(), args.allow_draft)
    if site_dir != SITE.resolve():
        shutil.copytree(SITE, site_dir, dirs_exist_ok=True, ignore=shutil.ignore_patterns(*GENERATED))
    write_outputs(data, site_dir)
    print(f"{len(data['items'])} publicații în {site_dir / 'data.json'}", file=sys.stderr)
    return 0


if __name__ == "__main__":
    sys.exit(main())
