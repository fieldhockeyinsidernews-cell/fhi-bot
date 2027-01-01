"""Small, repeatable additions to pages that were built by hand in WordPress (not from site_pages/).

  page_patches/<slug>.json
  {"slug": "partner-with-fhi", "ops": [
     {"type": "insert_after_paragraph", "id": "stinger", "match": "some words in the paragraph",
      "html": "<figure data-fhi=\"stinger\">...</figure>"}]}

"insert_after_paragraph" finds the paragraph holding "match" and adds "html" straight after it.
Each op is safe to run again: it does nothing if an element with data-fhi="<id>" is already on the page,
or if the words aren't found. "replace_text" swaps one piece of text or a link for another.
Only the pages listed here are touched. Add "kind": "posts" to patch a news post instead of a page.
Env: WP_URL, WP_USER, WP_APP_PASSWORD.
"""
import base64
import json
import os
import pathlib
import re

import requests

ROOT = pathlib.Path(__file__).resolve().parent


def _api():
    base = os.environ["WP_URL"].rstrip("/")
    s = requests.Session()
    s.auth = (os.environ["WP_USER"], os.environ["WP_APP_PASSWORD"].replace(" ", ""))
    s.headers["User-Agent"] = "FHI-bot/1.0"
    return base + "/wp-json/wp/v2", s


def _armour(m):
    attrs, code = m.group(1), m.group(2)
    if not code.strip():
        return m.group(0)
    b64 = base64.b64encode(code.encode()).decode()
    return (f"<script{attrs}>(0,eval)(new TextDecoder().decode(Uint8Array.from(atob('{b64}'),"
            f"function(c){{return c.charCodeAt(0)}})))</script>")


def armour(html):
    return re.sub(r"<script((?:(?!src=)[^>])*)>(.*?)</script>", _armour, html, flags=re.S)


def patch(path):
    spec = json.loads(pathlib.Path(path).read_text())
    api, s = _api()
    kind = spec.get("kind", "pages")
    r = s.get(f"{api}/{kind}", params={"slug": spec["slug"], "context": "edit"}, timeout=30)
    r.raise_for_status()
    found = r.json()
    if not found:
        print("Not found or not published:", spec["slug"])
        return
    page = found[0]
    content = page["content"]["raw"]
    changed = False
    for op in spec["ops"]:
        if op.get("type") == "replace_text":
            if op["from"] in content:
                content = content.replace(op["from"], op["to"])
                changed = True
                print("Text:", op["from"], "->", op["to"])
            continue
        if f'data-fhi="{op["id"]}"' in content:
            print("Already there:", op["id"])
            continue
        i = content.find(op["match"])
        if i < 0:
            print("Words not found, skipped:", op["id"])
            continue
        end = content.find("</p>", i)
        if end >= 0:
            end += len("</p>")
        else:   # classic pages store no <p> tags: a blank line, or the end of the page, closes the paragraph
            gap = re.search(r"\r?\n[ \t]*\r?\n", content[i:])
            end = i + gap.start() if gap else len(content)
        content = content[:end] + "\n\n" + armour(op["html"]) + content[end:]
        changed = True
        print("Added:", op["id"])
    if changed:
        r = s.post(f"{api}/{kind}/{page['id']}", json={"content": content}, timeout=60)
        r.raise_for_status()
        print("Saved", kind, page["id"])


if __name__ == "__main__":
    for p in sorted((ROOT / "page_patches").glob("*.json")):
        patch(p)
