"""Daily Five story card (1080x1920) for Instagram Stories.

Usage: python story_card.py post.json out.jpg
Shows today's cover headline, the five story headlines and today's poll question,
with clear space under the question for Instagram's poll sticker.
"""
import html
import json
import os
import pathlib
import sys

from PIL import Image
from playwright.sync_api import sync_playwright

import render
from render import BALL, INK, MUTED, NAVY, TURF

e = html.escape


def page(d):
    fonts = render.CSS.split("body {")[0]
    items = "".join(
        f'<li><b>{i}</b><span>{e(s["headline"])}</span></li>' for i, s in enumerate(d["stories"], 1))
    poll = d.get("story_poll") or {}
    q = poll.get("question")
    poll_html = (f'<div class="poll"><div class="pk">TODAY\'S POLL</div><div class="pq">{e(q)}</div>'
                 f'<div class="slot"></div></div>') if q else '<div class="poll"><div class="slot"></div></div>'
    return f"""<!doctype html><html><head><meta charset="utf-8"><style>{fonts}
body {{ width:1080px; height:1920px; background:{INK}; color:#fff; font-family:InterL; overflow:hidden; }}
.f {{ position:relative; width:1080px; height:1920px; padding:150px 80px 0; display:flex; flex-direction:column; }}
.glow {{ position:absolute; inset:0; background:radial-gradient(circle at 85% 8%, rgba(31,91,255,.28), rgba(31,91,255,0) 55%); }}
.top {{ position:relative; display:flex; justify-content:space-between; align-items:center; }}
.brand {{ display:flex; align-items:center; gap:18px; line-height:1; }}
.brand .a {{ font-weight:700; font-size:19px; letter-spacing:5px; color:{MUTED}; }}
.brand .b {{ font-family:Anton; font-size:38px; letter-spacing:2px; }}
.date {{ font-weight:700; font-size:24px; letter-spacing:3px; color:{MUTED}; }}
.kick {{ position:relative; margin-top:64px; font-weight:900; font-size:32px; letter-spacing:10px; color:{BALL}; }}
.hl {{ position:relative; font-family:Anton; text-transform:uppercase; font-size:var(--fs,112px); line-height:.98; margin-top:18px; }}
ol {{ position:relative; list-style:none; margin-top:46px; display:flex; flex-direction:column; gap:22px; }}
li {{ display:flex; gap:26px; align-items:baseline; }}
li b {{ font-family:Anton; font-size:46px; color:{BALL}; min-width:34px; }}
li span {{ font-family:Anton; font-size:44px; line-height:1.05; text-transform:uppercase; color:#DCE1EC; }}
.poll {{ position:relative; margin-top:auto; margin-bottom:150px; background:{NAVY}; border-top:8px solid {BALL}; border-radius:28px; padding:34px 40px 0; }}
.pk {{ font-weight:900; font-size:26px; letter-spacing:8px; color:{BALL}; }}
.pq {{ font-weight:800; font-size:44px; line-height:1.2; margin-top:14px; }}
.slot {{ height:260px; }}
.foot {{ position:absolute; left:80px; right:80px; bottom:70px; display:flex; justify-content:space-between; font-weight:700; font-size:26px; color:{MUTED}; }}
.foot .s {{ color:{BALL}; font-weight:800; letter-spacing:2px; }}
.bar {{ position:absolute; left:0; right:0; bottom:0; height:18px; background:{BALL}; }}
</style></head><body><div class="f"><div class="glow"></div>
<div class="top"><div class="brand">{render.icon_svg(72)}<div><div class="a">FIELD HOCKEY</div><div class="b">INSIDER</div></div></div>
<div class="date">{e(d.get("date_label", ""))}</div></div>
<div class="kick">THE DAILY FIVE</div>
<h1 class="hl">{e(d["cover"]["headline"])}</h1>
<ol>{items}</ol>
{poll_html}
<div class="foot"><span>{e(d.get("handle", "@fieldhockeyinsider"))}</span><span class="s">FULL STORIES ON OUR PAGE</span></div>
<div class="bar"></div></div>
<script>document.fonts.ready.then(()=>{{const h=document.querySelector('.hl');const f=document.querySelector('.f');let s=112;
while(s>64&&(h.scrollWidth>h.clientWidth+2||f.scrollHeight>f.clientHeight+2)){{s-=4;h.style.setProperty('--fs',s+'px')}}
document.body.dataset.ready=1}});</script></body></html>"""


def main(data_path, out_path):
    d = json.loads(pathlib.Path(data_path).read_text())
    out = pathlib.Path(out_path)
    tmp = out.with_suffix(".html")
    tmp.write_text(page(d), encoding="utf-8")
    with sync_playwright() as p:
        kw = {"executable_path": os.environ["CHROME_PATH"]} if os.environ.get("CHROME_PATH") else {}
        b = p.chromium.launch(args=["--allow-file-access-from-files"], **kw)
        pg = b.new_page(viewport={"width": 1080, "height": 1920})
        pg.goto(f"file://{tmp.resolve()}")
        pg.wait_for_selector("body[data-ready]", timeout=15000)
        png = out.with_suffix(".png")
        pg.screenshot(path=str(png))
        b.close()
    Image.open(png).convert("RGB").save(out, quality=92)
    png.unlink()
    tmp.unlink()
    return out


if __name__ == "__main__":
    print(main(sys.argv[1], sys.argv[2]))
