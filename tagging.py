"""Tagging, the daily story poll and the "clubs to DM" list.

Accounts are only @-tagged when the handle is known to be right:
- handles.json "official": checked by hand on each organisation's own website.
- handles.json "clubs": club accounts opened and checked by hand on Instagram.
- handles.json "learned": club/player handles the bot confirmed earlier.
- a new handle the research found: the bot opens the page it came from (e.g. the club's own website)
  and only tags it if that page really links to instagram.com/<handle>. Confirmed handles are saved
  to "learned" so they're instant next time.
Anything unconfirmed goes on the DM list as "find their Instagram" instead of being tagged.
"""
import json
import pathlib
import re
from urllib.parse import urlparse

import requests

ROOT = pathlib.Path(__file__).resolve().parent
HANDLES = ROOT / "handles.json"
OWN = "fieldhockeyinsider"
HANDLE_RE = re.compile(r"^[a-z0-9._]{1,30}$")
SOCIAL = ("instagram.com", "facebook.com", "x.com", "twitter.com", "tiktok.com", "threads.net", "linkedin.com",
          "google.", "bing.com", "linktr.ee", "youtube.com")
MAX_MENTIONS = 15  # Instagram allows 20; leave room


def load():
    return json.loads(HANDLES.read_text()) if HANDLES.exists() else {"official": {}, "learned": {}}


def _clean(h):
    h = (h or "").strip().lstrip("@").lower()
    h = re.sub(r"^https?://(www\.)?instagram\.com/", "", h).strip("/")
    return h if HANDLE_RE.match(h) and h != OWN else ""


def _key(name):
    return re.sub(r"[^a-z0-9]", "", (name or "").lower().replace("&", "and").replace("hockey club", "hc"))


def _page_links_handle(url, handle):
    """True if the page at url links to this Instagram account."""
    try:
        host = urlparse(url).netloc.lower()
        if not url.startswith("http") or any(s in host for s in SOCIAL):
            return False
        r = requests.get(url, timeout=20, headers={"User-Agent": "Mozilla/5.0 (FHI bot; +https://fieldhockeyinsider.co.uk)"})
        found = {m.lower().rstrip("/") for m in re.findall(r"instagram\.com/([A-Za-z0-9._]{1,30})", r.text)}
        return handle in found
    except requests.RequestException:
        return False


def resolve(data):
    """Decide which accounts are safe to tag. Adds story["tags"] (confirmed handles) and returns the DM list."""
    book = load()
    known, by_name = {}, {}
    for section in ("official", "clubs", "learned"):
        for name, h in book.get(section, {}).items():
            known[h.lower()] = name
            by_name[_key(name)] = h.lower()
    changed = False
    dm = []
    seen = set()
    for i, s in enumerate(data["stories"], start=1):
        s["tags"] = []
        for a in s.get("tag_accounts") or []:
            name = (a.get("name") or "").strip()
            h = by_name.get(_key(name)) or _clean(a.get("handle"))  # a name we know beats a guessed handle
            kind = a.get("kind") or "club"
            ok = bool(h) and h in known
            if h and not ok and a.get("handle_source") and _page_links_handle(a["handle_source"], h):
                ok = True
                book.setdefault("learned", {})[name or h] = h
                known[h] = name or h
                changed = True
            if ok and h not in s["tags"]:
                s["tags"].append(h)
            if kind != "official" and (name or h) and (name or h) not in seen:
                seen.add(name or h)
                dm.append({"story": i, "name": name or "@" + h, "handle": h if ok else "",
                           "headline": s.get("headline", ""), "kind": kind})
    if changed:
        HANDLES.write_text(json.dumps(book, ensure_ascii=False, indent=1) + "\n")
    return dm


def tag_caption(caption, stories):
    """Remove any @mention that isn't confirmed, then add each story's confirmed tags to its 1️⃣..5️⃣ line."""
    allowed = {OWN} | {t for s in stories for t in s.get("tags", [])}
    caption = re.sub(r"[ \t]?(?<![\w@])@([A-Za-z0-9._]{1,30})",
                     lambda m: m.group(0) if m.group(1).lower() in allowed else "", caption)
    caption = re.sub(r"[ \t]+\n", "\n", caption)
    keys = ["1️⃣", "2️⃣", "3️⃣", "4️⃣", "5️⃣"]
    lines = caption.split("\n")
    total = len(re.findall(r"(?<![\w@])@[A-Za-z0-9._]+", caption))
    for n, s in enumerate(stories[:5]):
        idx = next((k for k, l in enumerate(lines) if l.startswith(keys[n])), None)
        if idx is None:
            continue
        for t in s.get("tags", []):
            if total >= MAX_MENTIONS:
                break
            if not re.search(rf"@{re.escape(t)}\b", lines[idx], re.I):
                lines[idx] += f" @{t}"
                total += 1
    return "\n".join(lines)


def dm_message(item):
    return (f"Hi! 👋 We featured {item['name']} in today's Daily 5 on @fieldhockeyinsider "
            f"(\"{item['headline'].title()}\"). Feel free to share it to your story 🏑 "
            f"And if you've got news, results or milestones coming up, send them our way. We'd love to cover them!")


def poll(data):
    p = data.get("story_poll") or {}
    opts = [str(o).strip()[:24] for o in p.get("options", []) if str(o).strip()][:4]
    if not p.get("question") or len(opts) < 2:
        return None
    return {"question": str(p["question"]).strip()[:80], "options": opts, "story": p.get("story")}
