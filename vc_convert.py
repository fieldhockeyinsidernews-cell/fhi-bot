"""Moves pages and posts off WPBakery so the plugin can be removed (Matt, 28 Dec 2026).

Every [vc_raw_html] block (base64 of encodeURIComponent(html)) becomes a plain Custom HTML
block; [vc_column_text] content is kept as HTML too; the [vc_row]/[vc_column] wrappers go.
Any other WPBakery element makes the script leave that page alone and report it.
WordPress keeps a revision of every page it changes, so each one can be rolled back.

MODE=report (default): only lists what would change. MODE=convert: makes the changes.
Prints only slugs, ids and shortcode names.
"""
import base64, os, re, sys, urllib.parse
import requests

MODE = os.environ.get("MODE", "report")
base = os.environ["WP_URL"].rstrip("/") + "/wp-json/wp/v2"
s = requests.Session()
s.auth = (os.environ["WP_USER"], os.environ["WP_APP_PASSWORD"].replace(" ", ""))
s.headers["User-Agent"] = "FHI-bot/1.0"

SIMPLE = {"vc_row", "vc_column", "vc_row_inner", "vc_column_inner", "vc_raw_html", "vc_column_text"}
TAG = re.compile(r"\[/?(vc_[a-z_]+)")


def decode_raw(b64):
    return urllib.parse.unquote(base64.b64decode(b64.strip()).decode())


def block(html):
    return "<!-- wp:html -->\n" + html.strip() + "\n<!-- /wp:html -->"


def convert(raw):
    parts = []
    for m in re.finditer(r"\[vc_raw_html[^\]]*\](.*?)\[/vc_raw_html\]|\[vc_column_text[^\]]*\](.*?)\[/vc_column_text\]",
                         raw, re.S):
        parts.append(block(decode_raw(m.group(1)) if m.group(1) is not None else m.group(2)))
    leftover = re.sub(r"\[vc_raw_html[^\]]*\].*?\[/vc_raw_html\]|\[vc_column_text[^\]]*\].*?\[/vc_column_text\]", "", raw, flags=re.S)
    leftover = re.sub(r"\[/?vc_(row|column|row_inner|column_inner)[^\]]*\]", "", leftover).strip()
    if leftover:          # something outside the WPBakery elements: keep it, as its own block, after the rest
        parts.append(block(leftover))
    return "\n\n".join(parts)


def items(kind):
    page = 1
    while True:
        r = s.get(f"{base}/{kind}", params={"context": "edit", "per_page": 100, "page": page,
                                            "status": "publish,draft,pending,private,future"}, timeout=60)
        if r.status_code == 400:
            return
        r.raise_for_status()
        data = r.json()
        if not data:
            return
        yield from data
        if page >= int(r.headers.get("X-WP-TotalPages", 1)):
            return
        page += 1


todo = 0
for kind in ("pages", "posts"):
    for it in items(kind):
        raw = it["content"]["raw"]
        if "[vc_" not in raw:
            continue
        tags = sorted(set(TAG.findall(raw)))
        other = [t for t in tags if t not in SIMPLE]
        label = f"{kind[:-1]} {it['id']} {it['slug']} ({it['status']}): {', '.join(tags)}"
        if other:
            print("LEAVE ", label, "-> uses", ", ".join(other))
            continue
        todo += 1
        if MODE != "convert":
            print("WOULD ", label)
            continue
        new = convert(raw)
        r = s.post(f"{base}/{kind}/{it['id']}", json={"content": new}, timeout=60)
        print("DONE  " if r.ok else f"FAILED({r.status_code}) ", label)
print(MODE, "-", todo, "item(s) can move off WPBakery")
