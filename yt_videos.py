"""Keeps the homepage "GB HIGHLIGHTS" videos up to date.

Reads the England and GB Hockey YouTube channel's public feed, keeps videos whose
title or description is about a Great Britain men's or women's team, and writes
the newest three to docs/videos.json (home.js reads that file).
If the feed has fewer than three GB videos, older ones from the last run fill the gaps.
"""
import json, os, re, sys
import xml.etree.ElementTree as ET
import requests

HANDLE = "https://www.youtube.com/@GBHockeyTV"
CHANNEL = "England and GB Hockey"
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "docs", "videos.json")
UA = {"User-Agent": "Mozilla/5.0 (fhi-bot)", "Accept-Language": "en-GB,en;q=0.9"}
NS = {"a": "http://www.w3.org/2005/Atom", "yt": "http://www.youtube.com/xml/schemas/2015",
      "media": "http://search.yahoo.com/mrss/"}

GB = re.compile(r"\b(great britain|gb|team gb|gbr)\b", re.I)
GB_TEAM = re.compile(r"\b(great britain|gb)('s)? (men|women)", re.I)
WOMEN = re.compile(r"\b(women'?s?|ladies)\b", re.I)
MEN = re.compile(r"\bmen'?s?\b", re.I)
COMPS = [(r"pro ?league", "PRO LEAGUE"), (r"olympic", "OLYMPICS"), (r"world cup", "WORLD CUP"),
         (r"nations cup", "NATIONS CUP"), (r"\btest (match|series)", "TEST MATCH"), (r"\bfriendly\b", "FRIENDLY")]


def channel_id():
    cid = os.environ.get("YT_CHANNEL_ID")
    if cid:
        return cid
    h = requests.get(HANDLE, headers=UA, timeout=30).text
    m = re.search(r'"(?:externalId|channelId)":"(UC[\w-]{22})"', h) or \
        re.search(r'youtube\.com/channel/(UC[\w-]{22})', h)
    if not m:
        sys.exit("Could not find the channel id")
    return m.group(1)


def tidy(title):
    """'Epic shootout! | Argentina v Great Britain Game Two Highlights | FIH Hockey Pro League 26/27'
    becomes 'Epic shootout! Argentina v Great Britain, Game Two highlights' (the tag already names the competition)."""
    parts = [p.strip() for p in title.split("|") if p.strip()]
    keep = [p for p in parts if not re.search(r"\b(FIH|pro ?league|olympic|world cup|nations cup)\b", p, re.I)] or parts[:1]
    t = " ".join(keep)
    t = re.sub(r",?\s+(Game \w+)", r", \1", t)
    t = re.sub(r"\bHighlights\b", "highlights", t)
    return re.sub(r"\s{2,}", " ", t).strip()


def tag_for(title, desc):
    t = title + " " + desc[:1500]
    side = "WOMEN" if WOMEN.search(t) else ("MEN" if MEN.search(t) else "GB")
    comp = next((lab for key, lab in COMPS if re.search(key, t, re.I)), "HIGHLIGHTS")
    return side + " \u00b7 " + comp


def feed(cid):
    # YouTube's feed often answers 5xx for a few minutes; retry, then give up quietly
    # (the videos already on the site stay), so a failed run means a real problem.
    import time
    x = None
    for attempt in range(4):
        try:
            x = requests.get("https://www.youtube.com/feeds/videos.xml", params={"channel_id": cid},
                             headers=UA, timeout=30)
            if x.status_code < 500:
                break
        except requests.RequestException as err:
            print("Feed error:", err)
        time.sleep(20 * (attempt + 1))
    if x is None or x.status_code >= 500:
        print("YouTube feed unavailable; keeping the current videos")
        sys.exit(0)
    x.raise_for_status()
    root = ET.fromstring(x.content)
    out = []
    print("Feed has", len(root.findall("a:entry", NS)), "videos")
    for e in root.findall("a:entry", NS):
        vid = e.findtext("yt:videoId", "", NS)
        title = e.findtext("a:title", "", NS).strip()
        link = (e.find("a:link", NS).get("href") if e.find("a:link", NS) is not None else "")
        desc = e.findtext("media:group/media:description", "", NS) or ""
        if not vid or "/shorts/" in link:
            continue
        # The title must name GB, or the description must name a GB men's or women's team
        # (descriptions often mention "England and GB Hockey", so GB alone there doesn't count).
        if not GB.search(title) and not GB_TEAM.search(desc[:500]):
            continue
        out.append({"id": vid, "title": tidy(title), "channel": CHANNEL, "tag": tag_for(title, desc),
                    "published": e.findtext("a:published", "", NS)})
    return out


def main():
    try:
        old = json.load(open(OUT)).get("videos", [])
    except Exception:
        old = []
    new = feed(channel_id())
    seen, vids = set(), []
    for v in new + old:
        if v["id"] not in seen:
            seen.add(v["id"])
            vids.append(v)
    vids = vids[:3]
    if len(vids) < 3:
        print("Only", len(vids), "GB videos found; leaving the file as it is")
        if not old:
            sys.exit(0)
        return
    for v in vids:
        v["title"] = tidy(v["title"])
    if vids == old:
        print("No change")
        return
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    json.dump({"videos": vids}, open(OUT, "w"), ensure_ascii=False, indent=1)
    for v in vids:
        print(v["tag"], "|", v["title"])


if __name__ == "__main__":
    main()
