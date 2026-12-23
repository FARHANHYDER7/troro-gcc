#!/usr/bin/env python3
"""Tell IndexNow (Bing, Yandex and others) which pages changed.

    python3 ping_indexnow.py            # every URL in the live sitemap
    python3 ping_indexnow.py URL URL    # just these

Run it after a deploy. The key file is written to the site root by build_pages.py.
"""
import json, os, re, sys, urllib.request

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from build_pages import INDEXNOW_KEY

HOST = "trorogcc.com"


def main():
    urls = sys.argv[1:]
    if not urls:
        with urllib.request.urlopen(f"https://{HOST}/sitemap.xml", timeout=30) as r:
            urls = re.findall(r"<loc>([^<]+)</loc>", r.read().decode("utf-8"))
    body = json.dumps({"host": HOST, "key": INDEXNOW_KEY, "keyLocation": f"https://{HOST}/{INDEXNOW_KEY}.txt", "urlList": urls}).encode("utf-8")
    req = urllib.request.Request("https://api.indexnow.org/indexnow", data=body, headers={"Content-Type": "application/json; charset=utf-8"})
    with urllib.request.urlopen(req, timeout=30) as r:
        print(f"IndexNow answered {r.status} for {len(urls)} URLs")


if __name__ == "__main__":
    main()
