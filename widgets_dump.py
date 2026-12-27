import os, re, requests
base = os.environ["WP_URL"].rstrip("/")
h = requests.get(base + "/?nc=2", timeout=30).text
i = h.find("GB HIGHLIGHTS")
print(h[max(0, i-1500):i+9000] if i != -1 else "public: not found")
s = requests.Session()
s.auth = (os.environ["WP_USER"], os.environ["WP_APP_PASSWORD"].replace(" ", ""))
api = base + "/wp-json/wp/v2"
for kind in ("pages", "blocks", "widgets"):
    try:
        r = s.get(f"{api}/{kind}", params={"context": "edit", "per_page": 100}, timeout=30)
        for it in r.json():
            raw = (it.get("content") or {}).get("raw", "") if kind != "widgets" else str((it.get("instance") or {}).get("raw", ""))
            if "GB HIGHLIGHTS" in raw or "cgtMcBoFmVs" in raw:
                print("FOUND in", kind, it.get("id"), (it.get("title") or {}).get("raw") if kind != "widgets" else it.get("id_base"), "len", len(raw))
    except Exception as e:
        print(kind, "err", type(e).__name__)
