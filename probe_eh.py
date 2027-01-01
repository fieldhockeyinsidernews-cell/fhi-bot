import re
from concurrent.futures import ThreadPoolExecutor
from playwright.sync_api import sync_playwright
B="https://www.englandhockey.co.uk/competitions/2026-2027-4733302-eh-adult-ehl-open---mens-group-4733802-open---mens-premier-division/fixtures?season=1c16ec84-137f-4ecf-b3c6-8d2748abc595&competition-group=fbd38748-00e7-43e4-957b-da84a9857995&competition=&match-day=2026-11-29"
with sync_playwright() as p:
    b=p.chromium.launch(); pg=b.new_page(viewport={"width":1280,"height":1400})
    pg.on("response",lambda r:r.request.resource_type in("xhr","fetch") and "google" not in r.url and print("#####",r.status,r.request.method,r.url[:200]))
    pg.goto(B,wait_until="domcontentloaded"); pg.wait_for_timeout(6000)
    h=pg.evaluate("()=>{const t=[...document.querySelectorAll('main *')].filter(x=>x.children.length==0&&/Premier Division$/.test(x.textContent.trim())&&x.tagName!='OPTION').pop();let e=t;for(let i=0;i<5&&e.parentElement.tagName!='MAIN';i++)e=e.parentElement;const c=e.cloneNode(true);c.querySelectorAll('svg,script,select').forEach(x=>x.remove());return c.outerHTML}")
    print("##### HTML",len(h)); print(re.sub(r'data-url-key="[^"]*"|\s+',' ',h)[:5000])
    t=pg.inner_text("main"); print("##### TEXT",t[t.rfind("APR"):][:1800])
    pg.close()
    for a in ("east","london","midlands","northwest","southcentral","southeast","west","yne"):
        pg=b.new_page(); pg.goto(f"https://{a}.englandhockey.co.uk/competitions",wait_until="domcontentloaded")
        try: pg.wait_for_selector("a[href*='/competitions/2026']",timeout=6000)
        except Exception: pass
        pg.wait_for_timeout(1500)
        x=pg.evaluate("()=>[...document.querySelectorAll('.c-card[data-url]')].map(c=>[c.querySelector('h3')?.innerText,(c.dataset.url.match(/competitiongroups\\/([^/]+)/)||[])[1],c.querySelectorAll('li a').length,c.querySelector('li a')?.href])")
        print("##### AREA",a,pg.url); [print(i) for i in x]; pg.close()
    b.close()
