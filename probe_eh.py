import json,collections
from playwright.sync_api import sync_playwright
U="https://www.englandhockey.co.uk/competitions/2026-2027-4733302-eh-adult-ehl-open---mens-group-4733802-open---mens-premier-division/fixtures?season=1c16ec84-137f-4ecf-b3c6-8d2748abc595&competition-group=fbd38748-00e7-43e4-957b-da84a9857995&competition=&match-day=2026-11-29"
def find(x):
    if isinstance(x,dict):
        if "homeTeamName" in x or any("home" in k.lower() for k in x): yield x
        else:
            for v in x.values(): yield from find(v)
    elif isinstance(x,list):
        for v in x: yield from find(v)
with sync_playwright() as p:
    b=p.chromium.launch(channel="chrome"); pg=b.new_page(viewport={"width":1280,"height":1400})
    with pg.expect_response(lambda r:"/matchdays/2026-11-29" in r.url) as r: pg.goto(U,wait_until="domcontentloaded")
    j=r.value.json(); ms=list(find(j)); print("#####",len(ms),list(j)[:20])
    def red(m): return {k:("<hidden>" if any(w in k.lower() for w in("umpire","official","player","scorer","person")) else (v if not isinstance(v,(dict,list)) else (list(v) if isinstance(v,dict) else ["list",len(v)]+([list(v[0])] if v and isinstance(v[0],dict) else [])))) for k,v in m.items()}
    print(json.dumps(red(ms[0]),indent=0)[:5000])
    for d in ("2026-11-28","2027-02-06"):
        with pg.expect_response(lambda r:"/matchdays/"+d in r.url,timeout=15000) as r: pg.evaluate("d=>document.getElementById(d).click()",d)
        ms2=list(find(r.value.json())); print("#####",d,len(ms2)); print(json.dumps(red(ms2[0]))[:2500])
    for k in ms[0]:
        v=[m.get(k) for m in ms+ms2]
        if all(not isinstance(x,(dict,list)) for x in v):
            c=collections.Counter(v)
            if len(c)<8 and not any(w in k.lower() for w in("umpire","official","player")): print("#####",k,dict(c))
    b.close()
