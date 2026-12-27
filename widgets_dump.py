import json, os, requests
base = os.environ["WP_URL"].rstrip("/") + "/wp-json/wp/v2"
s = requests.Session(); s.auth = (os.environ["WP_USER"], os.environ["WP_APP_PASSWORD"].replace(" ", ""))
for w in s.get(base + "/widgets", params={"context": "edit", "per_page": 100}, timeout=30).json():
    raw = (w.get("instance") or {}).get("raw") or {}
    print("=====", w["id"], w.get("sidebar"), json.dumps(raw.get("title")))
    print(raw.get("content", "")[:6000])
