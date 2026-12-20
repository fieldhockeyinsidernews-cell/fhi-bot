"""Publish a carousel to Instagram with the Instagram API (Instagram Login).

Needs IG_USER_ID and IG_ACCESS_TOKEN. Images must be public JPEG URLs.
Docs: https://developers.facebook.com/docs/instagram-platform/content-publishing
"""
import os
import time

import requests

API = f"https://graph.instagram.com/{os.environ.get('IG_API_VERSION', 'v27.0')}"


def _post(path, **params):
    params["access_token"] = os.environ["IG_ACCESS_TOKEN"]
    r = requests.post(f"{API}/{path}", data=params, timeout=60)
    if not r.ok:
        raise RuntimeError(f"Instagram API error on {path}: {r.status_code} {r.text}")
    return r.json()


def _wait_ready(container_id, tries=30):
    for _ in range(tries):
        r = requests.get(f"{API}/{container_id}",
                         params={"fields": "status_code", "access_token": os.environ["IG_ACCESS_TOKEN"]}, timeout=30)
        status = r.json().get("status_code")
        if status == "FINISHED":
            return
        if status in ("ERROR", "EXPIRED"):
            raise RuntimeError(f"Container {container_id} failed: {r.text}")
        time.sleep(5)
    raise RuntimeError(f"Container {container_id} not ready in time")


def wait_until_public(urls, timeout=600):
    """GitHub Pages can take a minute or two to serve newly pushed files."""
    deadline = time.time() + timeout
    for u in urls:
        while True:
            try:
                r = requests.head(u, timeout=20)
                if r.ok and "image/jpeg" in r.headers.get("content-type", ""):
                    break
            except requests.RequestException:
                pass
            if time.time() > deadline:
                raise RuntimeError(f"Image never became public: {u}")
            time.sleep(10)


def publish_carousel(image_urls, caption):
    ig = os.environ["IG_USER_ID"]
    children = []
    for url in image_urls:  # 2-10 items
        c = _post(f"{ig}/media", image_url=url, is_carousel_item="true")
        children.append(c["id"])
    for c in children:
        _wait_ready(c)
    carousel = _post(f"{ig}/media", media_type="CAROUSEL", children=",".join(children), caption=caption)
    _wait_ready(carousel["id"])
    post = _post(f"{ig}/media_publish", creation_id=carousel["id"])
    return post["id"]


def refresh_token():
    """Long-lived tokens last 60 days; refreshing returns a new 60-day token."""
    r = requests.get("https://graph.instagram.com/refresh_access_token",
                     params={"grant_type": "ig_refresh_token", "access_token": os.environ["IG_ACCESS_TOKEN"]},
                     timeout=30)
    r.raise_for_status()
    return r.json()["access_token"]


if __name__ == "__main__":
    import sys
    if sys.argv[1:] == ["refresh"]:
        print(refresh_token())
