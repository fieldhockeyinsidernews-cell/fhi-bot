"""County club pages ("Hockey clubs in Surrey" etc.) built from the Find a Club data.

Reads the club list inside site_pages/find-a-club.html, groups clubs by county (merging a few
overlapping names), and saves one page per area with at least MIN_CLUBS clubs, plus an index
page. The cards are written into the HTML itself (not drawn by JavaScript) so search engines can
read them.

Safety, same as site_pages.py: pages are drafts unless PUBLISH is true, and a published page is only
updated if LIVE_UPDATES is true. Matt approved both on 28 Dec 2026.

  python county_pages.py            -> sync drafts to WordPress
  python county_pages.py --preview  -> write the HTML to preview/ only, touch nothing online
"""
import html
import json
import pathlib
import re
import sys
import urllib.parse
from collections import Counter, OrderedDict

ROOT = pathlib.Path(__file__).resolve().parent
SITE = "https://fieldhockeyinsider.co.uk"
MIN_CLUBS = 5
PUBLISH = True       # Matt approved publishing the county pages on 28 Dec 2026
LIVE_UPDATES = True  # keep them in step with Find a Club after they are live

# County names in the data that belong on one page.
MERGE = {
    "Avon": "Bristol and Avon", "Bristol": "Bristol and Avon",
    "Durham": "County Durham", "County Durham": "County Durham",
    "North Humberside": "East Yorkshire", "East Riding of Yorkshire": "East Yorkshire",
    "London": "London and Middlesex", "Middlesex": "London and Middlesex",
    "Co. Donegal (Ulster Hockey)": "Northern Ireland",
}
COUNTRY = {"Scotland", "Wales", "Northern Ireland"}
LEAGUE_ORDER = ["Men's Premier", "Women's Premier", "Men's Div 1 North", "Men's Div 1 South",
                "Women's Div 1 North", "Women's Div 1 South"]

CSS = """<style>
.fhc{font-family:Inter,Arial,sans-serif;color:#0A0F1C;max-width:1100px;margin:0 auto}
.fhc *{box-sizing:border-box}
.fhc-hero{background:#0A0F1C;color:#DCE1EC;border-radius:18px;padding:40px 26px;margin:30px 0 24px}
.fhc-hero .k{display:inline-block;background:#D4FF3F;color:#0A0F1C;font-weight:700;font-size:12px;letter-spacing:.08em;padding:5px 12px;border-radius:999px;margin-bottom:14px}
.fhc h1,.fhc h2{font-family:Anton,Impact,sans-serif;font-weight:400;line-height:1.05;margin:0 0 12px}
.fhc-hero h1{color:#fff;font-size:clamp(34px,5vw,54px)}
.fhc-hero p{max-width:66ch;font-size:16.5px;line-height:1.6;margin:0 0 10px}
.fhc-hero a{color:#D4FF3F}
.fhc h2.sec{font-size:30px;margin:28px 0 12px}
.fhc-grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(300px,1fr));gap:14px}
.fhc-card{border:1px solid #DDE2EC;border-radius:16px;padding:18px;background:#fff;display:flex;flex-direction:column}
.fhc-card h3{font-size:19px;margin:0 0 4px}
.fhc-card .ar{font-size:13px;color:#5A6378;margin:0 0 10px}
.fhc-tags{display:flex;flex-wrap:wrap;gap:6px;margin:0 0 10px}
.fhc-tags span{font-size:11.5px;font-weight:700;letter-spacing:.04em;background:#0A0F1C;color:#D4FF3F;border-radius:999px;padding:4px 10px}
.fhc-tags span.s{background:#F2F4F8;color:#3a4256}
.fhc-tags span.u{background:#EEF2FF;color:#1F5BFF}
.fhc-card .gr{font-size:14px;line-height:1.5;color:#3a4256;margin:0 0 12px;flex:1}
.fhc-links{display:flex;flex-wrap:wrap;gap:8px}
.fhc-links a{font-size:13.5px;font-weight:700;text-decoration:none;border-radius:10px;padding:9px 12px;background:#F2F4F8;color:#0A0F1C}
.fhc-links a.w{background:#0A0F1C;color:#D4FF3F}
.fhc-links a:hover{background:#1F5BFF;color:#fff}
.fhc-claim{background:#D4FF3F;border-radius:16px;padding:22px 24px;margin:30px 0}
.fhc-claim h2{font-size:28px}
.fhc-claim p{margin:0 0 10px;font-size:15.5px;line-height:1.6}
.fhc-claim a{color:#0A0F1C;font-weight:700}
.fhc-small{font-size:13px;color:#5A6378;line-height:1.6;margin:0 0 40px}
.fhc-areas{display:grid;grid-template-columns:repeat(auto-fill,minmax(230px,1fr));gap:10px;margin:0 0 10px}
.fhc-areas a{display:flex;justify-content:space-between;align-items:center;border:1px solid #DDE2EC;border-radius:12px;padding:14px 16px;text-decoration:none;color:#0A0F1C;font-weight:700;background:#fff}
.fhc-areas a span{font-size:12px;font-weight:700;background:#F2F4F8;border-radius:999px;padding:3px 9px;color:#3a4256}
.fhc-areas a:hover{border-color:#1F5BFF}
.fhc-soon{background:rgba(212,255,63,.12);border-left:3px solid #D4FF3F;padding:10px 14px;border-radius:8px;font-size:14.5px!important}
.fhc-kit{display:flex;flex-wrap:wrap;gap:20px 28px;align-items:center;justify-content:space-between;background:#D4FF3F;color:#0A0F1C;border-radius:18px;padding:30px 28px;margin:34px 0 22px}
.fhc-kit>div:first-child{flex:1 1 420px}
.fhc-kit .k{display:inline-block;background:#0A0F1C;color:#D4FF3F;font-weight:800;font-size:12px;letter-spacing:.1em;padding:5px 12px;border-radius:999px;margin-bottom:12px}
.fhc-kit h2{font-family:Anton,Impact,sans-serif;font-weight:400;font-size:clamp(28px,3.4vw,40px);line-height:1.05;margin:0 0 10px;text-transform:uppercase;color:#0A0F1C!important}
.fhc-kit p{margin:0;font-size:16px;line-height:1.55;max-width:60ch}
.fhc-kit-btns{display:flex;flex-wrap:wrap;gap:10px}
.fhc-kit-btns a{display:inline-block;font-weight:800;font-size:15px;padding:14px 22px;border-radius:999px;text-decoration:none!important;transition:transform .18s ease}
.fhc-kit-btns .b1{background:#0A0F1C;color:#D4FF3F!important}
.fhc-kit-btns .b2{border:2px solid #0A0F1C;color:#0A0F1C!important}
@media (hover:hover){.fhc-kit-btns a:hover{transform:scale(1.04)}}
</style>"""


def e(s):
    return html.escape(str(s or ""), quote=True)


def load_clubs():
    src = (ROOT / "site_pages" / "find-a-club.html").read_text()
    i = src.index("var C=") + len("var C=")
    clubs, _ = json.JSONDecoder().raw_decode(src[i:])
    return clubs


def area_of(c):
    return MERGE.get(c.get("c") or "", c.get("c") or "")


def slug_for(area):
    s = re.sub(r"[^a-z0-9]+", "-", area.lower()).strip("-")
    return "hockey-clubs-in-" + s


def card(c):
    h = [f'<div class="fhc-card"><h3>{e(c["n"])}</h3>',
         f'<div class="ar">{e(c.get("t")) + " &middot; " if c.get("t") else ""}{e(c.get("c"))}</div><div class="fhc-tags">']
    for x in c.get("l") or []:
        h.append(f"<span>{e(x)}</span>")
    s = c.get("s")
    if s:
        h.append('<span class="s">' + {"MW": "MEN &amp; WOMEN", "M": "MEN", "W": "WOMEN"}.get(s, "") + "</span>")
    if c.get("u"):
        h.append('<span class="u">UNIVERSITY CLUB</span>')
    pitch = e(c["g"]) if c.get("g") else ("see the club's website" if c.get("w") else "not listed yet")
    h.append(f'</div><div class="gr"><b>Home pitch:</b> {pitch}</div><div class="fhc-links">')
    if c.get("w"):
        h.append(f'<a class="w" href="{e(c["w"])}" target="_blank" rel="noopener">Website</a>')
    if c.get("ig"):
        h.append(f'<a href="https://www.instagram.com/{e(c["ig"])}/" target="_blank" rel="noopener">Instagram</a>')
    if c.get("e"):
        h.append(f'<a href="mailto:{e(c["e"])}">Email the club</a>')
    if not c.get("w") and not c.get("e") and not c.get("f"):
        q = urllib.parse.quote(f'{c["n"]} hockey club {c.get("t") or c.get("c")}')
        h.append(f'<a href="https://www.google.com/search?q={q}" target="_blank" rel="noopener">Find this club online</a>')
    elif c.get("f"):
        h.append(f'<a href="{e(c["f"])}" target="_blank" rel="noopener">Contact the club</a>')
    h.append("</div></div>")
    return "".join(h)


def name_list(names):
    names = list(names)
    if len(names) <= 1:
        return "".join(names)
    return ", ".join(names[:-1]) + " and " + names[-1]


def intro(area, clubs):
    n = len(clubs)
    where = "in " + area
    towns = [t for t, _ in Counter(c.get("t") for c in clubs if c.get("t") and c.get("t") != area).most_common(6)]
    p1 = (f"There are {n} hockey clubs {where} on Field Hockey Insider"
          + (f", in places including {name_list(towns)}" if towns else "") + ".")
    top = [c for c in clubs if c.get("l")]
    if top:
        bits = []
        for c in sorted(top, key=lambda c: min(LEAGUE_ORDER.index(x) if x in LEAGUE_ORDER else 9 for x in c["l"]))[:4]:
            bits.append(f'{c["n"]} ({" and ".join(c["l"])})')
        if len(top) == 1:
            p2 = (f"One of them, {bits[0]}, has a first team in the England Hockey League system. "
                  "The rest play in their regional leagues, which is often the best place to start.")
        else:
          p2 = (f"{len(top)} of them have a first team in the England Hockey League or its Conferences, including "
              f"{name_list(bits)}. The rest play in their regional leagues, which is often the best place to start."
              if area not in COUNTRY else
              f"{len(top)} of them also have a team in the England Hockey League system, including {name_list(bits)}.")
    elif area in COUNTRY:
        p2 = f"These clubs play in {area}'s national and regional leagues, and most welcome new and returning players."
    else:
        p2 = "These clubs play in their regional leagues, and most welcome new and returning players of all ages and abilities."
    p3 = ("Every club below has its home pitch and the quickest way to get in touch, whether that's the website, "
          "social media or the club inbox. Many clubs run junior, adult and back-to-hockey sessions, so it's worth "
          "asking about all three.")
    return [p1, p2, p3]


def page_html(area, clubs, all_areas):
    clubs = sorted(clubs, key=lambda c: re.sub(r"^the\s+", "", c["n"], flags=re.I).lower())
    ps = intro(area, clubs)
    out = [CSS, '<div class="fhc"><section class="fhc-hero"><span class="k">FIND A CLUB</span>',
           f"<h1>Hockey clubs in {e(area)}</h1>"]
    out += [f"<p>{e(p)}</p>" for p in ps]
    out.append(f'<p><a href="{SITE}/find-a-club/">Search all 700+ UK clubs &rarr;</a></p>')
    if area in ("Scotland", "Wales"):
        out.append(f'<p class="fhc-soon"><b>Still growing:</b> we\'ve asked {"Scottish Hockey" if area == "Scotland" else "Hockey Wales"} '
                   "for their full club list. Until then we're adding clubs ourselves, starting with the national leagues and cups.</p>")
    out.append("</section>")
    out.append(f'<h2 class="sec">All {len(clubs)} clubs, A to Z</h2><div class="fhc-grid">')
    out += [card(c) for c in clubs]
    out.append("</div>")
    out.append('<div class="fhc-kit"><div><span class="k">NEXT STEP</span><h2>Found your club? Now get the kit</h2>'
               '<p>Sticks, shin pads, gloves, balls and keeper gear: every UK hockey brand and shop in one place. '
               'New to hockey? Our stick guide explains what to look for before you buy.</p></div>'
               f'<div class="fhc-kit-btns"><a class="b1" href="{SITE}/directory/">Browse kit &amp; shops &rarr;</a>'
               f'<a class="b2" href="{SITE}/hockey-stick-bow-explained/">How to pick a stick</a></div></div>')
    out.append('<div class="fhc-claim"><h2>Is your club missing, or are the details wrong?</h2>'
               "<p>Run a club? Send us your website, socials, home pitch and the best inbox for new players, "
               "and we'll add or update your listing for free.</p>"
               f'<p><a href="{SITE}/contact/">Add or update your club &rarr;</a></p></div>')
    others = [a for a in all_areas if a != area]
    out.append('<h2 class="sec">Clubs in other areas</h2><div class="fhc-areas">')
    out += [f'<a href="{SITE}/{slug_for(a)}/">{e(a)}<span>{n}</span></a>' for a, n in others]
    out.append("</div>")
    out.append('<p class="fhc-small">Details come from England Hockey\'s club pages, each club\'s own website and other '
               "public listings, and were checked in December 2026. League tags show where each club's men's and "
               "women's first teams play in 2026-27. We only list club-level contacts, never volunteers' personal details.</p></div>")
    return "\n".join(out)


def index_html(all_areas, total):
    out = [CSS, '<div class="fhc"><section class="fhc-hero"><span class="k">FIND A CLUB</span>',
           "<h1>Hockey clubs by county</h1>",
           f"<p>Pick your county or country to see every hockey club near you, with home pitches and the quickest way "
           f"to get in touch. {total} clubs across England, Scotland, Wales and Northern Ireland.</p>",
           f'<p><a href="{SITE}/find-a-club/">Or search by club name, town or postcode &rarr;</a></p></section>',
           '<div class="fhc-areas">']
    out += [f'<a href="{SITE}/{slug_for(a)}/">{e(a)}<span>{n}</span></a>' for a, n in all_areas]
    out.append("</div>")
    out.append('<div class="fhc-claim"><h2>Is your club missing?</h2><p>We add clubs every week. Send us your '
               f'details and we\'ll list your club for free.</p><p><a href="{SITE}/contact/">Add your club &rarr;</a></p></div></div>')
    return "\n".join(out)


def build():
    clubs = load_clubs()
    groups = OrderedDict()
    for c in clubs:
        a = area_of(c)
        if a:
            groups.setdefault(a, []).append(c)
    keep = {a: cs for a, cs in groups.items() if len(cs) >= MIN_CLUBS}
    all_areas = sorted(((a, len(cs)) for a, cs in keep.items()), key=lambda x: x[0])
    pages = [{"slug": "hockey-clubs-by-county", "title": "Hockey clubs by county",
              "html": index_html(all_areas, len(clubs))}]
    for a, _n in all_areas:
        pages.append({"slug": slug_for(a), "title": f"Hockey clubs in {a}", "html": page_html(a, keep[a], all_areas)})
    return pages


def sync(pages):
    import site_pages as sp  # same login, wrapping and lookups as the other site pages
    api, s = sp._api()
    for p in pages:
        body = {"title": p["title"], "content": sp.wrap(p["html"])}
        if PUBLISH:
            body["status"] = "publish"
        page = sp.find(api, s, p["slug"])
        if page is None:
            r = s.post(f"{api}/pages", json={"status": "draft", "slug": p["slug"], **body}, timeout=60)
            r.raise_for_status()
            print(f"Created ({r.json()['status']}): {p['title']} (page {r.json()['id']})")
        elif page["status"] == "draft" or (page["status"] == "publish" and LIVE_UPDATES):
            r = s.post(f"{api}/pages/{page['id']}", json=body, timeout=60)
            r.raise_for_status()
            print(f"Updated ({page['status']}): {p['title']} (page {page['id']})")
        else:
            print(f"Left alone ({page['status']}): {p['title']} (page {page['id']})")


if __name__ == "__main__":
    pages = build()
    if "--preview" in sys.argv:
        d = ROOT / "preview"
        d.mkdir(exist_ok=True)
        for p in pages:
            (d / f"{p['slug']}.html").write_text(p["html"])
        print(f"{len(pages)} pages written to preview/")
    else:
        sync(pages)
        print(f"{len(pages)} pages checked")
