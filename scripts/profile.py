# /// script
# requires-python = ">=3.11"
# dependencies = ["httpx>=0.27", "selectolax>=0.3", "pillow>=10", "playwright>=1.48"]
# ///
"""Profile the outlets: liveness, metadata, image, icon, linked pages, donation methods, activity, age.

    uv run scripts/profile.py                  # rows that are not yet in data/profil.csv
    uv run scripts/profile.py --only a,b       # only these slugs
    uv run scripts/profile.py --force          # every row again
    uv run scripts/profile.py --no-shots       # no browser pass (no screenshots, no recheck of `eroare`)

Writes data/profil.csv, site/img/og/<slug>.webp (max width 800) and site/img/icon/<slug>.png (64 px).
It never writes data/publicatii.csv. It makes one request at a time per host, with timeouts and no
retries beyond one. A host in data/colectare-interzisa.csv gets no request (not for a page, an image, a feed,
a sitemap, a screenshot or a redirect); its `status` is `colectare-interzisa`.
"""
from __future__ import annotations

import argparse
import asyncio
import io
import json
import re
import sys
import time
import unicodedata
import xml.etree.ElementTree as ET
from datetime import date, datetime
from pathlib import Path
from urllib.parse import urljoin, urlparse

try:
    import httpx
except ImportError:  # the pure helpers (and the tests) work without the libraries; main() asks for them
    httpx = None
try:
    from PIL import Image, ImageOps
except ImportError:
    Image = ImageOps = None
try:
    from selectolax.lexbor import LexborHTMLParser as HTMLParser
except ImportError:
    HTMLParser = None

from common import (DATA, DONATION_HOSTS, FORBIDDEN_STATE, PROFIL_COLS, SHARE, SITE,
                    ForbiddenHost, browser_args, forbidden, host_matches, host_of, identity, lookup_host,
                    network_of, read_csv, refuse_forbidden, write_csv)

UA = "gov2.ro jurnalism-list profiler (+https://gov2.ro/liste/jurnalism/)"
HEADERS = {"User-Agent": UA, "Accept-Language": "ro,en;q=0.8"}
OG_DIR = SITE / "img" / "og"
ICON_DIR = SITE / "img" / "icon"
OG_WIDTH = 800
ICON_SIZE = 64
MIN_OG_WIDTH = 400  # narrower images count as missing
MAX_HTML = 3_000_000
MAX_IMG = 12_000_000
GAP = 1.0  # seconds between two requests to one host
SLOW_GAP = {"crt.sh": 3.0, "web.archive.org": 2.0}
COOKIE_CSS = """
#onetrust-banner-sdk, #onetrust-consent-sdk, #CybotCookiebotDialog, .cc-window, .cc-banner,
#cookie-law-info-bar, .cky-consent-container, #cmplz-cookiebanner-container, .cookie-notice-container,
#cookie-notice, .fc-consent-root, #usercentrics-root, [id*="cookie-banner" i], [class*="cookie-banner" i],
[id*="cookieconsent" i], [class*="cookieconsent" i], [class*="consent-banner" i], [aria-label*="cookie" i]
{ display: none !important; }
"""


# Titles of default server pages and parked domains. A screenshot of such a page is useless as a cover.
DEFAULT_PAGE_TITLES = (
    "test page", "testing 123", "welcome to nginx", "apache2 ubuntu default", "apache2 debian default", "iis windows server",
    "default web site page", "index of /", "domain is for sale", "domain for sale", "this domain is parked", "parked domain",
    "account suspended", "site not found", "403 forbidden", "404 not found", "access denied", "just a moment",
)


def is_default_page(title: str) -> bool:
    """True when the page title is that of a default server page, an error page or a parked domain."""
    t = title.casefold()
    return any(w in t for w in DEFAULT_PAGE_TITLES)


def log(*a):
    print(*a, file=sys.stderr, flush=True)


def clean(s: str) -> str:
    return re.sub(r"\s+", " ", s or "").strip()


def reg_domain(host: str) -> str:
    return ".".join(host.lower().removeprefix("www.").split(".")[-2:])


def meta(tree, *names: str) -> str:
    for n in names:
        node = tree.css_first(f'meta[property="{n}"]') or tree.css_first(f'meta[name="{n}"]')
        if node and (v := (node.attributes.get("content") or "").strip()):
            return v
    return ""


# --- Page parsing (pure; tested on saved HTML) -----------------------------------------------------

def ascii_lower(s: str) -> str:
    return unicodedata.normalize("NFKD", s or "").encode("ascii", "ignore").decode().lower()


PAGE_WORDS = {
    "about_url": ["despre", "about", "cine-suntem", "despre-noi", "about-us", "misiune"],
    "team_url": ["echipa", "redactia", "team", "colaboratori"],
    "donate_url": ["sustine", "sustineti", "doneaza", "donatii", "donate", "abonare", "aboneaza", "subscribe", "support",
                   "sprijina"],
    "contact_url": ["contact"],
    "newsletter_url": ["newsletter"],
}
# Hosts that are not the outlet's own site but can hold its donation page or newsletter.
EXTERNAL_OK = {"donate_url": ("patreon.com", "presspay.ro", "substack.com"), "newsletter_url": ("substack.com",)}


def _path_match(path: str, words: list[str]) -> bool:
    segs = [s for s in ascii_lower(path).split("/") if s]
    if not segs or len(segs) > 3:
        return False
    pat = re.compile(r"(?:%s)(?:-[a-z0-9-]*)?" % "|".join(re.escape(w) for w in words))
    if len(segs) > 1 and re.fullmatch(r"[a-z]{1,2}", segs[0]):  # a language prefix: /ro/despre
        segs = segs[1:]
    return bool(pat.fullmatch(segs[0]))


def _text_match(text: str, words: list[str]) -> bool:
    t = ascii_lower(clean(text))
    return 0 < len(t) <= 40 and any(re.search(r"\b%s\b" % re.escape(w.replace("-", " ")), t.replace("-", " ")) for w in words)


def find_pages(tree, base: str) -> dict[str, str]:
    """The about, team, donation, contact, newsletter and RSS URLs that the homepage links, by path and anchor text.
    Same-site links only, except Patreon, Substack and PressPay for donations (and Substack for the newsletter).
    A path match scores 2, an anchor match scores 1; the first link with the top score wins."""
    out = {k: "" for k in (*PAGE_WORDS, "rss_url")}
    own = reg_domain(host_of(base))
    best: dict[str, float] = {}
    for a in tree.css("a[href]"):
        href = (a.attributes.get("href") or "").strip()
        if not href or href.startswith(("#", "mailto:", "tel:", "javascript:")):
            continue
        url = urljoin(base, href).split("#")[0]
        u = urlparse(url)
        if u.scheme not in ("http", "https"):
            continue
        host = host_of(url)
        same = reg_domain(host) == own
        text = a.text(separator=" ")
        for key, words in PAGE_WORDS.items():
            external = any(host_matches(host, h) for h in EXTERNAL_OK.get(key, ()))
            if not same and not external:
                continue
            score = (2 if _path_match(u.path, words) else 0) + (1 if _text_match(text, words) else 0)
            if external and not same:
                # An outside page counts when its anchor says so, or when the host is a donation tool (Patreon, PressPay).
                tool = key == "donate_url" and not host_matches(host, "substack.com")
                score = 1 if (_text_match(text, words) or tool) and u.path.strip("/") else 0
            if same and u.path.strip("/") == "" and not u.query:
                score = 0
            if score and score > best.get(key, 0):
                best[key], out[key] = score, url
    for link in tree.css('link[rel="alternate"][href]'):
        typ = (link.attributes.get("type") or "").lower()
        href = link.attributes.get("href") or ""
        if ("rss" in typ or "atom" in typ) and "comment" not in href.lower():
            out["rss_url"] = urljoin(base, href)
            break
    return out


def extract_social(tree, base: str) -> dict[str, str]:
    """One profile link per network. No share buttons, no bare network home pages, no personal LinkedIn pages,
    no link back to the outlet's own host."""
    own = host_of(base)
    social: dict[str, str] = {}
    for a in tree.css("a[href]"):
        href = urljoin(base, (a.attributes.get("href") or "").strip())
        net = network_of(href)
        if not net or host_of(href) == own:
            continue
        path = urlparse(href).path.strip("/")
        if (not path or SHARE.search(href) or net in social
                or (net == "linkedin" and path.startswith("in/"))):
            continue
        social[net] = href.split("#")[0].split("?")[0] if net != "youtube" else href.split("#")[0]
    return social


def donation_methods(trees_and_bases: list[tuple]) -> list[str]:
    """Method codes of the donation tools that the pages link (links, forms, frames and scripts)."""
    found: list[str] = []
    for tree, base in trees_and_bases:
        for node in tree.css("a[href], form[action], iframe[src], script[src]"):
            ref = node.attributes.get("href") or node.attributes.get("action") or node.attributes.get("src") or ""
            code = lookup_host(urljoin(base, ref), DONATION_HOSTS)
            if code and code not in found:
                found.append(code)
    return found


def icon_candidates(tree, base: str) -> list[str]:
    """Icon URLs, best first: the icons that the page declares (largest first), then the usual paths."""
    icons = []
    for link in tree.css("link[rel]"):
        rel = (link.attributes.get("rel") or "").lower()
        if "icon" in rel and link.attributes.get("href"):
            size = re.match(r"(\d+)", link.attributes.get("sizes") or "")
            icons.append((int(size.group(1)) if size else (180 if "apple" in rel else 32), urljoin(base, link.attributes["href"])))
    icons.sort(key=lambda x: -x[0])
    return list(dict.fromkeys([u for _, u in icons] + [urljoin(base, "/apple-touch-icon.png"), urljoin(base, "/favicon.ico")]))


def image_candidates(tree, base: str) -> list[str]:
    imgs = [meta(tree, n) for n in ("og:image:secure_url", "og:image", "og:image:url", "twitter:image", "twitter:image:src")]
    return list(dict.fromkeys(urljoin(base, i) for i in imgs if i and not i.startswith("data:")))


def parse_date(s: str) -> str:
    for fmt in ("%a, %d %b %Y %H:%M:%S %z", "%a, %d %b %Y %H:%M:%S %Z", "%a, %d %b %Y %H:%M %z"):
        try:
            return datetime.strptime(s.strip(), fmt).strftime("%Y-%m-%d")
        except ValueError:
            pass
    m = re.match(r"(\d{4}-\d\d-\d\d)", s.strip())
    return m.group(1) if m else ""


FEED_DATE = re.compile(r"<(?:pubDate|published|updated|dc:date)>\s*([^<]+?)\s*<", re.I)
FEED_PATHS = ["/feed/", "/rss.xml", "/feed.xml", "/atom.xml", "/rss/", "/index.xml"]


def feed_dates(text: str) -> list[str]:
    return [d for d in (parse_date(x) for x in FEED_DATE.findall(text)) if d]


# --- Network ------------------------------------------------------------------------------------

class Fetcher:
    """One httpx client with a per-host lock and a minimum gap between two requests to one host.
    Every request is checked against the forbidden list, and so is every redirect hop."""

    def __init__(self):
        async def refuse_hop(request):
            refuse_forbidden(str(request.url))

        opts = dict(headers=HEADERS, follow_redirects=True, max_redirects=8,
                    timeout=httpx.Timeout(20, connect=10), event_hooks={"request": [refuse_hop]})
        self.client = httpx.AsyncClient(**opts)
        self.insecure = httpx.AsyncClient(verify=False, **opts)
        self.locks: dict[str, asyncio.Lock] = {}
        self.last: dict[str, float] = {}
        self.count = 0
        self.by_host: dict[str, int] = {}

    async def close(self):
        await self.client.aclose()
        await self.insecure.aclose()

    async def get(self, url: str, limit: int = MAX_HTML, params: dict | None = None, timeout: float | None = None,
                  insecure: bool = False):
        """(response, body). Raises ForbiddenHost for a listed host, httpx errors otherwise."""
        refuse_forbidden(url)
        host = host_of(url)
        lock = self.locks.setdefault(host, asyncio.Lock())
        async with lock:
            wait = SLOW_GAP.get(host, GAP) - (time.monotonic() - self.last.get(host, 0))
            if wait > 0:
                await asyncio.sleep(wait)
            self.count += 1
            self.by_host[host] = self.by_host.get(host, 0) + 1
            try:
                client = self.insecure if insecure else self.client
                kw = {"params": params} if params else {}
                if timeout:
                    kw["timeout"] = timeout
                async with client.stream("GET", url, **kw) as r:
                    body = bytearray()
                    async for chunk in r.aiter_bytes():
                        body += chunk
                        if len(body) > limit:
                            break
                    return r, bytes(body)
            finally:
                self.last[host] = time.monotonic()


def save_webp(data: bytes, dest: Path, max_w: int) -> int | None:
    """Decode, shrink to `max_w`, store as WebP. Returns the original width, or None when the data is not an image."""
    try:
        im = Image.open(io.BytesIO(data))
        im.load()
    except Exception:
        return None
    im = ImageOps.exif_transpose(im)
    if im.mode not in ("RGB", "RGBA"):
        im = im.convert("RGBA")
    w, h = im.size
    if w > max_w:
        im = im.resize((max_w, round(h * max_w / w)), Image.LANCZOS)
    dest.parent.mkdir(parents=True, exist_ok=True)
    im.save(dest, "WEBP", quality=82, method=5)
    return w


async def fetch_og(f: Fetcher, slug: str, cands: list[str], insecure: bool) -> str:
    for u in cands:
        try:
            r, body = await f.get(u, MAX_IMG, insecure=insecure)
        except Exception:
            continue
        if r.status_code >= 400 or not body:
            continue
        w = save_webp(body, OG_DIR / f"{slug}.webp", OG_WIDTH) if _width(body) >= MIN_OG_WIDTH else None
        if w:
            return f"img/og/{slug}.webp"
    return ""


def _width(body: bytes) -> int:
    try:
        with Image.open(io.BytesIO(body)) as im:
            return im.size[0]
    except Exception:
        return 0


async def fetch_icon(f: Fetcher, slug: str, cands: list[str], insecure: bool) -> str:
    """The first square-ish candidate of at least 64 px, else the largest one found, stored as a 64 px PNG."""
    best, best_rank = None, 0
    for u in cands:
        try:
            r, body = await f.get(u, 2_000_000, insecure=insecure)
        except Exception:
            continue
        if r.status_code >= 400 or not body:
            continue
        try:
            im = Image.open(io.BytesIO(body))
            im.load()
        except Exception:
            continue
        if min(im.size) < 16:
            continue
        rank = min(im.size) if max(im.size) <= 2 * min(im.size) else 1  # a wide wordmark ranks below any square icon
        if rank > best_rank:
            best, best_rank = im, rank
        if best_rank >= ICON_SIZE:
            break
    if best is None:
        return ""
    im = best.convert("RGBA")
    im.thumbnail((ICON_SIZE, ICON_SIZE), Image.LANCZOS)
    ICON_DIR.mkdir(parents=True, exist_ok=True)
    im.save(ICON_DIR / f"{slug}.png", "PNG")
    return f"img/icon/{slug}.png"


async def feed_latest(f: Fetcher, base: str, linked: str, rooted: bool, insecure: bool) -> tuple[str, str]:
    """(feed URL, newest item date) from the linked feed, then (for a site root) the usual paths."""
    cands = ([linked] if linked else []) + ([urljoin(base, p) for p in FEED_PATHS] if rooted else [])
    for u in cands[:7]:
        try:
            r, body = await f.get(u, 3_000_000, insecure=insecure)
            text = body.decode("utf-8", "replace")
            if r.status_code != 200 or not re.search(r"<(rss|feed|rdf:RDF)\b", text[:3000]):
                continue
            return str(r.url), max(feed_dates(text), default="")
        except ForbiddenHost:
            raise
        except Exception:
            continue
    return "", ""


async def wp_latest(f: Fetcher, base: str, insecure: bool) -> str:
    out = ""
    for kind in ("posts",):
        try:
            r, body = await f.get(urljoin(base, f"/wp-json/wp/v2/{kind}"), 200_000, insecure=insecure,
                                  params={"per_page": 1, "orderby": "date", "_fields": "date"})
            js = json.loads(body) if r.status_code == 200 else None
            if isinstance(js, list) and js:
                out = max(out, str(js[0].get("date", ""))[:10])
        except ForbiddenHost:
            raise
        except Exception:
            pass
    return out


async def sitemap_latest(f: Fetcher, base: str, insecure: bool) -> str:
    """Newest `lastmod`, from robots.txt or /sitemap.xml and one level of sitemap index (at most 6 files)."""
    roots = []
    try:
        r, body = await f.get(urljoin(base, "/robots.txt"), 200_000, insecure=insecure)
        if r.status_code == 200:
            roots = re.findall(r"(?im)^\s*sitemap:\s*(\S+)", body.decode("utf-8", "replace"))
    except ForbiddenHost:
        raise
    except Exception:
        pass
    todo = list(dict.fromkeys(roots or [urljoin(base, "/sitemap.xml")]))[:3]
    mods, seen = [], 0
    while todo and seen < 6:
        u = todo.pop(0)
        seen += 1
        try:
            r, body = await f.get(u, 10_000_000, insecure=insecure)
            if r.status_code != 200:
                continue
            root = ET.fromstring(body)
        except ForbiddenHost:
            raise
        except Exception:
            continue
        index = root.tag.endswith("sitemapindex")
        children = []
        for el in root.iter():
            tag = el.tag.rsplit("}", 1)[-1]
            if tag == "lastmod" and el.text and re.match(r"\d{4}-\d\d-\d\d", el.text.strip()):
                mods.append(el.text.strip()[:10])
            elif tag == "loc" and index and el.text:
                children.append(el.text.strip())
        # Sitemap indexes list the newest file last or first; read the last one only (one extra request).
        if index and children and seen < 6:
            todo.append(children[-1])
    return max(mods, default="")


async def first_capture(f: Fetcher, url: str) -> str:
    """`YYYY-MM-DD` of the first Wayback Machine capture (CDX API, status 200), or an empty string."""
    target = re.sub(r"^https?://(www\.)?", "", url).split("?")[0].rstrip("/")
    for attempt in range(2):
        try:
            r, body = await f.get("https://web.archive.org/cdx/search/cdx", 100_000, timeout=40, params={
                "url": target, "output": "json", "fl": "timestamp", "filter": "statuscode:200", "limit": 1})
            if r.status_code == 200:
                rows = json.loads(body)
                return f"{rows[1][0][:4]}-{rows[1][0][4:6]}-{rows[1][0][6:8]}" if len(rows) > 1 else ""
        except Exception:
            pass
    return ""


async def cert_first(f: Fetcher, host: str) -> str:
    """Earliest TLS certificate for the host (crt.sh). One retry; empty when it fails."""
    for attempt in range(2):
        try:
            r, body = await f.get("https://crt.sh/", 30_000_000, timeout=90, params={"q": host, "output": "json"})
            if r.status_code == 200:
                names = lambda x: {n.strip().lower() for n in (x.get("name_value") or "").split("\n")}
                return min((x["not_before"][:10] for x in json.loads(body) if {host, "www." + host} & names(x)), default="")
        except Exception:
            pass
    return ""


def classify(code: int, url: str, final: str) -> str:
    if code in (401, 403, 429) or code >= 500:
        return "eroare"
    if code >= 400:
        return "offline"
    if reg_domain(host_of(final)) != reg_domain(host_of(url)):
        return "redirect"
    return "online"


async def profile_one(f: Fetcher, e: dict, today: str) -> dict:
    slug, url = e["slug"], e["url"]
    p = {c: "" for c in PROFIL_COLS}
    p.update(slug=slug, profiled_at=today)
    if forbidden(url):
        p["status"] = FORBIDDEN_STATE
        log(f"  {FORBIDDEN_STATE:20} {slug}")
        return p
    insecure = False
    r = body = None
    err = ""
    for attempt in range(2):  # the one retry
        try:
            try:
                r, body = await f.get(url)
            except httpx.ConnectError as ex:
                if "CERTIFICATE" not in str(ex).upper() and "SSL" not in str(ex).upper():
                    raise
                insecure = True
                r, body = await f.get(url, insecure=True)
            break
        except ForbiddenHost:
            p["status"] = FORBIDDEN_STATE
            log(f"  {FORBIDDEN_STATE:20} {slug} (redirect)")
            return p
        except Exception as ex:
            err = f"{type(ex).__name__}: {str(ex)[:100]}"
            if not isinstance(ex, (httpx.TimeoutException, httpx.ReadError)):
                break
    if r is None:
        # A timeout may be a slow host or a block: `eroare`, the browser pass decides. No answer at all: `offline`.
        p["status"] = "eroare" if "Timeout" in err else "offline"
        p["first_capture"] = await first_capture(f, url)
        log(f"  {p['status']:20} {slug}  {err}")
        return p
    final = str(r.url)
    p["http_code"] = str(r.status_code)
    p["final_url"] = final
    p["status"] = classify(r.status_code, url, final)
    tree = None
    if p["status"] in ("online", "redirect") and "html" in r.headers.get("content-type", "html"):
        html = body.decode(r.encoding or "utf-8", errors="replace")
        tree = HTMLParser(html)
        t = tree.css_first("title")
        p["title"] = clean(t.text()) if t else ""
        p["meta_desc"] = clean(meta(tree, "description", "twitter:description"))
        p["og_title"] = clean(meta(tree, "og:title", "twitter:title"))
        p["og_desc"] = clean(meta(tree, "og:description"))
        h = tree.css_first("html")
        p["lang"] = ((h.attributes.get("lang") or "") if h else "").strip()
        p["social"] = json.dumps(extract_social(tree, final), ensure_ascii=False, sort_keys=True)
        p.update(find_pages(tree, final))
        trees = [(tree, final)]
        donate = p["donate_url"]
        if donate and reg_domain(host_of(donate)) == reg_domain(host_of(final)) and donate.rstrip("/") != final.rstrip("/"):
            try:
                dr, dbody = await f.get(donate, insecure=insecure)
                if dr.status_code < 400:
                    trees.append((HTMLParser(dbody.decode(dr.encoding or "utf-8", errors="replace")), str(dr.url)))
            except ForbiddenHost:
                pass
            except Exception:
                pass
        p["donation_methods"] = ",".join(donation_methods(trees))
        p["og_image"] = await fetch_og(f, slug, image_candidates(tree, final), insecure)
        p["icon"] = await fetch_icon(f, slug, icon_candidates(tree, final), insecure)
    if p["status"] in ("online", "redirect"):
        rooted = urlparse(url).path.strip("/") == "" and identity(url) == host_of(url)
        feed, latest = await feed_latest(f, final, p["rss_url"], rooted, insecure)
        if feed and not p["rss_url"]:
            p["rss_url"] = feed
        if not latest and rooted:
            latest = await wp_latest(f, final, insecure)
        if not latest and rooted:
            latest = await sitemap_latest(f, final, insecure)
        if latest and latest <= today:  # a future date is what a dynamic page says about itself
            p["latest_post"] = latest
    p["first_capture"] = await first_capture(f, url)
    if identity(url) == host_of(url) and p["status"] != "offline":
        p["cert_first"] = await cert_first(f, host_of(url))
    log(f"  {p['status']:20} {p['http_code'] or '---':4} img:{'y' if p['og_image'] else '-'} icon:{'y' if p['icon'] else '-'} "
        f"post:{p['latest_post'] or '-':10} {slug}")
    return p


async def browser_pass(profile: dict, slugs: list[str], counter: list):
    """Recheck `eroare` rows in a real browser, and take a screenshot of the online rows that have no image."""
    from playwright.async_api import async_playwright

    async with async_playwright() as pw:
        args = browser_args()
        try:
            browser = await pw.chromium.launch(args=args)
        except Exception as ex:
            log(f"browser pass: cannot start Chromium ({str(ex)[:80]}); run with --no-shots or install it")
            return
        ctx = await browser.new_context(viewport={"width": 1200, "height": 630}, locale="ro-RO", ignore_https_errors=True)

        async def guard(route):
            if forbidden(route.request.url):
                await route.abort()
            else:
                await route.continue_()

        await ctx.route("**/*", guard)
        for slug in slugs:
            p = profile[slug]
            url = p.get("_url", "")
            if not url or forbidden(url):
                continue
            page = await ctx.new_page()
            try:
                counter[0] += 1
                # `load` never fires on some sites (de-braila): wait for the DOM, then give `load` a short time.
                resp = await page.goto(url, wait_until="domcontentloaded", timeout=30_000)
                try:
                    await page.wait_for_load_state("load", timeout=8_000)
                except Exception:
                    pass
                code = resp.status if resp else 0
                await page.add_style_tag(content=COOKIE_CSS)
                await page.wait_for_timeout(2000)
                if p["status"] == "eroare":
                    p["http_code"] = str(code)
                    if 0 < code < 400:
                        p["status"] = classify(code, url, page.url)
                        p["final_url"] = page.url
                        p["title"] = p["title"] or clean(await page.title())
                title = await page.title()
                if p["status"] in ("online", "redirect") and not p["og_image"] and not (0 < code < 400):
                    log(f"  no screenshot for {slug}: the browser got HTTP {code} (the site may refuse headless browsers)")
                elif p["status"] in ("online", "redirect") and not p["og_image"] and is_default_page(title):
                    log(f"  no screenshot for {slug}: default or parked page ({title[:50]!r})")
                elif p["status"] in ("online", "redirect") and not p["og_image"]:
                    png = await page.screenshot(type="png")
                    if save_webp(png, OG_DIR / f"{slug}.webp", OG_WIDTH):
                        p["og_image"], p["screenshot"] = f"img/og/{slug}.webp", "1"
                log(f"  browser {code} {p['status']:10} {slug}")
            except Exception as ex:
                log(f"  browser ERR {slug}: {str(ex)[:90]}")
            finally:
                await page.close()
        await browser.close()


async def run(entries: list[dict], profile: dict, no_shots: bool):
    f = Fetcher()
    today = date.today().isoformat()
    sem = asyncio.Semaphore(6)  # sites in parallel; the per-host lock keeps each host sequential

    async def one(e):
        async with sem:
            try:
                return e["slug"], await profile_one(f, e, today)
            except Exception as ex:  # one bad site must not stop the run
                log(f"  ERR {e['slug']}: {type(ex).__name__}: {str(ex)[:100]}")
                p = {c: "" for c in PROFIL_COLS}
                p.update(slug=e["slug"], status="eroare", profiled_at=today)
                return e["slug"], p

    try:
        results = await asyncio.gather(*(one(e) for e in entries))
    finally:
        await f.close()
    urls = {e["slug"]: e["url"] for e in entries}
    for slug, p in results:
        p["_url"] = urls[slug]
        profile[slug] = p
    browser_requests = [0]
    if not no_shots:
        need = [s for s, p in results if p["status"] == "eroare" or (p["status"] in ("online", "redirect") and not p["og_image"])]
        log(f"browser pass for {len(need)} rows")
        if need:
            await browser_pass(profile, need, browser_requests)
    for _, p in results:
        p.pop("_url", None)
    return f, browser_requests[0]


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--only", default="", help="comma-separated slugs")
    ap.add_argument("--force", action="store_true", help="profile every row again")
    ap.add_argument("--no-shots", action="store_true", help="no browser pass")
    args = ap.parse_args()
    if httpx is None or Image is None or HTMLParser is None:
        sys.exit("httpx, pillow and selectolax are missing: run this script with `uv run scripts/profile.py`")
    path = DATA / "profil.csv"
    rows = read_csv(DATA / "publicatii.csv")
    old = {r["slug"]: r for r in read_csv(path)} if path.exists() else {}
    only = {s for s in args.only.split(",") if s}
    if only:
        unknown = only - {r["slug"] for r in rows}
        if unknown:
            sys.exit(f"unknown slug: {', '.join(sorted(unknown))}")
        todo = [r for r in rows if r["slug"] in only]
    else:
        todo = [r for r in rows if args.force or r["slug"] not in old]
    log(f"profiling {len(todo)} of {len(rows)} rows")
    t0 = time.monotonic()
    new: dict[str, dict] = {}
    fetcher, browser_requests = asyncio.run(run(todo, new, args.no_shots)) if todo else (None, 0)
    merged = {**{s: r for s, r in old.items() if s in {x["slug"] for x in rows}}, **new}
    write_csv(path, [merged[s] for s in sorted(merged)], PROFIL_COLS)
    counts: dict[str, int] = {}
    for p in new.values():
        counts[p["status"]] = counts.get(p["status"], 0) + 1
    log("status:", counts)
    log("without image:", ", ".join(sorted(s for s, p in new.items() if not p["og_image"])) or "none")
    if fetcher:
        log(f"requests: {fetcher.count} (httpx) + {browser_requests} (browser navigations); "
            f"run time {time.monotonic() - t0:.0f} s")


if __name__ == "__main__":
    main()
