"""Small, repeatable edits to website widgets (e.g. the footer link lists), from site_widgets/*.json.

  {"widget": "custom_html-6", "ops": [
     {"type": "replace_li", "match": "Hockey Word", "html": "<li>...</li>"},
     {"type": "remove_li", "match": "Penalty Stroke Challenge"},
     {"type": "insert_after_li", "match": "Stick Bow Explained", "html": "<li>...</li>",
      "when_published": "practise-at-home"}]}

Each op is safe to run again: if its target is gone or its new link is already there, it does nothing.
"when_published" waits until that page slug is live, so the footer never links to a draft.
Env: WP_URL, WP_USER, WP_APP_PASSWORD.
"""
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


def _li(text):
    return re.compile(r"<li\b[^>]*>(?:(?!</li>).)*?" + re.escape(text) + r"(?:(?!</li>).)*?</li>", re.S)


def _href(html):
    m = re.search(r'href="([^"]+)"', html)
    return m.group(1) if m else html


def is_live(api, s, slug):
    r = s.get(f"{api}/pages", params={"slug": slug}, timeout=30)   # public query: only published pages
    r.raise_for_status()
    return bool(r.json())


def apply(content, ops, api, s):
    for op in ops:
        kind, m = op["type"], _li(op.get("match", "\x00"))
        if kind != "insert_after_li" and op.get("when_published") and m.search(content) \
                and not is_live(api, s, op["when_published"]):
            print("Waiting: page", op["when_published"], "isn't published yet")
            continue
        if kind == "replace_li":
            if m.search(content):
                content = m.sub(lambda _: op["html"], content, count=1)
                print("Replaced:", op["match"])
        elif kind == "remove_li":
            if m.search(content):
                content = m.sub("", content, count=1)
                print("Removed:", op["match"])
        elif kind == "retitle":
            if op["marker"] in content:
                continue
            mh = re.search(r"<h(\d)((?:(?!data-fhi)[^>])*)>\s*" + re.escape(op["from"]) + r"\s*</h\1>", content, re.I)
            if mh:
                content = content[:mh.start()] + f'<h{mh.group(1)}{mh.group(2)} {op["marker"]}>{op["to"]}</h{mh.group(1)}>' + content[mh.end():]
                print("Heading:", op["from"], "->", op["to"])
        elif kind == "set_content":
            if op["marker"] not in content:
                ul = re.search(r"<ul\b[^>]*>", content)
                content = op["html"].replace("{ul}", ul.group(0) if ul else "<ul>")
                print("Replaced whole widget content")
        elif kind == "replace_ul":
            if op["marker"] in content:
                continue
            mu = re.search(r"(<ul\b[^>]*>)(?:(?!</ul>).)*?" + re.escape(op["match"]) + r".*?</ul>", content, re.S)
            if mu:
                content = content[:mu.start()] + op["html"].replace("{ul}", mu.group(1)) + content[mu.end():]
                print("Rebuilt list:", op["match"])
        elif kind == "replace_text":
            if op["from"] in content:
                content = content.replace(op["from"], op["to"])
                print("Text:", op["from"], "->", op["to"])
        elif kind == "insert_after_li":
            if _href(op["html"]) in content:
                continue
            if op.get("when_published") and not is_live(api, s, op["when_published"]):
                print("Waiting: page", op["when_published"], "isn't published yet")
                continue
            hit = m.search(content)
            if hit:
                content = content[:hit.end()] + op["html"] + content[hit.end():]
                print("Added after:", op["match"])
    return content


def run_all(spec):
    """widget "*": apply replace_text ops to every text/HTML widget on the site."""
    api, s = _api()
    r = s.get(f"{api}/widgets", params={"context": "edit", "per_page": 100}, timeout=30)
    r.raise_for_status()
    for w in r.json():
        raw = dict((w.get("instance") or {}).get("raw") or {})
        changed = False
        for key in ("content", "text", "title"):
            if isinstance(raw.get(key), str):
                new = apply(raw[key], spec["ops"], api, s)
                if new != raw[key]:
                    raw[key], changed = new, True
        if changed:
            s.put(f"{api}/widgets/{w['id']}", json={"instance": {"raw": raw}}, timeout=30).raise_for_status()
            print(w["id"], "updated")


def run(path):
    spec = json.loads(pathlib.Path(path).read_text())
    if spec.get("widget") == "*":
        return run_all(spec)
    api, s = _api()
    r = s.get(f"{api}/widgets/{spec['widget']}", params={"context": "edit"}, timeout=30)
    r.raise_for_status()
    w = r.json()
    raw = dict(w["instance"]["raw"])
    new = apply(raw.get("content", ""), spec["ops"], api, s)
    if spec.get("title") and (raw.get("title") or "").strip().lower() == spec.get("title_from", "").lower():
        raw["title"] = spec["title"]
        print("Title:", spec["title"])
    elif new == raw.get("content", ""):
        print(spec["widget"], "unchanged")
        return
    raw["content"] = new
    s.put(f"{api}/widgets/{spec['widget']}", json={"instance": {"raw": raw}}, timeout=30).raise_for_status()
    print(spec["widget"], "updated")


if __name__ == "__main__":
    for p in sorted((ROOT / "site_widgets").glob("*.json")):
        run(p)
