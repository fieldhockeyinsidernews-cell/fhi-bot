"""Build the Match Centre data (docs/matches.json) for docs/matchcentre.html.

Sources, all merged:
  data/leagues.json      the league directory (name, region, official results link)
  data/results.json      results and fixtures added by FHI (e.g. submitted by clubs and checked)
  data/feeds/*.json      official feeds, once a governing body gives us access (same match format)
Match format: {"league": "<id>", "date": "YYYY-MM-DD", "time": "14:00", "home": "...", "away": "...",
               "hs": 2, "as": 1, "venue": "...", "source": "club" | "official"}   (no hs/as = fixture)
League tables are worked out from results: 3 points for a win, 1 for a draw.

  python matches.py                                   rebuild docs/matches.json
  python matches.py add <league> <date> <home> <hs> <as> <away> [venue]   add a checked result
"""
import datetime as dt
import json
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parent
DATA = ROOT / "data"
OUT = ROOT / "docs" / "matches.json"


def _load(p, default):
    return json.loads(p.read_text()) if p.exists() else default


def _key(m):
    return (m["league"], m["date"], m["home"].strip().lower(), m["away"].strip().lower())


def tables(matches):
    out = {}
    for m in matches:
        if m.get("hs") is None or m.get("as") is None:
            continue
        t = out.setdefault(m["league"], {})
        for team, gf, ga in ((m["home"], m["hs"], m["as"]), (m["away"], m["as"], m["hs"])):
            r = t.setdefault(team, {"team": team, "p": 0, "w": 0, "d": 0, "l": 0, "gf": 0, "ga": 0})
            r["p"] += 1; r["gf"] += gf; r["ga"] += ga
            r["w" if gf > ga else "d" if gf == ga else "l"] += 1
    res = {}
    for lg, t in out.items():
        rows = []
        for r in t.values():
            r["gd"] = r["gf"] - r["ga"]
            r["pts"] = 3 * r["w"] + r["d"]
            rows.append(r)
        rows.sort(key=lambda r: (-r["pts"], -r["gd"], -r["gf"], r["team"].lower()))
        res[lg] = rows
    return res


def build():
    leagues = _load(DATA / "leagues.json", [])
    merged = {}
    for f in sorted((DATA / "feeds").glob("*.json")) if (DATA / "feeds").exists() else []:
        for m in _load(f, []):
            merged[_key(m)] = dict(m, source=m.get("source", "official"))
    for m in _load(DATA / "results.json", []):        # FHI's own checked entries win
        merged[_key(m)] = dict(m, source=m.get("source", "club"))
    matches = sorted(merged.values(), key=lambda m: (m["date"], m.get("time") or ""))
    known = {l["id"] for l in leagues}
    unknown = sorted({m["league"] for m in matches} - known)
    if unknown:
        print("Warning: results for unknown leagues:", unknown)
    data = {"leagues": leagues, "matches": matches, "tables": tables(matches)}
    old = _load(OUT, {})
    if {k: v for k, v in old.items() if k != "updated"} == data:
        print("Match Centre: no changes")
        return
    data = {"updated": dt.datetime.now(dt.timezone.utc).isoformat(timespec="minutes"), **data}
    OUT.write_text(json.dumps(data, ensure_ascii=False, separators=(",", ":")))
    print(f"Match Centre: {len(leagues)} leagues, {len(matches)} matches, {len(data['tables'])} tables")


def add(league, date, home, hs, as_, away, venue=""):
    dt.date.fromisoformat(date)
    leagues = {l["id"] for l in _load(DATA / "leagues.json", [])}
    if league not in leagues:
        sys.exit(f"Unknown league '{league}'. Use one of: {', '.join(sorted(leagues))}")
    rows = _load(DATA / "results.json", [])
    m = {"league": league, "date": date, "home": home.strip(), "away": away.strip(), "hs": int(hs), "as": int(as_), "source": "club"}
    if venue:
        m["venue"] = venue.strip()
    rows = [r for r in rows if _key(r) != _key(m)] + [m]
    (DATA / "results.json").write_text(json.dumps(rows, ensure_ascii=False, indent=1) + "\n")
    print("Added:", m)


if __name__ == "__main__":
    if sys.argv[1:2] == ["add"]:
        add(*sys.argv[2:])
    build()
