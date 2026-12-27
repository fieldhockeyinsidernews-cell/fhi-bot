import os, requests
base = os.environ["WP_URL"].rstrip("/")
h = requests.get(base + "/?nc=1", timeout=30).text
i = h.find("No paywall, no subscriptions.</strong>")
print(h[max(0, i-1200):i+500] if i != -1 else "not found")
