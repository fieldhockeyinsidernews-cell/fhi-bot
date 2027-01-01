import re,sys
from playwright.sync_api import sync_playwright
B="https://www.englandhockey.co.uk/competitions/2026-2027-4733302-eh-adult-ehl-open---mens-group-4733802-open---mens-premier-division"
with sync_playwright() as p:
    b=p.chromium.launch(); pg=b.new_page(viewport={"width":1280,"height":1400})
    pg.on("response",lambda r:"ehdw" in r.url and print("XHR",r.status,r.url,len(r.body() if r.ok else b"")))
    for s in ("/table","/fixtures"):
        pg.goto(B+s,wait_until="networkidle"); pg.wait_for_timeout(2500)
        print("=====",s); print(pg.inner_text("main")[:5000])
        h=pg.evaluate("()=>{const m=document.querySelector('main').cloneNode(true);m.querySelectorAll('script,svg,picture,style,option,.c-modal').forEach(x=>x.remove());return m.innerHTML}")
        h=re.sub(r'data-url-key="[^"]*"','',h); h=re.sub(r"\s+"," ",h)
        i=h.find("js-filters-form"); print("-----HTML"); print(h[i:i+9000])
    b.close()
