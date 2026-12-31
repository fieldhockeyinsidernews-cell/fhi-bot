"""Publish a carousel to Instagram with the Instagram API (Instagram Login).

Needs IG_USER_ID and IG_ACCESS_TOKEN. Images must be public JPEG URLs.
Docs: https://developers.facebook.com/docs/instagram-platform/content-publishing

Works with both token types Meta issues:
- Instagram Login tokens (start "IG...")  -> graph.instagram.com
- Unified / Facebook Login tokens ("EAA...") -> graph.facebook.com
"""
import json
import os
import time

import requests

VERSION = os.environ.get("IG_API_VERSION") or "v26.0"


def _host():
    tok = os.environ["IG_ACCESS_TOKEN"].strip()
    return "graph.facebook.com" if tok.startswith("EAA") else "graph.instagram.com"


def _api():
    return f"https://{_host()}/{VERSION}"


def _post(path, **params):
    params["access_token"] = os.environ["IG_ACCESS_TOKEN"]
    r = requests.post(f"{_api()}/{path}", data=params, timeout=60)
    if not r.ok:
        raise RuntimeError(f"Instagram API error on {path}: {r.status_code} {r.text}")
    return r.json()


def _wait_ready(container_id, tries=30):  # 30 x 5s; videos get longer
    for _ in range(tries):
        r = requests.get(f"{_api()}/{container_id}",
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
                ctype = r.headers.get("content-type", "")
                if r.ok and ("image/jpeg" in ctype or "video/mp4" in ctype):
                    break
            except requests.RequestException:
                pass
            if time.time() > deadline:
                raise RuntimeError(f"Image never became public: {u}")
            time.sleep(10)


def publish_carousel(image_urls, caption, slide_tags=None):
    """slide_tags: {slide index: [handles]} to tag people on those slides (bottom of the image)."""
    ig = os.environ["IG_USER_ID"]
    children = []
    for i, url in enumerate(image_urls):  # 2-10 items
        tags = (slide_tags or {}).get(i) or []
        c = None
        if tags:
            spots = [{"username": h, "x": round(0.2 + 0.6 * k / max(1, len(tags) - 1), 2) if len(tags) > 1 else 0.5,
                      "y": 0.88} for k, h in enumerate(tags[:5])]
            try:
                c = _post(f"{ig}/media", image_url=url, is_carousel_item="true", user_tags=json.dumps(spots))
            except RuntimeError as e:  # a tag Instagram won't accept must never stop the post
                print("Slide tags not accepted, posting this slide without them:", e)
        if c is None:
            c = _post(f"{ig}/media", image_url=url, is_carousel_item="true")
        children.append(c["id"])
    for c in children:
        _wait_ready(c)
    carousel = _post(f"{ig}/media", media_type="CAROUSEL", children=",".join(children), caption=caption)
    _wait_ready(carousel["id"])
    post = _post(f"{ig}/media_publish", creation_id=carousel["id"])
    return post["id"]


def publish_reel(video_url, caption):
    """Post a Reel to the Reels tab only: the carousel already covers the main grid. Videos take a minute or two to process."""
    ig = os.environ["IG_USER_ID"]
    c = _post(f"{ig}/media", media_type="REELS", video_url=video_url, caption=caption, share_to_feed="false")
    _wait_ready(c["id"], tries=72)
    return _post(f"{ig}/media_publish", creation_id=c["id"])["id"]


def refresh_token():
    """Instagram Login tokens last 60 days; refreshing returns a new 60-day token.
    System-user tokens (EAA...) never expire, so there is nothing to refresh: returns ""."""
    if _host() == "graph.facebook.com":
        return ""
    r = requests.get("https://graph.instagram.com/refresh_access_token",
                     params={"grant_type": "ig_refresh_token", "access_token": os.environ["IG_ACCESS_TOKEN"]},
                     timeout=30)
    r.raise_for_status()
    return r.json()["access_token"]


if __name__ == "__main__":
    import sys
    if sys.argv[1:] == ["refresh"]:
        print(refresh_token())
    elif sys.argv[1:] == ["check"]:  # quick connection test, posts nothing
        r = requests.get(f"{_api()}/{os.environ['IG_USER_ID']}",
                         params={"fields": "username", "access_token": os.environ["IG_ACCESS_TOKEN"]}, timeout=30)
        print(r.status_code, r.text)
