"""Field Hockey Insider - carousel renderer.

Usage: python render.py stories.json out_dir
Renders cover + 5 story slides + CTA slide at 1080x1350 (Instagram 4:5) as PNG,
plus brand assets (logo icon, wordmark) into out_dir.
"""
import html
import json
import os
import pathlib
import sys

from PIL import Image

from playwright.sync_api import sync_playwright

ROOT = pathlib.Path(__file__).resolve().parent
FONTS = ROOT / "fonts"

# ---- Brand tokens -------------------------------------------------------
INK = "#0A0F1C"      # near-black navy (background)
NAVY = "#111A2E"     # card / panel
TURF = "#1F5BFF"     # hockey-turf blue (primary)
BALL = "#D4FF3F"     # ball lime (accent / highlights)
WHITE = "#FFFFFF"
MUTED = "#9AA3B8"

# Logo geometry: D radius, gap between letters and D, letter baseline
ARC_R, GAP, BASE = 32, 3, 72

CSS = f"""
@font-face {{ font-family: Anton; src: url('file://{FONTS}/anton-latin-400-normal.woff2'); }}
@font-face {{ font-family: InterL; src: url('file://{FONTS}/inter-latin-500-normal.woff2'); font-weight: 500; }}
@font-face {{ font-family: InterL; src: url('file://{FONTS}/inter-latin-600-normal.woff2'); font-weight: 600; }}
@font-face {{ font-family: InterL; src: url('file://{FONTS}/inter-latin-700-normal.woff2'); font-weight: 700; }}
@font-face {{ font-family: InterL; src: url('file://{FONTS}/inter-latin-800-normal.woff2'); font-weight: 800; }}
@font-face {{ font-family: InterL; src: url('file://{FONTS}/inter-latin-900-normal.woff2'); font-weight: 900; }}
* {{ margin:0; padding:0; box-sizing:border-box; }}
body {{ width:1080px; height:1350px; background:{INK}; color:{WHITE}; font-family:InterL; overflow:hidden; }}
.slide {{ position:relative; width:1080px; height:1350px; padding:72px 80px; display:flex; flex-direction:column; }}
.pitch {{ position:absolute; inset:0; z-index:0; }}
.top, .main, .foot {{ position:relative; z-index:1; }}
.top {{ display:flex; justify-content:space-between; align-items:center; }}
.brand {{ display:flex; align-items:center; gap:18px; }}
.brand .wm {{ line-height:1; }}
.brand .wm .a {{ font-weight:700; font-size:19px; letter-spacing:5px; color:{MUTED}; }}
.brand .wm .b {{ font-family:Anton; font-size:38px; letter-spacing:2px; color:{WHITE}; }}
.date {{ font-weight:700; font-size:22px; letter-spacing:3px; color:{MUTED}; }}
.main {{ flex:1; min-height:0; overflow:hidden; padding:24px 0; display:flex; flex-direction:column; justify-content:center; }}
.num {{ font-family:Anton; font-size:220px; line-height:.85; color:transparent; -webkit-text-stroke:3px {TURF}; }}
.tag {{ display:inline-block; align-self:flex-start; background:{TURF}; color:{WHITE}; font-weight:800; font-size:24px; letter-spacing:3px; padding:12px 22px; border-radius:6px; margin:34px 0 26px; }}
.hl {{ font-family:Anton; font-size:118px; line-height:1.0; text-transform:uppercase; letter-spacing:1px; }}
.hl .hi {{ color:{BALL}; }}
.body {{ font-weight:500; font-size:35px; line-height:1.42; color:#DCE1EC; margin-top:34px; max-width:900px; }}
.stat {{ display:flex; align-items:center; gap:28px; margin-top:44px; padding:26px 32px; background:{NAVY}; border-left:10px solid {BALL}; border-radius:8px; }}
.stat .v {{ font-family:Anton; font-size:96px; line-height:1; color:{BALL}; }}
.stat .l {{ font-weight:700; font-size:28px; color:{WHITE}; text-transform:uppercase; letter-spacing:2px; line-height:1.25; }}
.foot {{ display:flex; justify-content:space-between; align-items:center; font-weight:600; font-size:22px; color:{MUTED}; }}
.foot .swipe {{ color:{BALL}; font-weight:800; letter-spacing:3px; }}
.kicker {{ font-weight:900; font-size:34px; letter-spacing:10px; color:{BALL}; }}
.cover-hl {{ font-family:Anton; font-size:172px; line-height:.95; text-transform:uppercase; margin-top:28px; }}
.cover-sub {{ font-weight:600; font-size:40px; line-height:1.35; color:#DCE1EC; margin-top:40px; max-width:860px; }}
.five {{ display:flex; gap:14px; margin-top:56px; }}
.five span {{ width:66px; height:66px; border-radius:50%; display:flex; align-items:center; justify-content:center; font-family:Anton; font-size:34px; background:{NAVY}; border:3px solid {TURF}; }}
.five span.on {{ background:{BALL}; color:{INK}; border-color:{BALL}; }}
.cta-q {{ font-weight:800; font-size:46px; line-height:1.3; margin-top:44px; }}
.cta-f {{ font-weight:500; font-size:36px; line-height:1.4; color:#DCE1EC; margin-top:30px; }}
.handle {{ display:inline-block; align-self:flex-start; margin-top:48px; background:{BALL}; color:{INK}; font-weight:900; font-size:40px; padding:18px 30px; border-radius:10px; }}
.actions {{ display:flex; gap:22px; margin-top:44px; }}
.actions div {{ border:3px solid {TURF}; border-radius:10px; padding:16px 24px; font-weight:800; font-size:26px; letter-spacing:2px; }}
"""


_ICON_N = [0]


def icon_svg(size=88, rounded=True, dot=None):
    """FHi monogram: turf-blue tile, shooting-circle 'D' in lime, the ball dots the i.
    The letters' bottoms are cut on a curve concentric with the D, so they arch over it.
    Geometry from Anton metrics (cap height 1760/2048) at font-size 52 in a 100-unit box."""
    _ICON_N[0] += 1
    mid = f"fhiclip{_ICON_N[0]}"
    r = 20 if rounded else 0
    return f"""<svg width="{size}" height="{size}" viewBox="0 0 100 100" xmlns="http://www.w3.org/2000/svg">
  <defs><mask id="{mid}"><rect width="100" height="100" fill="#fff"/><circle cx="50" cy="100" r="{ARC_R + 3 + GAP}" fill="#000"/></mask></defs>
  <rect width="100" height="100" rx="{r}" fill="{TURF}"/>
  <path d="M{50 - ARC_R} 100 A{ARC_R} {ARC_R} 0 0 1 {50 + ARC_R} 100" fill="none" stroke="{BALL}" stroke-width="6"/>
  <g mask="url(#{mid})" fill="{WHITE}">
    <text x="20.55" y="{BASE}" font-family="Anton" font-size="52">FH</text>
    <rect x="70.81" y="{BASE - 31}" width="8.63" height="31"/>
  </g>
  <circle cx="75.12" cy="{BASE - 39}" r="6" fill="{BALL}"/>
</svg>"""


def pitch_bg():
    """Faint pitch markings: shooting circle + dashed 5m arc + 23m line."""
    return f"""<svg class="pitch" viewBox="0 0 1080 1350" xmlns="http://www.w3.org/2000/svg">
  <defs><radialGradient id="g" cx="85%" cy="10%" r="70%">
    <stop offset="0" stop-color="{TURF}" stop-opacity=".22"/><stop offset="1" stop-color="{TURF}" stop-opacity="0"/></radialGradient></defs>
  <rect width="1080" height="1350" fill="url(#g)"/>
  <g fill="none" stroke="#FFFFFF" stroke-opacity=".05" stroke-width="4">
    <path d="M140 1350 A400 400 0 0 1 940 1350"/>
    <path d="M40 1350 A500 500 0 0 1 1040 1350" stroke-dasharray="22 22"/>
    <line x1="0" y1="560" x2="1080" y2="560"/>
  </g>
</svg>"""


def header(date_label):
    return f"""<div class="top">
  <div class="brand">{icon_svg(78)}<div class="wm"><div class="a">FIELD HOCKEY</div><div class="b">INSIDER</div></div></div>
  <div class="date">{html.escape(date_label)}</div>
</div>"""


FIT_JS = """<script>
function fit(){const m=document.querySelector('.main'); if(!m) return;
 const els=[...m.querySelectorAll('.hl,.cover-hl,.body,.cover-sub,.cta-q')];
 for(let k=0;k<40 && m.scrollHeight>m.clientHeight+1;k++){
  els.forEach(e=>{const f=parseFloat(getComputedStyle(e).fontSize); e.style.fontSize=(f*0.96)+'px';});}
 document.body.dataset.fitted='1';}
document.fonts.ready.then(fit);
</script>"""


def page(inner):
    return f"<!doctype html><html><head><meta charset='utf-8'><style>{CSS}</style></head><body>{inner}{FIT_JS}</body></html>"


def cover_slide(d):
    c = d["cover"]
    dots = "".join(f"<span class='{ 'on' if i == 1 else ''}'>{i}</span>" for i in range(1, 6))
    return page(f"""<div class="slide">{pitch_bg()}{header(d['date_label'])}
<div class="main"><div class="kicker">{html.escape(c['kicker'])}</div>
<div class="cover-hl">{html.escape(c['headline'])}</div>
<div class="cover-sub">{html.escape(c['sub'])}</div><div class="five">{dots}</div></div>
<div class="foot"><span>{html.escape(d['handle'])}</span><span class="swipe">SWIPE →</span></div></div>""")


def story_slide(d, i, s):
    last = i == len(d["stories"])
    return page(f"""<div class="slide">{pitch_bg()}{header(d['date_label'])}
<div class="main"><div class="num">{i:02d}</div><div class="tag">{html.escape(s['tag'])}</div>
<div class="hl">{html.escape(s['headline'])}</div>
<div class="body">{html.escape(s['body'])}</div>
<div class="stat"><div class="v">{html.escape(s['stat'])}</div><div class="l">{html.escape(s['stat_label'])}</div></div></div>
<div class="foot"><span>Source: {html.escape(s['source'])}</span><span class="swipe">{'ONE MORE →' if last else 'SWIPE →'}</span></div></div>""")


def cta_slide(d):
    c = d["cta"]
    return page(f"""<div class="slide">{pitch_bg()}{header(d['date_label'])}
<div class="main"><div class="kicker">FIELD HOCKEY INSIDER</div>
<div class="cover-hl" style="font-size:150px">{html.escape(c['headline'])}</div>
<div class="cta-q">{html.escape(c['question'])}</div>
<div class="cta-f">{html.escape(c['follow'])}</div>
<div class="handle">{html.escape(d['handle'])}</div>
<div class="actions"><div>SAVE</div><div>SHARE</div><div>FOLLOW</div></div></div>
<div class="foot"><span>Every day · From grassroots to GB</span><span></span></div></div>""")


def brand_pages():
    profile = page(f"""<div style="width:1080px;height:1080px;display:flex;align-items:center;justify-content:center;background:{TURF}">
{icon_svg(1080, rounded=False, dot=(72, 26))}</div>""")
    wordmark = page(f"""<div style="width:1080px;height:1350px;display:flex;flex-direction:column;align-items:center;justify-content:center;gap:40px;background:{INK}">
{icon_svg(300)}<div style="text-align:center;line-height:1"><div style="font-weight:700;font-size:44px;letter-spacing:14px;color:{MUTED}">FIELD HOCKEY</div>
<div style="font-family:Anton;font-size:170px;letter-spacing:6px;color:{WHITE};margin-top:12px">INSIDER</div></div>
<div style="display:flex;gap:24px;margin-top:40px">{''.join(f'<div style="width:120px;height:120px;border-radius:14px;background:{c};border:2px solid #2A3550"></div>' for c in (INK, TURF, BALL, WHITE))}</div>
<div style="font-weight:600;font-size:26px;color:{MUTED};letter-spacing:2px">INK {INK} · TURF {TURF} · BALL {BALL} · WHITE</div>
<div style="font-weight:600;font-size:26px;color:{MUTED};letter-spacing:2px">Headlines: Anton · Body: Inter</div></div>""")
    return {"brand_profile_picture.png": (profile, 1080, 1080), "brand_sheet.png": (wordmark, 1080, 1350)}


def main(data_path, out_dir, brand=True):
    d = json.loads(pathlib.Path(data_path).read_text())
    out = pathlib.Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    jobs = {"01_cover.png": (cover_slide(d), 1080, 1350)}
    for i, s in enumerate(d["stories"], 1):
        jobs[f"{i + 1:02d}_story.png"] = (story_slide(d, i, s), 1080, 1350)
    jobs[f"{len(d['stories']) + 2:02d}_follow.png"] = (cta_slide(d), 1080, 1350)
    if brand:
        jobs.update(brand_pages())
    with sync_playwright() as p:
        kw = {"executable_path": os.environ["CHROME_PATH"]} if os.environ.get("CHROME_PATH") else {}
        b = p.chromium.launch(args=["--allow-file-access-from-files"], **kw)
        pg = b.new_page()
        for name, (doc, w, h) in jobs.items():
            pg.set_viewport_size({"width": w, "height": h})
            tmp = out / "_tmp.html"
            tmp.write_text(doc, encoding="utf-8")
            pg.goto(f"file://{tmp.resolve()}")
            pg.wait_for_function("document.body.dataset.fitted==='1' || !document.querySelector('.main')", timeout=10000)
            pg.wait_for_timeout(150)
            pg.screenshot(path=str(out / name), clip={"x": 0, "y": 0, "width": w, "height": h})
            if name[0].isdigit():  # Instagram's API only accepts JPEG
                Image.open(out / name).convert("RGB").save(out / name.replace(".png", ".jpg"), quality=92)
                (out / name).unlink()
        tmp.unlink()
        b.close()
    print("\n".join(sorted(jobs)))


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
