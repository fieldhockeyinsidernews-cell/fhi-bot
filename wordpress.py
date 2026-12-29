"""Publish a day's Daily Five to the WordPress site as an article.

  python wordpress.py docs/posts/2026-12-21          -> posts that day (skips if already posted)

Env: WP_URL (e.g. https://fieldhockeyinsider.co.uk), WP_USER (WordPress username),
     WP_APP_PASSWORD (Users > Profile > Application Passwords), WP_STATUS (publish|draft, default publish),
     PAGES_BASE_URL (where the slide images are hosted).
Each article: SEO-friendly title, 1920x1080 featured image (feature.py), every story with its source links,
the carousel slides, a follow box, and tags. Uses WordPress's own REST API.
"""
import datetime as dt
import html
import json
import os
import pathlib
import re
import sys

import requests

CATEGORY = "Daily Five"
HASHTAG_TAGS = {"#hockey": "Hockey", "#gbhockey": "GB Hockey", "#englandhockey": "England Hockey",
                "#scottishhockey": "Scottish Hockey", "#welshhockey": "Welsh Hockey", "#indoorhockey": "Indoor Hockey",
                "#fihproleague": "Pro League", "#ehl": "EHL",
                "#olympics": "Olympics", "#brisbane2032": "Brisbane 2032"}


def _api():
    base = os.environ["WP_URL"].rstrip("/")
    s = requests.Session()
    s.auth = (os.environ["WP_USER"], os.environ["WP_APP_PASSWORD"].replace(" ", ""))
    s.headers["User-Agent"] = "FHI-bot/1.0"
    return base + "/wp-json/wp/v2", s


def _term(api, s, kind, name):
    r = s.get(f"{api}/{kind}", params={"search": name, "per_page": 20}, timeout=30)
    r.raise_for_status()
    for t in r.json():
        if html.unescape(t["name"]).lower() == name.lower():
            return t["id"]
    r = s.post(f"{api}/{kind}", json={"name": name}, timeout=30)
    if r.status_code == 400 and "term_exists" in r.text:
        return r.json()["data"]["term_id"]
    r.raise_for_status()
    return r.json()["id"]


def _title_case(s):
    """Headlines are stored in capitals for the slides; make them readable for the web."""
    small = {"a", "an", "and", "at", "for", "in", "of", "the", "to", "v", "vs", "with", "by", "as"}
    acronyms = {"GB", "EHL", "FIH", "UK", "ID", "IOC", "LA28", "U21", "U18", "U16", "NI", "BUCS", "EHL", "TV"}
    out = []
    for i, w in enumerate(s.split()):
        core = re.sub(r"[^A-Za-z0-9]", "", w.split("'")[0].split("\u2019")[0]).upper()
        if core in acronyms or re.search(r"\d", core):
            out.append(re.sub(r"(\d)S\b", r"\1s", w.upper().replace("'S", "'s").replace("\u2019S", "\u2019s")))
        elif i and w.lower() in small:
            out.append(w.lower())
        else:
            low = w.lower()
            out.append(low[:1].upper() + low[1:])
    return " ".join(out)


def article(d, day, slide_urls):
    e = html.escape
    date_txt = day.strftime("%-d %B %Y")
    hook = d["caption"].splitlines()[0].strip()
    parts = [f"<p><strong>{e(hook)}</strong></p>",
             f"<p>Here are the five biggest stories in British hockey for {date_txt}, from grassroots to GB.</p>"]
    parts.append("<ol>" + "".join(f"<li>{e(_title_case(s['headline']))}</li>" for s in d["stories"]) + "</ol>")
    for i, s in enumerate(d["stories"], 1):
        parts.append(f"<h2>{i}. {e(_title_case(s['headline']))}</h2>")
        parts.append(f"<p><em>{e(s['tag'])}</em></p>")
        parts.append(f"<p>{e(s['body'])}</p>")
        parts.append(f"<blockquote><p><strong>{e(s['stat'])}</strong> – {e(s['stat_label'])}</p></blockquote>")
        links = s.get("source_urls") or []
        if links:
            parts.append("<p>Source: " + ", ".join(
                f'<a href="{e(u)}" target="_blank" rel="noopener">{e(s["source"]) if len(links) == 1 else e(re.sub(r"^www[.]", "", u.split("/")[2]))}</a>'
                for u in links) + "</p>")
        else:
            parts.append(f"<p>Source: {e(s['source'])}</p>")
    if slide_urls:
        parts.append("<h2>Today's carousel</h2>")
        parts.append("".join(f'<figure class="wp-block-image"><img src="{e(u)}" alt="Field Hockey Insider Daily Five slide {k}" loading="lazy"/></figure>'
                             for k, u in enumerate(slide_urls, 1)))
    parts.append('<hr/><p><strong>Get the Daily Five every morning.</strong> Follow '
                 '<a href="https://www.instagram.com/fieldhockeyinsider" target="_blank" rel="noopener">@fieldhockeyinsider on Instagram</a> '
                 'and <a href="https://www.tiktok.com/@fieldhockeyinsider" target="_blank" rel="noopener">TikTok</a>.</p>')
    return "\n".join(parts)


def _upload_image(api, s, path, day):
    r = s.post(f"{api}/media", data=path.read_bytes(), timeout=120, headers={
        "Content-Disposition": f'attachment; filename="fhi-daily-five-{day.isoformat()}.jpg"', "Content-Type": "image/jpeg"})
    r.raise_for_status()
    media_id = r.json()["id"]
    s.post(f"{api}/media/{media_id}", json={"alt_text": f"Field Hockey Insider Daily Five, {day.strftime('%-d %B %Y')}"}, timeout=30)
    return media_id


def post_day(day_dir):
    day_dir = pathlib.Path(day_dir)
    d = json.loads((day_dir / "post.json").read_text())
    feature = day_dir / "feature.jpg"
    if d.get("wp_id"):
        if feature.exists() and not d.get("wp_feature"):   # upgrade an existing post to the landscape image
            api, s = _api()
            day = dt.date.fromisoformat(day_dir.name)
            mid = _upload_image(api, s, feature, day)
            s.post(f"{api}/posts/{d['wp_id']}", json={"featured_media": mid}, timeout=30).raise_for_status()
            d["wp_feature"] = True
            (day_dir / "post.json").write_text(json.dumps(d, ensure_ascii=False, indent=1))
            print("Updated featured image:", d.get("wp_link"))
        else:
            print("Already on the website:", d.get("wp_link"))
        return d["wp_link"]
    day = dt.date.fromisoformat(day_dir.name)
    api, s = _api()
    base = os.environ.get("PAGES_BASE_URL", "").rstrip("/")
    slides = sorted(p.name for p in day_dir.glob("*.jpg") if p.name[0].isdigit())
    slide_urls = [f"{base}/posts/{day_dir.name}/{n}" for n in slides] if base else []

    media_id = None
    image = feature if feature.exists() else (day_dir / slides[0] if slides else None)
    if image:
        media_id = _upload_image(api, s, image, day)

    cat = _term(api, s, "categories", CATEGORY)
    tag_names = {"Daily Five"}
    for h in re.findall(r"(?<!\S)#\w+", d["caption"]):
        if h.lower() in HASHTAG_TAGS:
            tag_names.add(HASHTAG_TAGS[h.lower()])
    tags = [_term(api, s, "tags", t) for t in sorted(tag_names)]

    title = f"{_title_case(d['cover']['headline'])} | The Daily Five, {day.strftime('%-d %B %Y')}"
    excerpt = d["caption"].splitlines()[0].strip()
    body = {"title": title, "content": article(d, day, slide_urls), "excerpt": excerpt,
            "status": os.environ.get("WP_STATUS") or "publish", "categories": [cat], "tags": tags,
            "slug": f"daily-five-{day.strftime('%-d-%B-%Y').lower()}"}
    if media_id:
        body["featured_media"] = media_id
    target = f"{api}/posts/{d['wp_replace_id']}" if d.get("wp_replace_id") else f"{api}/posts"  # rebuild: update in place
    r = s.post(target, json=body, timeout=60)
    r.raise_for_status()
    p = r.json()
    d["wp_id"], d["wp_link"] = p["id"], p["link"]
    d["wp_feature"] = feature.exists()
    (day_dir / "post.json").write_text(json.dumps(d, ensure_ascii=False, indent=1))
    print("Website post:", p["status"], p["link"])
    return p["link"]


def post_article(path):
    """Post a hand-written article (e.g. an OPINION piece) from a JSON file under articles/.

    JSON keys: title, slug, category, tags, status, excerpt, content (HTML); optional feature.jpg next to it
    (same name with .jpg). Posting again updates the same article instead of adding another.
    Add "type": "page" to publish a standalone website page (e.g. a directory) instead of a post.
    """
    path = pathlib.Path(path)
    a = json.loads(path.read_text())
    api, s = _api()
    image = path.with_suffix(".jpg")
    kind = "pages" if a.get("type") == "page" else "posts"
    body = {"title": a["title"], "slug": a["slug"], "content": a["content"], "excerpt": a.get("excerpt", ""),
            "status": a.get("status") or os.environ.get("WP_STATUS") or "publish"}
    if a.get("date"):  # with "status": "future", WordPress publishes it at this local time
        body["date"] = a["date"]
    if kind == "posts":  # pages have no categories or tags
        body["categories"] = [_term(api, s, "categories", a.get("category", "Opinion"))]
        body["tags"] = [_term(api, s, "tags", t) for t in a.get("tags", [])]
    # An image named exactly like the page steals its web address (page ends up as /slug-2/), so move any such image aside.
    for m in s.get(f"{api}/media", params={"slug": a["slug"]}, timeout=30).json() or []:
        s.post(f"{api}/media/{m['id']}", json={"slug": f"{a['slug']}-image-{m['id']}"}, timeout=30)
    if image.exists():
        r = s.post(f"{api}/media", data=image.read_bytes(), timeout=120, headers={
            "Content-Disposition": f'attachment; filename="{a["slug"]}-image.jpg"', "Content-Type": "image/jpeg"})
        r.raise_for_status()
        mid = r.json()["id"]
        s.post(f"{api}/media/{mid}", json={"alt_text": a["title"]}, timeout=30)
        body["featured_media"] = mid
    target = f"{api}/{kind}/{a['wp_id']}" if a.get("wp_id") else f"{api}/{kind}"
    r = s.post(target, json=body, timeout=60)
    r.raise_for_status()
    p = r.json()
    a["wp_id"], a["wp_link"] = p["id"], p["link"]
    path.write_text(json.dumps(a, ensure_ascii=False, indent=1))
    print("Page:" if kind == "pages" else "Article:", p["status"], p["link"])
    return p["link"]


def check():
    api, s = _api()
    r = s.get(f"{api}/users/me", params={"context": "edit"}, timeout=30)
    print(r.status_code, {k: r.json().get(k) for k in ("name", "roles")} if r.ok else r.text[:300])


if __name__ == "__main__":
    if sys.argv[1:] == ["check"]:
        check()
    elif sys.argv[1:2] == ["article"]:
        for a in sys.argv[2:]:
            post_article(a)
    else:
        for a in sys.argv[1:]:
            post_day(a)
