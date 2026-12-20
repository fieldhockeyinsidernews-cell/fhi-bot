"""Field Hockey Insider daily run.

  python run_daily.py build     -> research + fact-check + render into docs/posts/<date>/
  python run_daily.py publish   -> wait for GitHub Pages, post the carousel, log history

Env: ANTHROPIC_API_KEY, IG_USER_ID, IG_ACCESS_TOKEN, PAGES_BASE_URL
     (e.g. https://yourname.github.io/fhi-bot), DRY_RUN=true to skip posting.
"""
import datetime as dt
import json
import os
import pathlib
import sys
from zoneinfo import ZoneInfo

ROOT = pathlib.Path(__file__).resolve().parent
TODAY = dt.datetime.now(ZoneInfo("Europe/London")).date()
DAY_DIR = ROOT / "docs" / "posts" / TODAY.isoformat()
HISTORY = ROOT / "history.json"


def load_history():
    return json.loads(HISTORY.read_text()) if HISTORY.exists() else []


def build():
    import render
    import research
    if (DAY_DIR / "post.json").exists():
        print("Already built today")
        return
    history = load_history()
    label = TODAY.strftime("%a %d %b %Y").upper()
    data = research.research(label, [h["headline"] for h in history])
    data["date_label"] = label
    data["handle"] = "@fieldhockeyinsider"
    DAY_DIR.mkdir(parents=True, exist_ok=True)
    (DAY_DIR / "post.json").write_text(json.dumps(data, ensure_ascii=False, indent=1))
    render.main(DAY_DIR / "post.json", DAY_DIR, brand=False)
    images = sorted(p.name for p in DAY_DIR.glob("*.jpg"))
    # Pointer for docs/index.html, the "today's post" page you open on your phone.
    (ROOT / "docs" / "latest.json").write_text(json.dumps(
        {"date": TODAY.isoformat(), "label": label, "images": images, "caption": data["caption"]},
        ensure_ascii=False, indent=1))
    print("Built", images)


def publish():
    import publish as ig
    data = json.loads((DAY_DIR / "post.json").read_text())
    if data.get("published_id") or data.get("dry_run_logged"):
        print("Already handled today")
        return
    base = os.environ["PAGES_BASE_URL"].rstrip("/")
    urls = [f"{base}/posts/{TODAY.isoformat()}/{p.name}" for p in sorted(DAY_DIR.glob("*.jpg"))]
    if os.environ.get("DRY_RUN", "").lower() == "true":
        # Warm-up week: you post by hand, but still log the stories so tomorrow doesn't repeat them.
        print("DRY_RUN: not posting. Slides:", *urls, "\nCaption:\n" + data["caption"], sep="\n")
        data["dry_run_logged"] = True
    else:
        ig.wait_until_public(urls)
        data["published_id"] = ig.publish_carousel(urls, data["caption"])
        print("Published", data["published_id"])
    (DAY_DIR / "post.json").write_text(json.dumps(data, ensure_ascii=False, indent=1))
    history = load_history() + [{"date": TODAY.isoformat(), "headline": s["headline"], "body": s["body"]}
                                for s in data["stories"]]
    HISTORY.write_text(json.dumps(history, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    {"build": build, "publish": publish}[sys.argv[1]]()
