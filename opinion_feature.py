"""Landscape 1920x1080 featured image for articles, with hockey pitch lines.
Themes (article JSON "feature_theme"): "opinion" = lime background (default), "general" = white background.
A ready-made picture can be used instead: article JSON "feature_image": "articles/name.jpg".
Daily Five images are made by feature.py (dark blue).

Usage: python opinion_feature.py article.json out.jpg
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

W, H = 1920, 1080
THEMES = {
    "opinion": {"bg": BALL, "fg": INK, "pill_bg": INK, "pill_fg": BALL, "line": INK, "line_op": ".16", "bar": "none"},
    "general": {"bg": "#FFFFFF", "fg": INK, "pill_bg": TURF, "pill_fg": "#FFFFFF", "line": INK, "line_op": ".07", "bar": BALL},
}


def pitch_svg(t=THEMES['opinion']):
    # 55 m wide pitch end, to scale, centred: shooting circle, dashed 5-yard line, penalty spot, goal, 23 m line.
    m = 1200 / 55
    left, right, bl, cx = (W - 1200) / 2, (W + 1200) / 2, H - 24, W / 2
    gp, r, r5 = 3.66 * m / 2, 14.63 * m, 19.63 * m
    y23 = bl - 22.9 * m
    d = lambda rad: (f"M {cx - gp - rad:.1f} {bl} A {rad:.1f} {rad:.1f} 0 0 1 {cx - gp:.1f} {bl - rad:.1f} "
                     f"L {cx + gp:.1f} {bl - rad:.1f} A {rad:.1f} {rad:.1f} 0 0 1 {cx + gp + rad:.1f} {bl}")
    return (f'<svg style="position:absolute;inset:0" viewBox="0 0 {W} {H}" aria-hidden="true">'
            f'<g fill="none" stroke="{t["line"]}" stroke-opacity="{t["line_op"]}" stroke-width="6">'
            f'<rect x="{left:.0f}" y="-20" width="{right - left:.0f}" height="{bl + 20}"/>'
            f'<line x1="{left:.0f}" y1="{y23:.0f}" x2="{right:.0f}" y2="{y23:.0f}"/>'
            f'<path d="{d(r)}"/><path d="{d(r5)}" stroke-dasharray="26 22"/>'
            f'<rect x="{cx - gp:.1f}" y="{bl}" width="{2 * gp:.1f}" height="26"/></g>'
            f'<circle cx="{cx}" cy="{bl - 6.475 * m:.0f}" r="8" fill="{t["line"]}" fill-opacity="{t["line_op"]}"/></svg>')


def page(a):
    e = html.escape
    theme = a.get('feature_theme') or ('opinion' if a.get('category', 'Opinion').lower() == 'opinion' else 'general')
    t = THEMES.get(theme, THEMES['opinion'])
    fonts = render.CSS.split("</style>")[0] if "</style>" in render.CSS else render.CSS
    return f"""<!doctype html><html><head><meta charset="utf-8"><style>{fonts}
body{{margin:0;width:{W}px;height:{H}px}}
.f{{position:relative;width:{W}px;height:{H}px;background:{t['bg']};color:{t['fg']};overflow:hidden;font-family:InterL,Inter,sans-serif}}
.in{{position:absolute;left:230px;right:230px;top:100px;bottom:200px;display:flex;flex-direction:column;justify-content:center;gap:34px}}
.pill{{align-self:flex-start;background:{t['pill_bg']};color:{t['pill_fg']};font-weight:900;font-size:34px;letter-spacing:9px;padding:14px 30px;border-radius:999px}}
.hl{{font-family:Anton;font-size:120px;line-height:.98;text-transform:uppercase;margin:0;max-width:1460px}}
.brand{{position:absolute;left:230px;top:70px;display:flex;align-items:center;gap:18px;line-height:1}}
.brand .a{{font-weight:800;font-size:18px;letter-spacing:6px}} .brand .b{{font-family:Anton;font-size:40px;letter-spacing:2px}}
.bar{{position:absolute;left:0;right:0;bottom:0;height:22px;background:{t['bar']}}}
</style></head><body><div class="f">{pitch_svg(t)}<div class="bar"></div>
<div class="brand">{render.icon_svg(72)}<div><div class="a">FIELD HOCKEY</div><div class="b">INSIDER</div></div></div>
<div class="in"><div class="pill">{e(a.get('feature_kicker', 'OPINION' if t is THEMES['opinion'] else 'NEWS'))}</div><h1 class="hl">{e(a['feature_headline'])}</h1></div>
</div></body></html>"""


def _data_uri(src):
    """Photo as a data URI (file:// images don't load reliably). src is a URL or a local path."""
    import base64
    if src.startswith("http"):
        import time
        import requests
        for attempt in range(6):  # the web host sometimes drops a connection (TLS alert), so retry
            try:
                r = requests.get(src, timeout=60)
                r.raise_for_status()
                break
            except requests.RequestException:
                if attempt == 5:
                    raise
                time.sleep(5 * (attempt + 1))
        raw = r.content
    else:
        raw = pathlib.Path(src).read_bytes()
    return "data:image/jpeg;base64," + base64.b64encode(raw).decode()


def photo_page(a):
    """Photo features (e.g. 5 Frames): the photos side by side as vertical strips, title across the bottom.
    JSON: "feature_photos": [url or path, ...], optional "feature_focus": ["50% 40%", ...] (CSS object-position)."""
    e = html.escape
    photos = a["feature_photos"]
    focus = a.get("feature_focus") or []
    strips = "".join(f'<img src="{_data_uri(src)}" style="object-position:{focus[i] if i < len(focus) else "50% 40%"}" alt="">'
                     for i, src in enumerate(photos))
    fonts = render.CSS.split("</style>")[0] if "</style>" in render.CSS else render.CSS
    return f"""<!doctype html><html><head><meta charset="utf-8"><style>{fonts}
body{{margin:0;width:{W}px;height:{H}px}}
.f{{position:relative;width:{W}px;height:{H}px;background:{INK};overflow:hidden;font-family:InterL,Inter,sans-serif}}
.strips{{position:absolute;inset:0;display:flex;gap:8px}} .strips img{{flex:1;min-width:0;height:100%;object-fit:cover}}
.shade{{position:absolute;left:0;right:0;bottom:0;height:560px;background:linear-gradient(to bottom,rgba(10,15,28,0),rgba(10,15,28,.82) 55%,{INK})}}
.brand{{position:absolute;right:70px;bottom:96px;display:flex;align-items:center;gap:18px;line-height:1;color:#fff;background:{INK};padding:16px 26px 16px 18px;border-radius:20px}}
.brand .a{{font-weight:800;font-size:18px;letter-spacing:6px}} .brand .b{{font-family:Anton;font-size:40px;letter-spacing:2px}}
.in{{position:absolute;left:80px;right:80px;bottom:90px;display:flex;flex-direction:column;gap:26px}}
.pill{{align-self:flex-start;background:{BALL};color:{INK};font-weight:900;font-size:34px;letter-spacing:9px;padding:14px 30px;border-radius:999px}}
.hl{{font-family:Anton;font-size:124px;line-height:.98;text-transform:uppercase;margin:0;color:#fff}}
.bar{{position:absolute;left:0;right:0;bottom:0;height:22px;background:{BALL}}}
</style></head><body><div class="f"><div class="strips">{strips}</div><div class="shade"></div><div class="bar"></div>
<div class="brand">{render.icon_svg(72)}<div><div class="a">FIELD HOCKEY</div><div class="b">INSIDER</div></div></div>
<div class="in"><div class="pill">{e(a.get('feature_kicker', '5 FRAMES'))}</div><h1 class="hl">{e(a['feature_headline'])}</h1></div>
</div></body></html>"""


def main(article_path, out_path):
    a = json.loads(pathlib.Path(article_path).read_text())
    if a.get("feature_image"):  # a ready-made picture (path in this repo) instead of one built from the headline
        data = pathlib.Path(a["feature_image"]).read_bytes()
        pathlib.Path(out_path).write_bytes(data)
        return out_path
    tmp = pathlib.Path(tempfile.mkdtemp())
    f = tmp / "o.html"
    f.write_text(photo_page(a) if a.get("feature_photos") else page(a), encoding="utf-8")
    with sync_playwright() as p:
        kw = {"executable_path": os.environ["CHROME_PATH"]} if os.environ.get("CHROME_PATH") else {}
        b = p.chromium.launch(args=["--allow-file-access-from-files"], **kw)
        pg = b.new_page(viewport={"width": W, "height": H})
        pg.goto(f"file://{f}")
        pg.wait_for_timeout(1500)
        pg.screenshot(path=str(tmp / "o.png"))
        b.close()
    Image.open(tmp / "o.png").convert("RGB").save(out_path, quality=90)
    return out_path


if __name__ == "__main__":
    print(main(sys.argv[1], sys.argv[2]))
