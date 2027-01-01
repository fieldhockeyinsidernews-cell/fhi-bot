import json
from playwright.sync_api import sync_playwright
B="https://www.englandhockey.co.uk/competitions/2026-2027-4733302-eh-adult-ehl-open---mens-group-4733802-open---mens-premier-division"
def shape(x,d=0):
    if isinstance(x,dict): return {k:shape(v,d+1) for k,v in x.items()}
    if isinstance(x,list): return [len(x)]+([shape(x[0],d+1)] if x else [])
    return x if not isinstance(x,str) else x[:90]
with sync_playwright() as p:
    b=p.chromium.launch()
    for s in ("/table","/fixtures"):
        pg=b.new_page(viewport={"width":1280,"height":1400}); got=[]
        pg.on("response",lambda r:"ehdwapi" in r.url and got.append(r))
        pg.goto(B+s,wait_until="domcontentloaded"); pg.wait_for_timeout(7000)
        print("=====",s)
        for r in got:
            try: j=r.json()
            except Exception as e: print(r.status,r.url,"ERR"); continue
            print("XHR",r.request.method,r.url); print(json.dumps(shape(j))[:3500])
        print("TEXT",pg.inner_text("main")[:2500])
        pg.close()
    b.close()
