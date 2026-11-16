"""Shared paths, column lists, loaders and the host checks for the scripts. Stdlib only."""
import csv
import re
from functools import lru_cache
from pathlib import Path
from urllib.parse import urlparse

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data"
SITE = ROOT / "site"

# Column order follows docs/DATA-SCHEMA.md.
PUBLICATII_COLS = [
    "slug", "nume", "url", "categorie", "tip", "format", "acoperire", "judete", "limba",
    "descriere_scurta", "descriere", "editor", "an_infiintare", "pagina_despre", "pagina_echipa",
    "pagina_donatii", "metode_donatii", "linkuri", "stare", "clasificare_stare", "nota", "data_adaugarii",
]
URMARITORI_COLS = ["slug", "retea", "valoare", "data", "sursa"]
INTERZIS_COLS = ["gazda", "motiv", "data", "nota"]
PROFIL_COLS = [
    "slug", "status", "http_code", "final_url", "title", "meta_desc", "og_title", "og_desc", "lang",
    "og_image", "screenshot", "icon", "social", "about_url", "team_url", "donate_url", "contact_url",
    "newsletter_url", "rss_url", "donation_methods", "latest_post", "first_capture", "cert_first", "profiled_at",
]
PROFIL_STATUS = ("online", "redirect", "offline", "eroare", "colectare-interzisa")
FORBIDDEN_STATE = "colectare-interzisa"

# Hosts where one domain holds many outlets: the identity is the host plus the first path segment.
SHARED_HOSTS = ("substack.com", "facebook.com", "instagram.com", "youtube.com", "patreon.com")

# Profile hosts by network. A host matches itself and its subdomains (m.facebook.com, name.substack.com).
SOCIAL_HOSTS = {
    "facebook.com": "facebook", "fb.com": "facebook", "fb.me": "facebook",
    "instagram.com": "instagram",
    "youtube.com": "youtube", "youtu.be": "youtube",
    "x.com": "x", "twitter.com": "x",
    "tiktok.com": "tiktok",
    "linkedin.com": "linkedin",
    "bsky.app": "bluesky",
    "threads.net": "threads", "threads.com": "threads",
    "mastodon.social": "mastodon", "mastodon.online": "mastodon", "mastodon.ro": "mastodon",
    "t.me": "telegram", "telegram.me": "telegram",
    "substack.com": "substack",
    "patreon.com": "patreon",
}
# Share buttons and other URLs that are not a profile page.
SHARE = re.compile(r"sharer|/share|intent/|shareArticle|/dialog/|/plugins/|/hashtag/|/watch\?|/embed/|/events/|/groups/|/tr\?", re.I)

# Hosts of donation tools, by method code (field `metoda_donatie`).
DONATION_HOSTS = {
    "paypal.com": "paypal", "paypal.me": "paypal",
    "patreon.com": "patreon",
    "presspay.ro": "presspay",
    "stripe.com": "stripe", "buy.stripe.com": "stripe",
    "revolut.me": "revolut",
    "euplatesc.ro": "euplatesc",
    "buymeacoffee.com": "buymeacoffee",
}


def read_csv(path: Path) -> list[dict]:
    with open(path, encoding="utf-8-sig", newline="") as f:
        return [{k: (v or "").strip() for k, v in r.items() if k} for r in csv.DictReader(f)]


def write_csv(path: Path, rows: list[dict], cols: list[str]):
    with open(path, "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=cols, extrasaction="ignore", lineterminator="\n")
        w.writeheader()
        w.writerows(rows)


def vocab(data_dir: Path = DATA) -> dict[str, dict[str, dict]]:
    """The vocabulary as {camp: {cod: row}}."""
    out: dict[str, dict[str, dict]] = {}
    for r in read_csv(data_dir / "vocabular.csv"):
        out.setdefault(r["camp"], {})[r["cod"]] = r
    return out


def split_list(cell: str) -> list[str]:
    """A list cell: comma-separated codes, the main one first. No duplicates."""
    return list(dict.fromkeys(x.strip() for x in (cell or "").split(",") if x.strip()))


def split_links(cell: str) -> list[str]:
    """A link list: URLs separated by spaces or newlines."""
    return [x for x in re.split(r"\s+", (cell or "").strip()) if x]


def host_of(url: str) -> str:
    """Lower-case host without a leading `www.`, or an empty string."""
    try:
        h = (urlparse(url.strip()).hostname or "").lower().rstrip(".")
    except ValueError:
        return ""
    return h.removeprefix("www.")


def domain_of(url: str) -> str:
    return host_of(url)


def identity(url: str) -> str:
    """The key that must be unique per outlet: the domain, or domain plus first path segment on a shared host."""
    host = host_of(url)
    if host in SHARED_HOSTS:
        first = urlparse(url.strip()).path.strip("/").split("/")[0].lower()
        return f"{host}/{first}" if first else host
    return host


def host_matches(host: str, listed: str) -> bool:
    """True when `host` is `listed` or a subdomain of it, by whole labels."""
    return host == listed or host.endswith("." + listed)


def lookup_host(url: str, table: dict[str, str]) -> str:
    """The value of the table entry that covers the host of `url` (the longest listed host wins), or an empty string."""
    host = host_of(url)
    best = ""
    for listed in table:
        if host_matches(host, listed) and len(listed) > len(best):
            best = listed
    return table[best] if best else ""


def network_of(url: str) -> str:
    return lookup_host(url, SOCIAL_HOSTS)


# --- Hosts that forbid automated access ----------------------------------------------------------
FORBIDDEN_PATH = DATA / "colectare-interzisa.csv"


class ForbiddenHost(Exception):
    """Raised in place of a request to a listed host. `row` is the line of the list that covers the URL."""

    def __init__(self, url: str, row: dict):
        super().__init__(f"{FORBIDDEN_STATE}: {url} ({row.get('motiv', '')})")
        self.url, self.row = url, row


@lru_cache(maxsize=None)
def _forbidden_rows(path: str) -> tuple[dict, ...]:
    p = Path(path)
    if not p.exists():
        return ()
    return tuple(r for r in read_csv(p) if r.get("gazda"))


def forbidden(url: str, rows: list[dict] | None = None) -> dict | None:
    """The row of data/colectare-interzisa.csv that covers the host of `url` (the host and its subdomains), else None.
    `rows` replaces the file (tests)."""
    host = host_of(url)
    if not host:
        return None
    for row in _forbidden_rows(str(FORBIDDEN_PATH)) if rows is None else rows:
        listed = row.get("gazda", "").strip().lower().rstrip(".").removeprefix("www.")
        if listed and host_matches(host, listed):
            return row
    return None


def refuse_forbidden(url: str, rows: list[dict] | None = None):
    """Raise ForbiddenHost when `url` is on a listed host. Call it before every request and for each redirect hop."""
    row = forbidden(url, rows)
    if row is not None:
        raise ForbiddenHost(url, row)


def browser_args() -> list[str]:
    """Chromium arguments that make every listed host unresolvable, so that no browser request reaches it."""
    rules = []
    for row in _forbidden_rows(str(FORBIDDEN_PATH)):
        h = row["gazda"].strip().lower().removeprefix("www.")
        rules += [f"MAP {h} ~NOTFOUND", f"MAP *.{h} ~NOTFOUND"]
    return [f"--host-resolver-rules={', '.join(rules)}"] if rules else []
