import os, re, requests
base = os.environ["WP_URL"].rstrip("/")
h = requests.get(base + "/?nc=3", timeout=30).text
for key in ("cgtMcBoFmVs", "Epic shootout", "GB highlights", "GB Highlights"):
    i = h.find(key)
    print("==", key, i)
i = h.find("cgtMcBoFmVs")
if i == -1: i = h.find("Epic shootout")
j = h.rfind("<section", 0, i)
print(h[max(0, j-200):i+6000] if i != -1 else "none")
for m in re.finditer(r'<script[^>]+src="([^"]+)"', h):
    print("SRC", m.group(1)[:160])
