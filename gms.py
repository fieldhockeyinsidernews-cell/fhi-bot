"""Collect adult league fixtures, results and tables from England Hockey's public league pages for the Match Centre.

It opens the same pages any visitor sees, in an ordinary browser, one at a time, and keeps what the page loads:
date, time, teams, score, venue and league table. No player, umpire or official details are kept, and junior
leagues are not collected. England Hockey (GMS Support, 31 Dec 2026) said they don't stop anyone collating
this data, but don't formally approve it either. The Match Centre credits them and links back.

  python gms.py            match days from 10 days ago to 21 days ahead, plus every table
  python gms.py full       every match day this season, plus every table
  python gms.py full ehl-men west-women      only these groups

Writes docs/mc/<group>.json (one file per group) and docs/mc/index.json (leagues and team names, for search).
League pages are found afresh on every run, so a new season needs no changes here.
"""
import collections
import datetime as dt
import json
import pathlib
import re
import sys
import time

from playwright.sync_api import sync_playwright

ROOT = pathlib.Path(__file__).resolve().parent
OUT = ROOT / "docs" / "mc"
EH = "https://www.englandhockey.co.uk/competitions-and-events/"
AREAS = {"east": "East", "london": "London", "midlands": "Midlands", "northwest": "North West",
         "southcentral": "South Central", "southeast": "South East", "west": "West",
         "yne": "Yorkshire & North East"}
NATIONAL = "National (England & Wales)"
GROUPS = [("ehl-men", NATIONAL, "men", EH + "open-men-s-hockey-league"),
          ("ehl-women", NATIONAL, "women", EH + "womens-hockey-league")]
for _k, _n in AREAS.items():
    for _s in ("men", "women"):
        GROUPS.append((f"{_k}-{_s}", _n, _s, f"https://{_k}.englandhockey.co.uk/competitions"))
SKIP = re.compile(r"master|boys|girls|junior|mixed|u1\d|championship", re.I)
WANT = {"men": re.compile(r"open\s*/\s*men", re.I), "women": re.compile(r"women", re.I)}
PAUSE = 0.8      # seconds between match days, to go easy on their server


def find_entry(page, sex, url):
    """The first division's page for a group, from the area's own list of leagues."""
    page.goto(url, wait_until="domcontentloaded")
    page.wait_for_selector(".c-card[data-url] h3", state="attached", timeout=20000)
    for card in page.locator(".c-card[data-url]").all():
        title = card.locator("h3").first.text_content().strip()
        if SKIP.search(title) or not WANT[sex].search(title):
            continue
        card.scroll_into_view_if_needed()
        link = card.locator("li a[href*='/competitions/']").first
        link.wait_for(state="attached", timeout=20000)
        return link.evaluate("a => a.href")
    raise RuntimeError(f"no {sex} league list on {url}")


def collect(page, entry, full):
    """(tables, {date: match day data}, every match day's date) for one group."""
    today = dt.date.today()
    with page.expect_response(lambda r: r.url.endswith("/tables") and r.ok, timeout=40000) as got:
        page.goto(entry + "/table", wait_until="domcontentloaded")
    tables = got.value.json()
    if tables.get("hasMoreData"):
        raise RuntimeError("more tables than one page holds")
    with page.expect_response(lambda r: r.url.endswith("/matchdays") and r.ok, timeout=40000):
        page.goto(entry + "/fixtures", wait_until="domcontentloaded")
    days = {}
    page.on("response", lambda r: (m := re.search(r"/competitiongroups/.*/matchdays/(\d{4}-\d\d-\d\d)$", r.url))
            and r.ok and days.__setitem__(m.group(1), r))
    page.wait_for_function("[...document.querySelectorAll('select[name=competition]')].pop()?.options.length > 1", timeout=20000)
    page.locator("select[name=competition]:visible").first.select_option(value="")
    with page.expect_response(lambda r: re.search(r"/competitiongroups/.*/matchdays$", r.url) and r.ok, timeout=40000) as got:
        page.locator("main button:visible", has_text="Apply").first.click()
    dates = [d["matchDay"][:10] for d in got.value.json()["matchDays"]]
    page.wait_for_selector("button.js-fixture-date", state="attached", timeout=20000)
    page.wait_for_timeout(1500)
    wanted = [d for d in dates if full or -10 <= (dt.date.fromisoformat(d) - today).days <= 21]
    out = {}
    for d in wanted:
        for attempt in range(3):
            if d not in days:
                page.evaluate("d => document.getElementById(d).click()", d)
                end = time.time() + 15
                while d not in days and time.time() < end:
                    page.wait_for_timeout(150)
            try:
                out[d] = days[d].json()
                break
            except Exception as e:      # noqa: BLE001  one slow match day shouldn't lose the rest
                days.pop(d, None)
                print(f"  {d}: try {attempt + 1} failed ({type(e).__name__})")
                page.wait_for_timeout(3000)
        else:
            raise RuntimeError(f"could not read match day {d}")
        page.wait_for_timeout(int(PAUSE * 1000))
    return tables["data"], out, dates


def tidy(s):
    return re.sub(r"\s+", " ", s or "").strip()


def match(f):
    h, a = f["homeTeam"] or {}, f["awayTeam"] or {}
    m = {"id": f["sourceId"], "c": f["competitionId"], "d": f["fixtureDate"][:10], "t": f.get("fixtureTime") or "",
         "h": tidy(h.get("teamName")), "a": tidy(a.get("teamName")), "hc": tidy(h.get("clubName")), "ac": tidy(a.get("clubName"))}
    if f.get("venue"):
        m["v"] = tidy(f["venue"])
    status = tidy(f.get("statusDescription") or f.get("statusCode"))      # "Postponed" also arrives as a 0-0 "result"
    if status in ("Result", "Walkover"):       # a walkover goes down as 5-0 and counts in the table
        m["hs"], m["as"] = f["homeTeamScoreAsInt"], f["awayTeamScoreAsInt"]
        if f.get("homeTeamShootoutScore") or f.get("awayTeamShootoutScore"):
            m["so"] = [f["homeTeamShootoutScore"], f["awayTeamShootoutScore"]]
    if status not in ("Result", "Active"):
        m["st"] = status
    return m


def save(key, region, sex, entry, tables, days, dates, seen):
    path = OUT / f"{key}.json"
    old = json.loads(path.read_text()) if path.exists() else {}
    base = entry.split("/competitions/")[0] + "/competitions/"
    comps = [{"id": c["id"], "name": tidy(c["name"]), "url": base + c["entityUrlSlug"]} for c in tables]
    season = tables[0]["seasonId"]
    keep = {}
    if old.get("season") == season:                       # match days not fetched this time stay as they were
        keep = {m["id"]: m for m in old["matches"] if m["d"] not in days and m["d"] in set(dates)}
    for day in days.values():
        for comp in day:
            for f in comp["fixtures"]:
                seen[(f.get("statusCode"), f.get("statusDescription"), bool(f.get("isResult")), str(f.get("walkover"))[:20])] += 1
                if f.get("isBye") or not f.get("homeTeam") or not f.get("awayTeam"):
                    continue
                m = match(f)
                keep[m["id"]] = m
    matches = sorted(keep.values(), key=lambda m: (m["d"], m["t"], m["c"], m["h"]))
    tabs = {c["id"]: [[tidy(r["teamName"]), r["gamesPlayed"], r["gamesWon"], r["gamesDrawn"], r["gamesLost"], r["goalsFor"],
                       r["goalsAgainst"], r["goalsDifference"], r["totalPoints"], r.get("pointsAdjustmentTotal") or 0]
                      for r in c["table"]] for c in tables if c.get("table")}
    if old.get("season") == season and len(matches) < 0.8 * len(old["matches"]):
        raise RuntimeError(f"only {len(matches)} matches, had {len(old['matches'])}: kept the old file")
    data = {"key": key, "region": region, "sex": sex, "season": season, "comps": comps, "matches": matches, "tables": tabs}
    if {k: v for k, v in old.items() if k != "updated"} != data:
        data["updated"] = dt.datetime.now(dt.timezone.utc).isoformat(timespec="minutes")
        path.write_text(json.dumps(data, ensure_ascii=False, separators=(",", ":")))
    print(f"{key}: {len(comps)} leagues, {len(matches)} matches, {sum('hs' in m for m in matches)} scores, {len(tabs)} tables")


def index():
    groups = []
    for key, *_ in GROUPS:
        p = OUT / f"{key}.json"
        if not p.exists():
            continue
        g = json.loads(p.read_text())
        teams = {x for m in g["matches"] for x in (m["h"], m["a"], m["hc"], m["ac"]) if x}
        groups.append({"key": key, "region": g["region"], "sex": g["sex"], "updated": g["updated"],
                       "comps": [[c["name"], c["url"]] for c in g["comps"]], "teams": sorted(teams)})
    new = json.dumps({"groups": groups}, ensure_ascii=False, separators=(",", ":"))
    p = OUT / "index.json"
    if not p.exists() or p.read_text() != new:
        p.write_text(new)


def main(args):
    full, only = "full" in args, [a for a in args if a != "full"]
    OUT.mkdir(parents=True, exist_ok=True)
    seen, failed = collections.Counter(), []
    with sync_playwright() as p:
        browser = p.chromium.launch(channel="chrome")
        for key, region, sex, url in GROUPS:
            if only and key not in only:
                continue
            for attempt in (1, 2):
                page = browser.new_page(viewport={"width": 1280, "height": 1400}, locale="en-GB", timezone_id="Europe/London")
                try:
                    entry = find_entry(page, sex, url)
                    # a group we've never collected needs the whole season
                    tables, days, dates = collect(page, entry, full or not (OUT / f"{key}.json").exists())
                    save(key, region, sex, entry, tables, days, dates, seen)
                    break
                except Exception as e:      # noqa: BLE001  one group failing shouldn't stop the others
                    print(f"{key}: attempt {attempt} failed: {type(e).__name__}: {str(e)[:300]}")
                    if attempt == 2:
                        failed.append(key)
                finally:
                    page.close()
        browser.close()
    index()
    for k, n in seen.most_common():
        print("status", k, n)
    if failed:
        sys.exit(f"Could not update: {', '.join(failed)} (their last good data is still showing)")


if __name__ == "__main__":
    main(sys.argv[1:])
