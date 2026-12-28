import os, re, subprocess, requests
base = os.environ["WP_URL"].rstrip("/")
for slug in ("find-a-club", "practise-at-home", "uk-leagues-explained", "history-and-rules", "hockey-stick-bow-explained", "partner-with-fhi", "hello"):
    h = requests.get(f"{base}/{slug}/?nc=9", timeout=30).text
    scripts = re.findall(r"<script(?![^>]*src=)[^>]*>(.*?)</script>", h, re.S)
    body = h[h.find('class="fhc'):] if 'class="fhc' in h else h
    for i, js in enumerate(scripts):
        if len(js) < 200 or "wp-emoji" in js or "wpcf7" in js:
            continue
        open("/tmp/t.js", "w").write(js)
        r = subprocess.run(["node", "--check", "/tmp/t.js"], capture_output=True, text=True)
        if r.returncode:
            err = r.stderr.strip().splitlines()
            print(slug, "script", i, "len", len(js), "ERROR:", " | ".join(err[:4])[:600])
        else:
            print(slug, "script", i, "len", len(js), "ok")
