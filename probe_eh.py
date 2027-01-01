import json
from playwright.sync_api import sync_playwright
B="https://www.englandhockey.co.uk/competitions/2026-2027-4733302-eh-adult-ehl-open---mens-group-4733802-open---mens-premier-division"
with sync_playwright() as p:
    b=p.chromium.launch(); pg=b.new_page(viewport={"width":1280,"height":1400}); got=[]
    pg.on("response",lambda r:"ehdwapi" in r.url and got.append(r))
    def dump(t,n=5000):
        print("#####",t,pg.url)
        for r in got:
            u=r.url.split("/api/")[1]
            try: body=r.text()
            except Exception: body="ERR"
            print("XHR",r.status,len(body),u); 
            if any(k in u for k in("match","fixture")): print("   ",body[:2600])
        got.clear(); print("TEXT",pg.inner_text("main")[600:600+n])
    pg.goto(B+"/fixtures",wait_until="domcontentloaded"); pg.wait_for_timeout(6000); dump("premier",300)
    print("OPTS",pg.evaluate("()=>[...document.querySelectorAll('select')].map(s=>[s.name,s.offsetParent!==null,[...s.options].slice(0,3).map(o=>[o.text,o.value])])"))
    pg.evaluate("()=>{const c=document.querySelector('.c-cookie,[class*=cookie]');c&&c.remove()}")
    print("DAYS",pg.evaluate("()=>{const e=[...document.querySelectorAll('main *')].filter(x=>/^SEPT?$|26 SEPT?/i.test(x.textContent.trim()));return e.slice(0,2).map(x=>x.parentElement.parentElement.outerHTML.slice(0,1200))}"))
    s=pg.locator("select[name=competition]:visible"); 
    print("n",s.count()); s.first.select_option(label="All Competitions")
    pg.locator("main button:visible",has_text="Apply").first.click(); pg.wait_for_timeout(6000); dump("all",3000)
    b.close()
