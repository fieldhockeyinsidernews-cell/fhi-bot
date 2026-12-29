"""Builds the website's Videos page feed (docs/videos_hub.json).

Reads the public YouTube feeds of official hockey channels, keeps normal videos (no Shorts),
and writes the newest ones, newest first. The Videos page (site_pages/videos.html) reads the file.
Embedding keeps each video on its owner's channel, playing in YouTube's own player.

A channel is given by its channel id (UC...) or by its @handle; a handle is looked up once per run.
If a channel can't be found or its feed fails, it is skipped and the others still run.
Videos from earlier runs are kept (up to MAX_KEEP), so the page doesn't empty if a feed is down.
"""
import json, os, re
from datetime import datetime, timedelta, timezone
import xml.etree.ElementTree as ET
import requests

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "docs", "videos_hub.json")
UA = {"User-Agent": "Mozilla/5.0 (fhi-bot)", "Accept-Language": "en-GB,en;q=0.9"}
NS = {"a": "http://www.w3.org/2005/Atom", "yt": "http://www.youtube.com/xml/schemas/2015",
      "media": "http://search.yahoo.com/mrss/"}
MAX_KEEP = 36          # videos kept in the file
MAX_AGE_DAYS = 400     # older videos drop off (keeps last season between match weeks)
PER_CHANNEL = 12       # newest videos taken from each feed

# label: shown on the page. only / also: regexes the title must match (keeps worldwide channels to GB and
# home-nation videos, and the broadcaster to hockey). Site focus: GB, England, Scotland, Wales.
HOME = r"\b(great britain|gb|gbr|team gb|england|english|scotland|scottish|wales|welsh)\b"

# Admin, membership and how-to uploads (Hockey Wales posts many) are not match content.
SKIP = r"how ?to guide|membership|renew|refund|insurance|member report|smart lists?|club admin|webinar|switch to club account|auto ?renewal|\bAGM\b"

CHANNELS = [
    {"label": "England and GB Hockey", "group": "GB & England", "handle": "@GBHockeyTV"},
    # Playlists reach past the channel feed's newest 15 uploads (most of which are Shorts).
    {"label": "England and GB Hockey", "group": "GB & England", "playlist": "PLdL6duxPlH1I"},  # FIH Pro League 26/27
    {"label": "England and GB Hockey", "group": "Premier Division", "playlist": "PLRgfx0GdQJ10"},  # EHL Premier Division 26/27
    {"label": "England and GB Hockey", "group": "Premier Division", "playlist": "PLXnvLLVwnVmyUHj_Af-SikjLxnZ2hwtCM"},  # EHL Premier Division 25/26
    {"label": "Scottish Hockey", "group": "Scotland", "handle": "@HockeyScotland"},
    {"label": "Hockey Wales", "group": "Wales", "handle": "@HockeyWales"},
    # Worldwide channels: only videos whose title names GB or a home nation.
    {"label": "FIH Hockey", "group": "International", "id": "UCsRwclNMmdK1Kiy2O3eL6hg", "only": HOME},
    {"label": "Channel 4 Sport", "group": "GB & England", "handle": "@Channel4Sport",
     "only": HOME, "also": r"\bhockey\b"},
]

COMPS = [(r"pro ?league", "PRO LEAGUE"), (r"world cup", "WORLD CUP"), (r"olympic", "OLYMPICS"),
         (r"euro ?hockey|euros\b", "EUROS"), (r"nations cup", "NATIONS CUP"), (r"indoor", "INDOOR"),
         (r"\bhighlights?\b", "HIGHLIGHTS"), (r"interview|reacts|speaks", "INTERVIEW")]


def resolve(ch):
    if ch.get("playlist"):
        return "playlist"
    if ch.get("id"):
        return ch["id"]
    try:
        h = requests.get("https://www.youtube.com/" + ch["handle"], headers=UA, timeout=30).text
    except Exception as e:
        print("  could not open", ch["handle"], e)
        return None
    m = re.search(r'"(?:externalId|channelId)":"(UC[\w-]{22})"', h) or \
        re.search(r'youtube\.com/channel/(UC[\w-]{22})', h)
    return m.group(1) if m else None


def tag_for(title):
    t = title.lower()
    side = "WOMEN" if re.search(r"\b(women'?s?|ladies|\(w\))", t) else ("MEN" if re.search(r"\bmen'?s?\b|\(m\)", t) else "")
    comp = next((lab for key, lab in COMPS if re.search(key, t)), "VIDEO")
    return (side + " \u00b7 " + comp) if side else comp


def tidy(title):
    t = re.sub(r"\s*[|#]\s*#?\w*hockey\w*\s*$", "", title, flags=re.I)  # trailing hashtags
    t = re.sub(r"\s*\|\s*", " | ", t)
    return re.sub(r"\s{2,}", " ", t).strip()


def feed(ch, cid):
    q = {"playlist_id": ch["playlist"]} if ch.get("playlist") else {"channel_id": cid}
    x = requests.get("https://www.youtube.com/feeds/videos.xml", params=q, headers=UA, timeout=30)
    x.raise_for_status()
    root = ET.fromstring(x.content)
    out = []
    for e in root.findall("a:entry", NS)[:(15 if ch.get("playlist") else PER_CHANNEL)]:
        vid = e.findtext("yt:videoId", "", NS)
        title = (e.findtext("a:title", "", NS) or "").strip()
        link = e.find("a:link", NS)
        href = link.get("href") if link is not None else ""
        if not re.fullmatch(r"[\w-]{11}", vid or "") or "/shorts/" in href:
            continue
        if ch.get("only") and not re.search(ch["only"], title, re.I):
            continue
        if ch.get("also") and not re.search(ch["also"], title, re.I):
            continue
        if re.search(SKIP, title, re.I):
            continue
        out.append({"id": vid, "title": tidy(title), "channel": ch["label"], "group": ch["group"],
                    "tag": tag_for(title), "published": e.findtext("a:published", "", NS)})
    return out


def main():
    try:
        old = json.load(open(OUT)).get("videos", [])
    except Exception:
        old = []
    new = []
    for ch in CHANNELS:
        cid = resolve(ch)
        if not cid:
            print("Skipped (channel not found):", ch["label"])
            continue
        try:
            got = feed(ch, cid)
            print(f"{ch['label']} {ch.get('playlist', '')}: {len(got)} videos")
            new += got
        except Exception as e:
            print("Skipped (feed failed):", ch["label"], e)
    cutoff = datetime.now(timezone.utc) - timedelta(days=MAX_AGE_DAYS)
    seen, vids = set(), []
    for v in new + old:
        if v["id"] in seen or re.search(SKIP, v.get("title", ""), re.I):
            continue
        try:
            if datetime.fromisoformat(v["published"]) < cutoff:
                continue
        except Exception:
            continue
        seen.add(v["id"])
        vids.append(v)
    vids.sort(key=lambda v: v["published"], reverse=True)
    vids = vids[:MAX_KEEP]
    if not vids:
        print("No videos found; leaving the file as it is")
        return
    if vids == old:
        print("No change")
        return
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    json.dump({"updated": datetime.now(timezone.utc).isoformat(timespec="seconds"), "videos": vids},
              open(OUT, "w"), ensure_ascii=False, indent=1)
    print("Wrote", len(vids), "videos")


if __name__ == "__main__":
    main()
