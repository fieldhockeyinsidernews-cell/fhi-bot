"""Field Hockey Insider - 15-second Reel from the day's post.json.

Usage: python reel.py post.json out_dir   -> out_dir/reel.mp4 (+ reel_cover.jpg)

Vertical 1080x1920, big headlines only (readable while scrolling), slow zoom on each frame and quick
slide transitions. Key content sits inside Instagram's safe zone (roughly y 250-1500) so the like/comment
buttons and caption don't cover it. The video has a silent audio track: add music in the Instagram app
when posting by hand (the posting API can't attach Instagram's music library).
"""
import html
import json
import os
import pathlib
import shutil
import subprocess
import sys
import tempfile

from playwright.sync_api import sync_playwright

import render
from render import BALL, INK, MUTED, NAVY, TURF, WHITE

W, H, FPS = 1080, 1920, 30
COVER_S, STORY_S, END_S, XF = 2.8, 2.4, 2.2, 0.3   # about 15s once transitions overlap

CSS = render.CSS + f"""
body {{ width:{W}px; height:{H}px; }}
.r {{ position:relative; width:{W}px; height:{H}px; padding:150px 84px 0; display:flex; flex-direction:column; overflow:hidden; }}
.r .pitch {{ position:absolute; inset:0; z-index:0; }}
.r > * {{ position:relative; z-index:1; }}
.zone {{ height:1250px; display:flex; flex-direction:column; justify-content:center; }}
.prog {{ display:flex; gap:12px; margin-top:44px; }}
.prog i {{ flex:1; height:10px; border-radius:5px; background:{NAVY}; }}
.prog i.on {{ background:{BALL}; }}
.r .num {{ font-size:200px; }}
.r .tag {{ font-size:30px; margin:30px 0 30px; }}
.r .hl {{ font-size:150px; line-height:.98; }}
.r .stat {{ margin-top:56px; }}
.r .stat .v {{ font-size:120px; }}
.r .stat .l {{ font-size:32px; }}
.r .cover-hl {{ font-size:190px; }}
.r .kicker {{ font-size:38px; }}
.big-sub {{ font-weight:700; font-size:46px; line-height:1.3; color:#DCE1EC; margin-top:44px; }}
.big-sub b {{ color:{BALL}; }}
.end-hl {{ font-family:Anton; font-size:170px; line-height:.95; text-transform:uppercase; margin-top:26px; }}
.r .handle {{ font-size:54px; padding:22px 36px; margin-top:56px; }}
"""

FIT = render.FIT_JS.replace("document.querySelector('.main')", "document.querySelector('.zone')") \
                   .replace("'.hl,.cover-hl,.body,.cover-sub,.cta-q'", "'.hl,.cover-hl,.end-hl,.big-sub'")


def _bg():
    return render.pitch_bg().replace('viewBox="0 0 1080 1350"', f'viewBox="0 0 {W} {H}" preserveAspectRatio="xMidYMid slice"')


def _page(inner):
    return f"<!doctype html><html><head><meta charset='utf-8'><style>{CSS}</style></head><body>{inner}{FIT}</body></html>"


def _prog(n, on):
    return "<div class='prog'>" + "".join(f"<i class='{'on' if k <= on else ''}'></i>" for k in range(1, n + 1)) + "</div>"


def frames(d):
    e = html.escape
    n = len(d["stories"])
    out = [_page(f"""<div class="r">{_bg()}{render.header(d['date_label'])}<div class="zone">
<div class="kicker">{e(d['cover'].get('kicker', 'THE DAILY FIVE'))}</div>
<div class="cover-hl">{e(d['cover']['headline'])}</div>
<div class="big-sub"><b>{n} stories</b> in 15 seconds 👇</div>{_prog(n, 0)}</div></div>""")]
    for i, s in enumerate(d["stories"], 1):
        out.append(_page(f"""<div class="r">{_bg()}{render.header(d['date_label'])}<div class="zone">
<div class="num">{i:02d}</div><div class="tag">{e(s['tag'])}</div>
<div class="hl">{e(s['headline'])}</div>
<div class="stat"><div class="v">{e(s['stat'])}</div><div class="l">{e(s['stat_label'])}</div></div>{_prog(n, i)}</div></div>"""))
    out.append(_page(f"""<div class="r">{_bg()}{render.header(d['date_label'])}<div class="zone">
<div class="kicker">FIELD HOCKEY INSIDER</div>
<div class="end-hl">5 STORIES. EVERY MORNING.</div>
<div class="big-sub">Full stories in today's carousel. <b>Follow</b> so you never miss one.</div>
<div class="handle">{e(d['handle'])}</div></div></div>"""))
    return out


def main(data_path, out_dir):
    d = json.loads(pathlib.Path(data_path).read_text())
    out = pathlib.Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    tmp = pathlib.Path(tempfile.mkdtemp())
    pages = frames(d)
    with sync_playwright() as p:
        kw = {"executable_path": os.environ["CHROME_PATH"]} if os.environ.get("CHROME_PATH") else {}
        b = p.chromium.launch(args=["--allow-file-access-from-files"], **kw)
        pg = b.new_page(viewport={"width": W, "height": H})
        for k, doc in enumerate(pages):
            f = tmp / f"f{k}.html"
            f.write_text(doc, encoding="utf-8")
            pg.goto(f"file://{f}")
            pg.wait_for_function("document.body.dataset.fitted==='1'", timeout=10000)
            pg.wait_for_timeout(150)
            pg.screenshot(path=str(tmp / f"f{k}.png"))
        b.close()

    durs = [COVER_S] + [STORY_S] * len(d["stories"]) + [END_S]
    cmd = ["ffmpeg", "-y", "-loglevel", "error"]
    for k, t in enumerate(durs):
        cmd += ["-loop", "1", "-t", f"{t}", "-i", str(tmp / f"f{k}.png")]
    total = sum(durs) - XF * (len(durs) - 1)
    cmd += ["-f", "lavfi", "-t", f"{total:.2f}", "-i", "anullsrc=r=44100:cl=stereo"]
    parts = []
    for k, t in enumerate(durs):   # gentle push-in: 1.00 -> 1.04 over each frame
        frames_n = int(t * FPS)
        parts.append(f"[{k}:v]scale={W * 2}:{H * 2},zoompan=z='1+0.04*on/{frames_n}':x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)'"
                     f":d={frames_n}:s={W}x{H}:fps={FPS},setsar=1,format=yuv420p[v{k}]")
    last, off = "v0", 0.0
    for k in range(1, len(durs)):
        off += durs[k - 1] - XF
        trans = "fade" if k == len(durs) - 1 else "slideleft"
        parts.append(f"[{last}][v{k}]xfade=transition={trans}:duration={XF}:offset={off:.2f}[x{k}]")
        last = f"x{k}"
    cmd += ["-filter_complex", ";".join(parts), "-map", f"[{last}]", "-map", f"{len(durs)}:a",
            "-c:v", "libx264", "-preset", "veryfast", "-crf", "20", "-pix_fmt", "yuv420p", "-r", str(FPS),
            "-c:a", "aac", "-b:a", "128k", "-shortest", "-movflags", "+faststart", str(out / "reel.mp4")]
    subprocess.run(cmd, check=True)
    from PIL import Image
    Image.open(tmp / "f0.png").convert("RGB").save(out / "reel_cover.jpg", quality=90)
    shutil.rmtree(tmp, ignore_errors=True)
    return out / "reel.mp4"


if __name__ == "__main__":
    print(main(sys.argv[1], sys.argv[2]))
