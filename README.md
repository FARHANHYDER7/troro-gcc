# TRORO GCC — trorogcc.com

Marketing website for **TRORO** paint protection film (PPF) and window film in the
GCC: UAE, Saudi Arabia, Qatar, Kuwait, Bahrain and Oman. English and Arabic (RTL).

Plain HTML, CSS and JavaScript. **No framework, no npm, no build step for the
browser.** Python only generates the inner pages; what ships is static files.

- **Live:** https://trorogcc.com
- **Business:** TRORO International is headquartered in London. In the GCC the film
  is marketed by **Manzee Global DWC LLC**, Dubai South.
- **TRORO GCC sells film only — it does not fit it.** Independent shops and dealers
  do the installation. Nothing on the site should imply otherwise.

---

## Layout

```
site/            ← everything that gets deployed. Vercel serves this folder.
  index.html       English homepage
  ar/index.html    Arabic homepage
  guides/ …        generated pages (see below)
  assets/          css, js, images, video
  vercel.json      headers, caching, trailing slashes
tools/           ← the page generator
  build_pages.py   builds the inner pages + sitemap, robots, llms.txt
  serve.py         local preview server
  ping_indexnow.py tells Bing a deploy happened
  build_zip.py     optional: zip for drag-and-drop hosting, and a link checker
  content/       ← ★ THE TEXT LIVES HERE — edit these, not the HTML
media-tools/     ← Swift utilities used to prepare the videos (macOS, optional)
docs/            ← handover notes, content rules, SEO status
```

---

## Run it locally

Python 3 only. Nothing to install.

```bash
python3 tools/serve.py
```

Then open http://localhost:3000.

**Use this, not `python3 -m http.server`.** The built-in server ignores HTTP range
requests, so videos can't seek — the hero's scroll-scrub freezes on the first frame
and looks broken. `serve.py` serves byte ranges the way Vercel does.

---

## Changing the site

### Two kinds of page

**Hand-written:** `site/index.html` and `site/ar/index.html`. Edit these directly.

**Generated:** every other page — `guides/`, `services/`, `paint-protection-film/`,
`window-tinting/`, `troro-ppf/`, `ppf-distributor-uae/`, `privacy/`, and each one's
Arabic twin.

> ### ⚠️ Never hand-edit a generated page
> Your change will be silently overwritten the next time anyone runs the build.
> Edit the matching file in `tools/content/` and rebuild instead.

| To change… | Edit |
|---|---|
| PPF / window film landing page copy | `tools/content/page_content.py` |
| FAQ answers (homepage **and** landing pages) | `tools/content/faq_content.py` |
| PPF guides | `tools/content/guides_ppf.py` |
| Window film guides | `tools/content/guides_tint.py` |
| Guides hub, brand page, dealer page | `tools/content/pages_extra.py` |
| A cited outside fact or its source | `tools/content/guide_sources.py` |
| Footer links, nav, "last reviewed" date | `tools/build_pages.py` (top of file) |

Then:

```bash
python3 tools/build_pages.py
```

It rewrites the generated pages, `sitemap.xml`, `robots.txt`, `llms.txt`,
`llms-full.txt` and the IndexNow key file. Review `git diff` before deploying.

### After changing CSS, JS or any media

Every asset URL carries a `?v=NN` cache-buster. Bump it or returning visitors keep
the old file:

```bash
cd site && cur=$(grep -o '?v=[0-9]*' index.html | head -1 | tr -dc 0-9) \
  && sed -i '' "s/?v=[0-9]*/?v=$((cur+1))/g" index.html ar/index.html \
  && cd .. && python3 tools/build_pages.py
```

The bump only touches the two homepages — **the rebuild then carries the new
version into every generated page**, because they lift their asset links from the
homepage. Always run both commands together.

### Nav and footer

The generated pages lift their nav, footer, sticky CTA, icon sprite and
translations **from the homepage**. So: edit the homepage, then rebuild.

---

## Deploying

Pushing to `main` deploys to production automatically.

> **First time?** The Vercel ↔ GitHub connection is a one-time setup —
> see [`docs/VERCEL-SETUP.md`](docs/VERCEL-SETUP.md). Until it's done, deploys
> still go out over the Vercel CLI and nothing here is affected.

```bash
git add -A
git commit -m "what changed"
git push
```

Vercel builds from the `site/` folder — there is no build command, it just serves
the files. A pull request gets its own preview URL.

**After a deploy**, nudge the search engines:

```bash
python3 tools/ping_indexnow.py        # Bing, Yandex and others
```

For Google, use URL Inspection in Search Console (roughly 10 requests a day).

### Checking links before a deploy

```bash
python3 tools/build_zip.py
```

It fails if any page references a file that doesn't exist, and reports any asset
nothing links to. It also writes `troro-site.zip` for drag-and-drop hosting — a
useful fallback if Vercel is ever unavailable. The zip is gitignored.

---

## Before you change wording

**Read [`docs/CONTENT-RULES.md`](docs/CONTENT-RULES.md) first.** Some of the copy is
constrained by regional law and by what the brochure actually supports. Two
examples of mistakes already made and fixed once:

- **Windshield film is banned in Kuwait and Bahrain.** The FAQ once answered "Yes"
  to whether it can be applied. Never reintroduce that.
- **Prices quoted from outside sources are other shops' fitted market rates**, not
  TRORO prices, and must stay labelled that way.

---

## Other documentation

| File | What's in it |
|---|---|
| [`docs/VERCEL-SETUP.md`](docs/VERCEL-SETUP.md) | One-time: connect this repo to Vercel |
| [`docs/CONTENT-RULES.md`](docs/CONTENT-RULES.md) | Claims, regional law, review policy |

Handover notes, account details and the SEO report are held separately and shared
directly with the site owner — they carry business data that doesn't belong in a
public repository.
