"""Landscape 1920x1080 featured image for the website article (and link previews on Facebook/X/WhatsApp).

Usage: python feature.py post.json out.jpg
Text is kept inside a central safe area so themes that crop the edges (or to 16:9 / 3:2 / 2:1) don't cut it.
"""
import html
import json
import os
import pathlib
import sys
import tempfile

from PIL import Image
from playwright.sync_api import sync_playwright

import render
from render import BALL, INK, MUTED, TURF

W, H = 1920, 1080

CSS = render.CSS + f"""
body {{ width:{W}px; height:{H}px; }}
.f {{ position:relative; width:{W}px; height:{H}px; background:{INK}; overflow:hidden; }}
.f .bg {{ position:absolute; inset:0; }}
.f .in {{ position:absolute; left:230px; right:230px; top:110px; bottom:110px; display:flex; flex-direction:column; }}
.f .top {{ display:flex; justify-content:space-between; align-items:center; }}
.f .date {{ font-size:30px; }}
.f .zone {{ flex:1; display:flex; flex-direction:column; justify-content:center; }}
.f .kicker {{ font-size:34px; letter-spacing:6px; }}
.f .cover-hl {{ font-size:150px; line-height:.95; margin-top:18px; max-width:1300px; }}
.f .cover-sub {{ font-size:38px; margin-top:30px; }}
.f .big5 {{ position:absolute; right:150px; bottom:-60px; font-family:Anton; font-size:640px; line-height:1;
           color:transparent; -webkit-text-stroke:4px {TURF}; opacity:.35; }}
"""

FIT = render.FIT_JS.replace("document.querySelector('.main')", "document.querySelector('.zone')") \
                   .replace("'.hl,.cover-hl,.body,.cover-sub,.cta-q'", "'.cover-hl,.cover-sub'")


def page(d):
    e = html.escape
    bg = f"""<svg class="bg" viewBox="0 0 {W} {H}"><defs><radialGradient id="g" cx="85%" cy="0%" r="75%">
<stop offset="0" stop-color="{TURF}" stop-opacity=".38"/><stop offset="1" stop-color="{TURF}" stop-opacity="0"/></radialGradient></defs>
<rect width="{W}" height="{H}" fill="url(#g)"/><g fill="none" stroke="#fff" stroke-opacity=".05" stroke-width="5">
<path d="M560 {H} A400 400 0 0 1 1360 {H}"/><path d="M460 {H} A500 500 0 0 1 1460 {H}" stroke-dasharray="24 24"/>
<line x1="0" y1="{H // 2}" x2="{W}" y2="{H // 2}"/></g></svg>"""
    return (f"<!doctype html><html><head><meta charset='utf-8'><style>{CSS}</style></head><body>"
            f"<div class='f'>{bg}<div class='big5'>5</div><div class='in'>{render.header(d['date_label'])}<div class='zone'>"
            f"<div class='kicker'>{e(d['cover'].get('kicker', 'THE DAILY FIVE'))}</div>"
            f"<div class='cover-hl'>{e(d['cover']['headline'])}</div>"
            f"<div class='cover-sub'>{e(d['cover'].get('sub', ''))}</div></div></div></div>{FIT}</body></html>")


def main(data_path, out_path):
    d = json.loads(pathlib.Path(data_path).read_text())
    tmp = pathlib.Path(tempfile.mkdtemp())
    f = tmp / "feature.html"
    f.write_text(page(d), encoding="utf-8")
    with sync_playwright() as p:
        kw = {"executable_path": os.environ["CHROME_PATH"]} if os.environ.get("CHROME_PATH") else {}
        b = p.chromium.launch(args=["--allow-file-access-from-files"], **kw)
        pg = b.new_page(viewport={"width": W, "height": H})
        pg.goto(f"file://{f}")
        pg.wait_for_function("document.body.dataset.fitted==='1'", timeout=10000)
        pg.wait_for_timeout(150)
        pg.screenshot(path=str(tmp / "f.png"))
        b.close()
    Image.open(tmp / "f.png").convert("RGB").save(out_path, quality=90)
    return out_path


if __name__ == "__main__":
    print(main(sys.argv[1], sys.argv[2]))
