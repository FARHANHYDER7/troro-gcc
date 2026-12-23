#!/usr/bin/env python3
"""Build the Netlify-ready zip for the TRORO GCC site.

    python3 build_zip.py            # uses the default paths below

What it does (same steps used for every zip so far):
  1. copies the site to a temp staging folder (the working folder is never touched)
  2. drops README.md and .DS_Store files
  3. deletes any asset nothing references (old clips, old posters), keeping the
     files only JavaScript loads: assets/data/prices.json and the phone hero clip
  4. fails loudly if a referenced file is missing
  5. writes Netlify _headers (media cached 7 days, versioned with ?v=NN)
  6. zips the CONTENTS (index.html at the zip root, as Netlify drag-and-drop needs)
"""
import os, re, shutil, sys, tempfile, zipfile, json

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SITE = os.path.join(REPO, "site")
OUT = os.path.join(REPO, "troro-site.zip")
KEEP = {"assets/data/prices.json", "assets/img/brand/emblem.svg", "assets/img/brand/wordmark.svg"}

HEADERS = """/*
  X-Content-Type-Options: nosniff
  Referrer-Policy: strict-origin-when-cross-origin
  Cache-Control: public, max-age=0, must-revalidate

# Images and video cache for a week. Every media URL in the HTML carries ?v=NN,
# so when you replace a file, bump that number and browsers fetch the new one.
/assets/img/*
  Cache-Control: public, max-age=604800
/assets/video/*
  Cache-Control: public, max-age=604800

# CSS/JS are versioned the same way, so they can cache hard.
/assets/css/*
  Cache-Control: public, max-age=31536000
/assets/js/*
  Cache-Control: public, max-age=31536000
"""


def resolve(base, u):
    u = u.split("?")[0].split("#")[0].strip("'\"")
    if not u or u.startswith(("http:", "https:", "data:", "mailto:", "tel:", "#", "//")):
        return None
    if u.startswith("/"):                       # root-relative (404.html): resolve from the site root
        return os.path.normpath(u.lstrip("/")) if u.strip("/") else None
    return os.path.normpath(os.path.join(base, u))


def main():
    stage_root = tempfile.mkdtemp(prefix="troro-build-")
    stage = os.path.join(stage_root, "site")
    shutil.copytree(SITE, stage)
    os.chdir(stage)
    for root, _, files in os.walk("."):
        for f in files:
            if f == ".DS_Store":
                os.remove(os.path.join(root, f))
    if os.path.exists("README.md"):
        os.remove("README.md")

    refs, missing = set(KEEP), []

    def chk(base, u, src):
        p = resolve(base, u)
        clean = u.split("?")[0].split("#")[0]
        if p and (clean.endswith("/") or clean in (".", "..")):   # link to a page folder: it needs an index.html
            if not os.path.exists(os.path.join(p, "index.html")):
                missing.append((src, u))
            return
        if p and not p.endswith((".html", "/")):
            refs.add(p)
            if not os.path.exists(p):
                missing.append((src, u))

    pages = sorted(os.path.relpath(os.path.join(r, f), ".") for r, _, fs in os.walk(".") for f in fs if f.endswith(".html"))
    for page in pages:
        d = os.path.dirname(page)
        s = open(page, encoding="utf-8").read()
        for u in re.findall(r'(?<![\w-])(?:src|href|poster|data-poster|data-src|data-src-mobile)="([^"]+)"', s):
            chk(d, u, page)
        for u in re.findall(r"--lq:url\(([^)]+)\)", s):      # blur-up placeholders resolve from assets/css
            chk("assets/css", u, page + " --lq")
    for u in re.findall(r"url\(([^)]+)\)", open("assets/css/styles.css", encoding="utf-8").read()):
        chk("assets/css", u, "styles.css")

    if missing:
        for m in missing:
            print("MISSING:", m)
        sys.exit("Build stopped: fix the missing files above.")

    pruned = 0
    for root, _, files in os.walk("assets"):
        for f in files:
            p = os.path.normpath(os.path.join(root, f))
            if p not in refs:
                os.remove(p); pruned += 1
    for root, dirs, _ in os.walk("assets", topdown=False):
        for d in dirs:
            dp = os.path.join(root, d)
            if not os.listdir(dp):
                os.rmdir(dp)

    open("_headers", "w").write(HEADERS)
    prices = json.load(open("assets/data/prices.json"))
    priced = [k for k, v in prices["films"].items() if v.get("aed")]

    if os.path.exists(OUT):
        os.remove(OUT)
    with zipfile.ZipFile(OUT, "w", zipfile.ZIP_DEFLATED) as z:
        for root, _, files in os.walk("."):
            for f in files:
                full = os.path.join(root, f)
                z.write(full, os.path.relpath(full, "."))
    size = os.path.getsize(OUT) / 1e6
    n = len(zipfile.ZipFile(OUT).namelist())
    shutil.rmtree(stage_root)
    print(f"OK  {OUT}  {size:.1f} MB, {n} files, {pruned} unused files left out, {len(pages)} pages checked")
    print(f"    prices set for: {', '.join(priced) if priced else 'none (price guide stays hidden)'}")


if __name__ == "__main__":
    main()
