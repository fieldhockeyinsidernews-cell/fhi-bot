"""Carousel slides (1080x1350) with a faint pitch-end outline.
JSON "theme": "opinion" = lime background (default), "general" = white background.

Usage: python opinion_slides.py opinion.json out_dir
JSON: {"slug": "...", "slides": [
  {"type": "cover", "headline": "...", "sub": "..."},
  {"type": "points", "label": "THE CASE", "headline": "...", "points": ["...", "..."]},
  {"type": "vote", "label": "YOUR CALL", "headline": "...", "options": [["emoji", "TEXT"], ["emoji", "TEXT"]],
   "sub": "...", "follow": "..."}]}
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
from render import BALL, INK, TURF

W, H = 1080, 1350
THEMES = {
    "opinion": {"bg": BALL, "fg": INK, "pill_bg": INK, "pill_fg": BALL, "line_op": ".14", "num": TURF, "opt_bg": INK, "bar": "none"},
    "general": {"bg": "#FFFFFF", "fg": INK, "pill_bg": TURF, "pill_fg": "#FFFFFF", "line_op": ".07", "num": TURF, "opt_bg": INK, "bar": BALL},
}
T = THEMES["opinion"]
e = html.escape


def pitch():
    m = 1000 / 55
    left, right, bl, cx = 40, 1040, 1310, 540
    gp, r, r5 = 3.66 * m / 2, 14.63 * m, 19.63 * m
    y23 = bl - 22.9 * m
    d = lambda rad: (f"M {cx - gp - rad:.1f} {bl} A {rad:.1f} {rad:.1f} 0 0 1 {cx - gp:.1f} {bl - rad:.1f} "
                     f"L {cx + gp:.1f} {bl - rad:.1f} A {rad:.1f} {rad:.1f} 0 0 1 {cx + gp + rad:.1f} {bl}")
    return (f'<svg style="position:absolute;inset:0" viewBox="0 0 {W} {H}">'
            f'<g fill="none" stroke="{INK}" stroke-opacity="{T["line_op"]}" stroke-width="5">'
            f'<rect x="{left}" y="-20" width="{right - left}" height="{bl + 20}"/>'
            f'<line x1="{left}" y1="480" x2="{right}" y2="480"/>'
            f'<line x1="{left}" y1="{y23:.0f}" x2="{right}" y2="{y23:.0f}"/>'
            f'<path d="{d(r)}"/><path d="{d(r5)}" stroke-dasharray="24 20"/>'
            f'<rect x="{cx - gp:.1f}" y="{bl}" width="{2 * gp:.1f}" height="26"/></g>'
            f'<circle cx="{cx}" cy="{bl - 6.475 * m:.0f}" r="8" fill="{INK}" fill-opacity="{T["line_op"]}"/></svg>')


def frame(inner, n, total):
    fonts = render.CSS.split("</style>")[0] if "</style>" in render.CSS else render.CSS
    return f"""<!doctype html><html><head><meta charset="utf-8"><style>{fonts}
body{{margin:0;width:{W}px;height:{H}px}}
.f{{position:relative;width:{W}px;height:{H}px;background:{T['bg']};color:{T['fg']};overflow:hidden;font-family:InterL,Inter,sans-serif}}
.top{{position:absolute;left:80px;right:84px;top:72px;display:flex;align-items:center;justify-content:space-between}}
.brand{{display:flex;align-items:center;gap:16px;line-height:1}} .brand .a{{font-weight:800;font-size:15px;letter-spacing:5px}}
.brand .b{{font-family:Anton;font-size:34px;letter-spacing:1px}} .pgn{{font-weight:800;font-size:20px;letter-spacing:2px}}
.in{{position:absolute;left:80px;right:80px;top:200px;bottom:330px;display:flex;flex-direction:column;justify-content:center;gap:34px}}
.pill{{align-self:flex-start;background:{T['pill_bg']};color:{T['pill_fg']};font-weight:900;font-size:32px;letter-spacing:8px;padding:12px 28px;border-radius:999px}}
.hl{{font-family:Anton;text-transform:uppercase;line-height:.98;margin:0;font-size:var(--fs)}}
.sub{{font-weight:800;font-size:38px;line-height:1.25;margin:0}}
ol{{list-style:none;margin:0;padding:0;display:flex;flex-direction:column;gap:30px}}
li{{display:flex;gap:34px;font-weight:600;font-size:35px;line-height:1.4}} li b{{font-family:Anton;color:{TURF};font-size:44px;min-width:36px;line-height:1.1}}
.opts{{display:flex;gap:24px}} .opt{{flex:1;background:{INK};color:#fff;border-radius:30px;padding:46px 20px;text-align:center;font-weight:800;font-size:28px}}
.opt .em{{display:block;font-size:72px;margin-bottom:18px}} .fol{{font-weight:800;font-size:28px;margin:0}}
.bar{{position:absolute;left:0;right:0;bottom:0;height:18px;background:{T['bar']}}}
</style></head><body><div class="f">{pitch()}<div class="bar"></div>
<div class="top"><div class="brand">{render.icon_svg(64)}<div><div class="a">FIELD HOCKEY</div><div class="b">INSIDER</div></div></div>
<div class="pgn">{n} / {total}</div></div>
<div class="in">{inner}</div></div>
<script>document.fonts.ready.then(()=>{{for(const h of document.querySelectorAll('.hl')){{let s=parseFloat(getComputedStyle(h).fontSize);
const box=document.querySelector('.in');while(s>40&&(h.scrollWidth>h.clientWidth+2||box.scrollHeight>box.clientHeight+2)){{s-=4;h.style.setProperty('--fs',s+'px')}}}}document.body.dataset.ready=1}});</script>
</body></html>"""


def slide_html(s, n, total):
    fs = {"cover": 150, "points": 96, "vote": 104}.get(s["type"], 100)
    hl = f'<h1 class="hl" style="--fs:{fs}px">{e(s["headline"])}</h1>'
    pill = f'<div class="pill">{e(s.get("label", "OPINION" if T is THEMES["opinion"] else "NEWS"))}</div>'
    if s["type"] == "cover":
        inner = pill + hl + (f'<p class="sub">{e(s["sub"])}</p>' if s.get("sub") else "")
    elif s["type"] == "points":
        items = "".join(f"<li><b>{i}</b><span>{e(p)}</span></li>" for i, p in enumerate(s["points"], 1))
        inner = pill + hl + f"<ol>{items}</ol>"
    else:
        opts = "".join(f'<div class="opt"><span class="em">{e(a)}</span>{e(b)}</div>' for a, b in s["options"])
        inner = (pill + hl + f'<div class="opts">{opts}</div>'
                 + (f'<p class="sub">{e(s["sub"])}</p>' if s.get("sub") else "")
                 + (f'<p class="fol">{e(s["follow"])}</p>' if s.get("follow") else ""))
    return frame(inner, n, total)


def main(path, out):
    global T
    d = json.loads(pathlib.Path(path).read_text())
    T = THEMES.get(d.get('theme', 'opinion'), THEMES['opinion'])
    prefix = 'Opinion' if T is THEMES['opinion'] else 'News'
    out = pathlib.Path(out)
    out.mkdir(parents=True, exist_ok=True)
    tmp = pathlib.Path(tempfile.mkdtemp())
    files = []
    with sync_playwright() as p:
        kw = {"executable_path": os.environ["CHROME_PATH"]} if os.environ.get("CHROME_PATH") else {}
        b = p.chromium.launch(args=["--allow-file-access-from-files"], **kw)
        pg = b.new_page(viewport={"width": W, "height": H})
        total = len(d["slides"])
        for n, s in enumerate(d["slides"], 1):
            f = tmp / f"{n}.html"
            f.write_text(slide_html(s, n, total), encoding="utf-8")
            pg.goto(f"file://{f}")
            pg.wait_for_selector("body[data-ready]", timeout=15000)
            pg.screenshot(path=str(tmp / f"{n}.png"))
            dst = out / f"FHI_{prefix}_{d['slug']}_{n:02d}.jpg"
            Image.open(tmp / f"{n}.png").convert("RGB").save(dst, quality=92)
            files.append(dst)
        b.close()
    return files


if __name__ == "__main__":
    for f in main(sys.argv[1], sys.argv[2]):
        print(f)
