# /// script
# requires-python = ">=3.10"
# dependencies = ["playwright"]
# ///
"""Render the social share image site/img/share.png (1200x630) from site/data.json.

Run after build.py when the list changes much: uv run scripts/share_image.py
The image shows the title, the number of outlets and a strip of outlet icons.
"""
import asyncio
import html
import json
from pathlib import Path

from playwright.async_api import async_playwright

ROOT = Path(__file__).resolve().parent.parent
SITE = ROOT / "site"
ICONS_SHOWN = 24


def page(items: list[dict]) -> str:
    icons = [i for i in items if i.get("icon")][:ICONS_SHOWN]
    imgs = "".join(f'<img src="{html.escape(i["icon"])}" alt="">' for i in icons)
    n = len(items)
    return f"""<!doctype html><html lang="ro"><head><meta charset="utf-8">
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;700&display=swap');
* {{ margin: 0; box-sizing: border-box; }}
body {{ width: 1200px; height: 630px; font-family: Inter, Arial, sans-serif; background: #fff; color: #0b0c0c;
  display: flex; flex-direction: column; }}
.bar {{ background: #0b0c0c; color: #fff; height: 96px; display: flex; align-items: center; padding: 0 64px;
  font-size: 34px; font-weight: 700; border-bottom: 10px solid #1d4ed8; position: relative; }}
.bar em {{ font-style: normal; font-weight: 400; opacity: .75; margin-left: 10px; }}
.ro {{ position: absolute; top: 0; right: 64px; display: flex; }}
.ro i {{ width: 28px; height: 14px; }}
main {{ flex: 1; padding: 56px 64px 0; }}
h1 {{ font-size: 72px; line-height: 1.05; letter-spacing: -1.5px; }}
p {{ font-size: 32px; margin-top: 22px; color: #3a3a3a; }}
.icons {{ display: grid; grid-template-columns: repeat(12, 64px); gap: 20px 26px; padding: 0 64px 52px; }}
.icons img {{ width: 64px; height: 64px; object-fit: contain; }}
</style></head><body>
<div class="bar">gov2.ro<em>/liste/jurnalism</em>
  <span class="ro"><i style="background:#002b7f"></i><i style="background:#fcd116"></i><i style="background:#ce1126"></i></span></div>
<main><h1>Jurnalism independent<br>din România</h1>
<p>{n} publicații independente, cu accent pe investigație</p></main>
<div class="icons">{imgs}</div>
</body></html>"""


async def main():
    items = json.loads((SITE / "data.json").read_text(encoding="utf-8"))["items"]
    src = SITE / "_share.html"
    src.write_text(page(items), encoding="utf-8")
    try:
        async with async_playwright() as p:
            b = await p.chromium.launch()
            pg = await b.new_page(viewport={"width": 1200, "height": 630})
            await pg.goto(src.as_uri(), wait_until="networkidle")
            await pg.screenshot(path=str(SITE / "img" / "share.png"))
            await b.close()
    finally:
        src.unlink(missing_ok=True)
    print("site/img/share.png")


if __name__ == "__main__":
    asyncio.run(main())
