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
ONLY = {int(x) for x in os.environ.get("ONLY", "").replace(",", " ").split()}   # page/post ids; empty = all
base = os.environ["WP_URL"].rstrip("/") + "/wp-json/wp/v2"
s = requests.Session()
s.auth = (os.environ["WP_USER"], os.environ["WP_APP_PASSWORD"].replace(" ", ""))
s.headers["User-Agent"] = "FHI-bot/1.0"

SIMPLE = {"vc_row", "vc_column", "vc_row_inner", "vc_column_inner", "vc_raw_html", "vc_column_text"}
TAG = re.compile(r"\[/?(vc_[a-z_]+)")


def decode_raw(b64):
    return urllib.parse.unquote(base64.b64decode(b64.strip()).decode())


def _armour(m):
    """Inline scripts are stored base64-encoded so WordPress's text filters can't mangle them (&& -> &#038;&#038;)."""
    attrs, code = m.group(1), m.group(2)
    if not code.strip():
        return m.group(0)
    b64 = base64.b64encode(code.encode()).decode()
    return (f"<script{attrs}>(0,eval)(new TextDecoder().decode(Uint8Array.from(atob('{b64}'),"
            f"function(c){{return c.charCodeAt(0)}})))</script>")


def block(html):
    html = re.sub(r"<script((?:(?!src=)[^>])*)>(.*?)</script>", _armour, html, flags=re.S)
    return "<!-- wp:html -->\n" + html.strip() + "\n<!-- /wp:html -->"


ROW = re.compile(r"\[vc_row(?:_inner)?([^\]]*)\](.*?)\[/vc_row(?:_inner)?\]", re.S)
COL = re.compile(r"\[vc_column(?:_inner)?([^\]]*)\](.*?)\[/vc_column(?:_inner)?\]", re.S)
PIECE = re.compile(r"\[vc_raw_html[^\]]*\](.*?)\[/vc_raw_html\]|\[vc_column_text[^\]]*\](.*?)\[/vc_column_text\]", re.S)
BLOCKTAG = re.compile(r"^\s*<(p|div|ul|ol|li|h[1-6]|table|form|section|blockquote|figure|hr|style|script)\b", re.I)


def autop(text):
    """A small version of WordPress's paragraph maker, for text that moves into an HTML block."""
    out = []
    for chunk in re.split(r"\n\s*\n", text.strip()):
        chunk = chunk.strip()
        if not chunk:
            continue
        out.append(chunk if BLOCKTAG.match(chunk) or chunk.startswith("[") else "<p>" + chunk.replace("\n", "<br>\n") + "</p>")
    return "\n".join(out)


def width(attrs):
    m = re.search(r'width="(\d+)/(\d+)"', attrs)
    return int(m.group(1)) / int(m.group(2)) if m else 1.0


def describe(raw):
    out = []
    for ra, rb in ROW.findall(raw):
        keys = ",".join(re.findall(r"(\w+)=", ra)) or "-"
        out.append("row[%s] cols=%s" % (keys, [round(width(ca), 2) for ca, _ in COL.findall(rb)]))
    return "; ".join(out)


def convert(raw):
    rows = ROW.findall(raw)
    multi = any(len(COL.findall(body)) > 1 for _, body in rows)
    if "[vc_raw_html" not in raw and not multi:
        # Plain one-column text pages stay ordinary (classic) content, so WordPress still makes the paragraphs.
        body = re.sub(r"\[/?vc_(row|column|row_inner|column_inner)[^\]]*\]", "", raw)
        body = re.sub(r"\[/?vc_column_text[^\]]*\]", "", body)
        return body.strip()
    blocks = []
    for _, body in rows:
        cols = COL.findall(body) or [("", body)]
        rendered = []
        for attrs, cbody in cols:
            pieces, pos = [], 0
            for m in PIECE.finditer(cbody):
                loose = cbody[pos:m.start()].strip()      # anything sitting straight in the column, e.g. a form shortcode
                if loose:
                    pieces.append(autop(loose))
                pieces.append(decode_raw(m.group(1)) if m.group(1) is not None else autop(m.group(2)))
                pos = m.end()
            if cbody[pos:].strip():
                pieces.append(autop(cbody[pos:].strip()))
            rendered.append((width(attrs), "\n".join(pieces)))
        if len(rendered) == 1:
            blocks.append(block(rendered[0][1]))
        else:   # side-by-side columns that stack on phones, like the WPBakery row did
            inner = "".join(f'<div style="flex:{w:.3f} 1 300px;min-width:0">\n{h}\n</div>' for w, h in rendered)
            blocks.append(block(f'<div class="fhi-cols" style="display:flex;flex-wrap:wrap;gap:40px;align-items:flex-start">{inner}</div>'))
    return "\n\n".join(blocks)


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
        if ONLY and it["id"] not in ONLY:
            continue
        if "[vc_" not in raw and ONLY:
            revs = s.get(f"{base}/{kind}/{it['id']}/revisions", params={"context": "edit", "per_page": 20}, timeout=60).json()
            older = [r for r in revs if "[vc_" in r.get("content", {}).get("raw", "")]
            if older:
                raw = older[0]["content"]["raw"]     # newest revision that still had the WPBakery layout
                print("FROM REVISION", older[0]["id"], "for", it["slug"])
        if "[vc_" not in raw:
            continue
        tags = sorted(set(TAG.findall(raw)))
        other = [t for t in tags if t not in SIMPLE]
        layout = describe(raw)
        label = f"{kind[:-1]} {it['id']} {it['slug']} ({it['status']}): {', '.join(tags)} | {layout}"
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
