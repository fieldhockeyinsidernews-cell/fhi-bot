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


def reel_caption(caption):
    """Short caption for the Reel: the hook line, a pointer to the carousel, and the same 5 hashtags."""
    lines = [l for l in caption.splitlines() if l.strip()]
    tags = next((l for l in reversed(lines) if l.startswith("#")), "#hockey #fieldhockeyinsider")
    return (f"{lines[0]}\n\nToday's 5 biggest stories in British hockey in 15 seconds 🏑\n"
            f"Full stories in today's carousel on our page 👆\n\n"
            f"➕ Follow @fieldhockeyinsider for the Daily Five every morning\n\n{tags}")


def dm_list(data):
    """Who to message today, each with a ready-to-send DM."""
    import tagging
    return [dict(d, message=tagging.dm_message(d)) for d in data.get("dm_list") or []]


def build():
    import render
    import research
    replace_id = None
    if (DAY_DIR / "post.json").exists():
        if os.environ.get("REBUILD", "").lower() != "true":
            print("Already built today")
            return
        # Rebuild by hand: start the day again, but update the same website article instead of adding another.
        old = json.loads((DAY_DIR / "post.json").read_text())
        replace_id = old.get("wp_id") or old.get("wp_replace_id")
        for f in DAY_DIR.iterdir():
            f.unlink()
        print("Rebuilding today; website article to replace:", replace_id)
    history = load_history()
    label = TODAY.strftime("%a %d %b %Y").upper()
    data = research.research(label, history)
    data["date_label"] = label
    data["handle"] = "@fieldhockeyinsider"
    try:  # tags, DM list and story poll are extras: never let them block the post
        import tagging
        data["dm_list"] = tagging.resolve(data)
        data["caption"] = tagging.tag_caption(data["caption"], data["stories"])
        data["story_poll"] = tagging.poll(data)
    except Exception as e:  # noqa: BLE001
        print("Tagging step failed (post unaffected):", e)
    if replace_id:
        data["wp_replace_id"] = replace_id
    DAY_DIR.mkdir(parents=True, exist_ok=True)
    (DAY_DIR / "post.json").write_text(json.dumps(data, ensure_ascii=False, indent=1))
    render.main(DAY_DIR / "post.json", DAY_DIR, brand=False)
    images = sorted(p.name for p in DAY_DIR.glob("*.jpg") if p.name[0].isdigit())
    try:  # landscape image for the website article
        import feature
        feature.main(DAY_DIR / "post.json", DAY_DIR / "feature.jpg")
    except Exception as e:  # noqa: BLE001
        print("Website image failed (carousel unaffected):", e)
    story_name = None
    try:  # Instagram Story card (1080x1920): a bonus, never blocks the post
        import story_card
        story_card.main(DAY_DIR / "post.json", DAY_DIR / "story.jpg")
        story_name = "story.jpg"
    except Exception as e:  # noqa: BLE001
        print("Story card failed (carousel unaffected):", e)
    reel_name = None
    try:  # the Reel is a bonus: never let it block the carousel
        import reel
        reel.main(DAY_DIR / "post.json", DAY_DIR)
        reel_name = "reel.mp4"
    except Exception as e:  # noqa: BLE001
        print("Reel failed (carousel unaffected):", e)
    # Pointer for docs/index.html, the "today's post" page you open on your phone.
    (ROOT / "docs" / "latest.json").write_text(json.dumps(
        {"date": TODAY.isoformat(), "label": label, "images": images, "caption": data["caption"],
         "reel": reel_name, "reel_caption": reel_caption(data["caption"]) if reel_name else None,
         "story_poll": data.get("story_poll"), "story": story_name, "dm_list": dm_list(data)},
        ensure_ascii=False, indent=1))
    print("Built", images)


def publish():
    import publish as ig
    data = json.loads((DAY_DIR / "post.json").read_text())
    if data.get("published_id") or data.get("dry_run_logged"):
        print("Already handled today")
        return
    base = os.environ["PAGES_BASE_URL"].rstrip("/")
    urls = [f"{base}/posts/{TODAY.isoformat()}/{p.name}" for p in sorted(DAY_DIR.glob("*.jpg")) if p.name[0].isdigit()]
    if os.environ.get("DRY_RUN", "").lower() == "true":
        # Warm-up week: you post by hand, but still log the stories so tomorrow doesn't repeat them.
        print("DRY_RUN: not posting. Slides:", *urls, "\nCaption:\n" + data["caption"], sep="\n")
        data["dry_run_logged"] = True
    else:
        ig.wait_until_public(urls)
        # Tag each story slide with its confirmed accounts (slide 1 is the cover, so story n is slide n+1).
        slide_tags = {n: s.get("tags", []) for n, s in enumerate(data["stories"], start=1)}
        data["published_id"] = ig.publish_carousel(urls, data["caption"], slide_tags)
        print("Published", data["published_id"])
        reel_file = DAY_DIR / "reel.mp4"
        if os.environ.get("POST_REEL", "").lower() == "true" and reel_file.exists():
            try:
                rurl = f"{base}/posts/{TODAY.isoformat()}/reel.mp4"
                ig.wait_until_public([rurl])
                data["reel_id"] = ig.publish_reel(rurl, reel_caption(data["caption"]))
                print("Published Reel", data["reel_id"])
            except Exception as e:  # noqa: BLE001
                print("Reel not posted (carousel is live):", e)
    (DAY_DIR / "post.json").write_text(json.dumps(data, ensure_ascii=False, indent=1))
    history = load_history() + [{"date": TODAY.isoformat(), "headline": s["headline"], "body": s["body"]}
                                for s in data["stories"]]
    HISTORY.write_text(json.dumps(history, ensure_ascii=False, indent=1))


def website():
    """Publish today's Daily Five as an article on the WordPress site (independent of Instagram)."""
    if not (os.environ.get("WP_URL") and os.environ.get("WP_APP_PASSWORD")):
        print("No WordPress settings; skipping the website.")
        return
    import wordpress
    wordpress.post_day(DAY_DIR)


if __name__ == "__main__":
    {"build": build, "publish": publish, "website": website}[sys.argv[1]]()
