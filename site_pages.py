"""Create or update DRAFT pages on the WordPress site from the site_pages/ folder.

Each page is two files with the same name:
  site_pages/<slug>.json   {"title": "Page title", "slug": "page-slug"}
  site_pages/<slug>.html   the page's HTML (stored in a WPBakery Raw HTML block, like the other guide pages)

  python site_pages.py                       -> every page in site_pages/
  python site_pages.py site_pages/x.json     -> one page

Safety: by default this script only writes drafts. A page that doesn't exist yet is created as a draft.
A page that is still a draft is updated. A page that is already published (or scheduled, pending
or private) is never touched: publishing and live changes stay with Matt.
Exceptions only where Matt has approved them in the page's .json:
  "publish": true       create or update the page as published
  "live_updates": true  keep updating it after it's live (e.g. the club directory as clubs are added)
Env: WP_URL, WP_USER, WP_APP_PASSWORD (the same ones the Daily Five uses).
"""
import base64
import json
import os
import pathlib
import re
import sys
import urllib.parse

import requests

ROOT = pathlib.Path(__file__).resolve().parent
FOLDER = ROOT / "site_pages"


def _api():
    base = os.environ["WP_URL"].rstrip("/")
    s = requests.Session()
    s.auth = (os.environ["WP_USER"], os.environ["WP_APP_PASSWORD"].replace(" ", ""))
    s.headers["User-Agent"] = "FHI-bot/1.0"
    return base + "/wp-json/wp/v2", s


def _armour(m):
    """WordPress's text filters can mangle inline JavaScript (&& became &#038;&#038; on Find a Club),
    so each inline script is stored base64-encoded and decoded in the browser. Nothing for WordPress to touch."""
    attrs, code = m.group(1), m.group(2)
    if not code.strip():
        return m.group(0)
    b64 = base64.b64encode(code.encode()).decode()
    return (f"<script{attrs}>(0,eval)(new TextDecoder().decode(Uint8Array.from(atob('{b64}'),"
            f"function(c){{return c.charCodeAt(0)}})))</script>")


def wrap(html):
    """A plain WordPress Custom HTML block (the site no longer uses WPBakery)."""
    html = re.sub(r"<script((?:(?!src=)[^>])*)>(.*?)</script>", _armour, html, flags=re.S)
    return "<!-- wp:html -->\n" + html.strip() + "\n<!-- /wp:html -->"


def find(api, s, slug):
    r = s.get(f"{api}/pages", params={"slug": slug, "status": "publish,future,draft,pending,private",
                                       "context": "edit"}, timeout=30)
    r.raise_for_status()
    found = r.json()
    return found[0] if found else None


def sync(meta_path):
    meta_path = pathlib.Path(meta_path)
    meta = json.loads(meta_path.read_text())
    html_path = meta_path.with_suffix(".html")
    slug, title = meta["slug"], meta["title"]
    body = {"title": title, "content": wrap(html_path.read_text())}
    if meta.get("publish"):
        body["status"] = "publish"
    api, s = _api()
    page = find(api, s, slug)
    if page is None:
        r = s.post(f"{api}/pages", json={"status": "draft", **body, "slug": slug}, timeout=60)
        r.raise_for_status()
        p = r.json()
        print(f"Created ({p['status']}): {title} (page {p['id']})")
    elif page["status"] == "draft" or (page["status"] == "publish" and meta.get("live_updates")):
        r = s.post(f"{api}/pages/{page['id']}", json=body, timeout=60)
        r.raise_for_status()
        p = r.json()
        print(f"Updated ({p['status']}): {title} (page {p['id']})")
    else:
        print(f"Skipped: '{title}' is already {page['status']}. Live pages are only changed by hand.")
        return
    print("Edit:", os.environ["WP_URL"].rstrip("/") + f"/wp-admin/post.php?post={p['id']}&action=edit")
    print("Preview:", os.environ["WP_URL"].rstrip("/") + f"/?page_id={p['id']}&preview=true")


if __name__ == "__main__":
    targets = sys.argv[1:] or sorted(str(p) for p in FOLDER.glob("*.json"))
    for t in targets:
        sync(t)
