#!/usr/bin/env python3
"""Build the TRORO GCC pages from page_content.py, faq_content.py, guides_*.py and pages_extra.py.

    python3 build_pages.py

Writes (EN + AR):
    paint-protection-film/  window-tinting/  privacy/  services/
    guides/ and guides/<slug>/  troro-ppf/  ppf-distributor-uae/
Also rewrites the homepage FAQ + JSON-LD + footer links (sync_home), and sitemap.xml,
robots.txt, llms.txt, llms-full.txt and the IndexNow key file.

Nav, footer, sticky CTA, icon sprite and i18n strings are lifted from each
language's homepage, so edit those on the homepage and re-run this script.
Run it again after every ?v= bump (it copies the homepage's version).
"""
import html, json, os, re, sys

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(HERE)              # repo root (this file lives in tools/)
sys.path.insert(0, os.path.join(HERE, "content"))   # page copy lives in tools/content/
from page_content import PAGES, PPF_FILMS, TINT_FILMS, PRIVACY, SERVICES
from faq_content import HOME as HOME_FAQ, PPF as PPF_FAQ, TINT as TINT_FAQ, LINKS
from guide_sources import SRC
from guides_ppf import PPF_GUIDES
from guides_tint import TINT_GUIDES
from pages_extra import HUB, BRAND, DEALER, HAMAD

GUIDES = PPF_GUIDES + TINT_GUIDES
TODAY = "2026-12-23"          # last reviewed — bump when content is checked or changed
PUBLISHED = "2026-11-05"      # when the guides first went live; never change this
INDEXNOW_KEY = "c1c8c1adc925a0eee146fed8cd4a8fe6"

SITE = os.path.join(REPO, "site")          # the deployed site
D = "https://trorogcc.com"
ARROW = '<svg class="arrow" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M5 12h14M13 6l6 6-6 6"/></svg>'
WA_ICON = '<svg viewBox="0 0 24 24" fill="currentColor" aria-hidden="true"><path d="M12.05 21.5a9.4 9.4 0 0 1-4.8-1.31l-.34-.2-3.57.93.95-3.48-.22-.36a9.43 9.43 0 0 1-1.45-5.03c0-5.21 4.24-9.45 9.46-9.45 2.52 0 4.9.99 6.68 2.77a9.4 9.4 0 0 1 2.77 6.69c0 5.21-4.24 9.44-9.47 9.44zm8.05-17.5A11.32 11.32 0 0 0 12.05.67C5.78.67.68 5.77.67 12.04c0 2 .52 3.96 1.52 5.69L.57 23.33l5.73-1.5a11.35 11.35 0 0 0 5.74 1.46c6.27 0 11.37-5.1 11.38-11.37 0-3.04-1.18-5.9-3.33-8.05z"/></svg>'
UI = {
    "en": {"home": "Home", "skip": "Skip to content", "crumbs": "Breadcrumb", "locale": "en_GB", "alt_locale": "ar_AR", "dir": "ltr", "site": "TRORO GCC",
           "answer": "Short answer", "updated": "Updated", "date": "23 December 2026", "by": "By the TRORO GCC team", "toc": "On this page",
           "sources": "Sources", "brochure": "TRORO brochure (film specifications)", "related": "Keep reading", "faq_label": "FAQ", "faq_h2": "Common questions",
           "review_note": "Real client reviews, shared with permission.", "guides": "Guides", "more_guides": "Read our PPF and window tint guides"},
    "ar": {"home": "الرئيسية", "skip": "انتقل إلى المحتوى", "crumbs": "مسار التنقل", "locale": "ar_AR", "alt_locale": "en_GB", "dir": "rtl", "site": "TRORO الخليج",
           "answer": "الجواب المختصر", "updated": "آخر تحديث", "date": "23 ديسمبر 2026", "by": "من فريق <bdi>TRORO</bdi> الخليج", "toc": "في هذه الصفحة",
           "sources": "المصادر", "brochure": "كتيّب TRORO (مواصفات الأفلام)", "related": "تابع القراءة", "faq_label": "الأسئلة الشائعة", "faq_h2": "أسئلة شائعة",
           "review_note": "آراء عملاء حقيقية نُشرت بإذنهم، ومترجمة من الإنجليزية.", "guides": "الأدلة", "more_guides": "اقرأ أدلتنا عن أفلام PPF والتظليل"},
}


def read(p):
    return open(os.path.join(SITE, p), encoding="utf-8").read()


def grab(s, pattern):
    m = re.search(pattern, s, re.S)
    assert m, pattern
    return m.group(0)


def url(lang, slug=""):
    return f"{D}/{'ar/' if lang == 'ar' else ''}{slug + '/' if slug else ''}"


def shell_parts(lang):
    s = read("index.html" if lang == "en" else "ar/index.html")
    return {
        "sprite": grab(s, r'<svg class="brand-sprite".*?</svg>'),
        "header": grab(s, r'<header class="nav".*?</header>'),
        "footer": grab(s, r'<footer class="footer.*?</footer>'),
        "sticky": grab(s, r'<div class="sticky-cta".*?</div>'),
        "i18n": grab(s, r'<script type="application/json" id="i18n">.*?</script>'),
        "fonts": grab(s, r'<link rel="preconnect" href="https://fonts.googleapis.com">.*?rel="stylesheet">'),
        "icon_svg": grab(s, r'<link rel="icon" type="image/svg\+xml"[^>]*>'),
        "v": re.search(r"\?v=(\d+)", s).group(1),
    }


def link_url(key, home):
    fixed = {"ppf": "paint-protection-film/", "tint": "window-tinting/", "quote": "#quote", "troro-ppf": "troro-ppf/",
             "dealer": "ppf-distributor-uae/", "guides": "guides/", "services": "services/"}
    if key in fixed:
        return home + fixed[key]
    assert key in {g["slug"] for g in GUIDES}, f"unknown link key {key}"
    return f"{home}guides/{key}/"


LATIN = re.compile(r"(?:\d+)?[A-Za-zΔ](?:[A-Za-z0-9.+\-/≤≥]| (?=[A-Za-z0-9≤≥]))*|[≤≥]\d[\d.%]*")


def bidi(s):
    """Wrap Latin runs in <bdi> so they read properly inside right-to-left text."""
    def wrap(m):
        t = m.group(0)
        core = t.rstrip(".-/")
        return f"<bdi>{core}</bdi>{t[len(core):]}"
    out, inside = [], 0
    for chunk in re.split(r"(<[^>]+>)", s):
        if chunk.startswith("<"):
            if chunk.startswith("<bdi"):
                inside += 1
            elif chunk.startswith("</bdi"):
                inside -= 1
            out.append(chunk)
        else:
            out.append(chunk if inside else LATIN.sub(wrap, chunk))
    return "".join(out)


def expand(s, lang, home, used=None):
    """{s:key|text} -> link to a source, {l:key#frag|text} -> internal link, then bidi for Arabic."""
    def src(m):
        if used is not None and m.group(1) not in used:
            used.append(m.group(1))
        return f'<a href="{SRC[m.group(1)][1]}" target="_blank" rel="noopener">{m.group(2)}</a>'
    s = re.sub(r"\{s:([\w-]+)\|([^}]+)\}", src, s)
    s = re.sub(r"\{l:([\w-]+)(#[\w-]+)?\|([^}]+)\}", lambda m: f'<a href="{link_url(m.group(1), home)}{m.group(2) or ""}">{m.group(3)}</a>', s)
    return bidi(s) if lang == "ar" else s


def unlink(s):
    return re.sub(r"\{[ls]:[^|}]+\|([^}]+)\}", r"\1", s)


def relink(block, home, en_url, ar_url, current=None):
    """Homepage-relative links -> links that work from a page one folder down."""
    block = re.sub(r'<a href="[^"]*"( data-lang="en")', rf'<a href="{en_url}"\1', block)
    block = re.sub(r'<a href="[^"]*"( data-lang="ar")', rf'<a href="{ar_url}"\1', block)

    def fix(m):
        pre, v = m.group(1), m.group(2)
        if "data-lang" in m.group(0) or v.startswith(("http", "mailto:", "tel:", "data:", "../", "./")):
            return m.group(0)
        return f'{pre}{home}{v}"'
    block = re.sub(r'(<a\b[^>]*?\bhref=")([^"]*)"', fix, block)
    block = block.replace(f'href="{home}#top"', f'href="{home}"')
    if current:
        block = block.replace(f'<a href="{home}{current}/">', f'<a href="{home}{current}/" aria-current="page">')
    return block


def faq_html(items, lang, links):
    out = []
    for q, paras in items:
        body = "".join("<p>" + p.replace("{ppf}", f'<a href="{links["ppf"]}">{LINKS[lang]["ppf"]}</a>')
                                 .replace("{tint}", f'<a href="{links["tint"]}">{LINKS[lang]["tint"]}</a>')
                                 .replace("{quote}", f'<a href="{links["quote"]}">{LINKS[lang]["quote"]}</a>') + "</p>" for p in paras)
        body = expand(body, lang, links["quote"][:-len("#quote")])
        out.append(f'        <details>\n          <summary>{q}</summary>\n          <div class="faq__a">{body}</div>\n        </details>')
    return "\n".join(out)


def faq_schema(items, lang, page):
    def txt(paras):
        s = " ".join(paras).replace("{ppf}", LINKS[lang]["ppf"]).replace("{tint}", LINKS[lang]["tint"]).replace("{quote}", LINKS[lang]["quote"])
        return re.sub(r"<[^>]+>", "", unlink(s))
    return {"@type": "FAQPage", "@id": page + "#faq", "inLanguage": lang, "isPartOf": {"@id": page + "#webpage"},
            "mainEntity": [{"@type": "Question", "name": re.sub(r"<[^>]+>", "", q),
                            "acceptedAnswer": {"@type": "Answer", "text": txt(a)}} for q, a in items]}


def plain(s):
    return html.unescape(re.sub(r"<[^>]+>", "", s))


def head(lang, P, title, desc, page, en_url_abs, ar_url_abs, parts, graph, robots=None, og_type="website"):
    u = UI[lang]
    og_alt = "Red Mercedes in front of the TRORO emblem" if lang == "en" else "سيارة مرسيدس حمراء أمام شعار TRORO"
    return f'''<!DOCTYPE html>
<html lang="{lang}" dir="{u["dir"]}">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
<title>{html.escape(title, quote=False)}</title>
<meta name="description" content="{html.escape(desc)}">
<meta name="robots" content="{robots or 'index, follow, max-image-preview:large, max-snippet:-1'}">
<meta name="theme-color" content="#0B0B0E">
<link rel="canonical" href="{page}">
<link rel="alternate" hreflang="en" href="{en_url_abs}">
<link rel="alternate" hreflang="ar" href="{ar_url_abs}">
<link rel="alternate" hreflang="x-default" href="{en_url_abs}">
<meta property="og:type" content="{og_type}">
<meta property="og:locale" content="{u["locale"]}">
<meta property="og:locale:alternate" content="{u["alt_locale"]}">
<meta property="og:title" content="{html.escape(title)}">
<meta property="og:description" content="{html.escape(desc)}">
<meta property="og:url" content="{page}">
<meta property="og:site_name" content="TRORO GCC">
<meta property="og:image" content="{D}/og-image.jpg">
<meta property="og:image:width" content="1200">
<meta property="og:image:height" content="630">
<meta property="og:image:alt" content="{og_alt}">
<meta name="twitter:card" content="summary_large_image">
<meta name="twitter:image" content="{D}/og-image.jpg">
<link rel="icon" href="{P}favicon.ico" sizes="48x48">
<link rel="icon" type="image/png" sizes="96x96" href="{P}favicon-96.png">
{parts["icon_svg"]}
<link rel="apple-touch-icon" href="{P}apple-touch-icon.png">
<link rel="manifest" href="{P}site.webmanifest">
{parts["fonts"]}
<link rel="stylesheet" href="{P}assets/css/styles.css?v={parts["v"]}">
<script>document.documentElement.classList.add("js")</script>
{parts["i18n"]}
<script type="application/ld+json">
{json.dumps({"@context": "https://schema.org", "@graph": graph}, ensure_ascii=False, indent=1)}
</script>
</head>'''


def crumbs(lang, home, label):
    return (f'<nav class="crumbs" aria-label="{UI[lang]["crumbs"]}"><ol><li><a href="{home}">{UI[lang]["home"]}</a></li>'
            f'<li><span aria-current="page">{label}</span></li></ol></nav>')


def base_graph(lang, page, title, desc, label):
    home = url(lang)
    return [
        {"@type": "WebPage", "@id": page + "#webpage", "url": page, "name": title, "description": desc, "inLanguage": lang, "dateModified": TODAY,
         "isPartOf": {"@id": D + "/#website"}, "about": {"@id": D + "/#organization"}, "breadcrumb": {"@id": page + "#breadcrumb"},
         "primaryImageOfPage": {"@type": "ImageObject", "url": D + "/og-image.jpg", "width": 1200, "height": 630}},
        {"@type": "BreadcrumbList", "@id": page + "#breadcrumb", "itemListElement": [
            {"@type": "ListItem", "position": 1, "name": UI[lang]["home"], "item": home},
            {"@type": "ListItem", "position": 2, "name": plain(label), "item": page}]},
        {"@type": "Organization", "@id": D + "/#organization", "name": "TRORO GCC", "url": D + "/",
         "logo": {"@type": "ImageObject", "url": D + "/icon-512.png", "width": 512, "height": 512}},
        {"@type": "WebSite", "@id": D + "/#website", "url": D + "/", "name": "TRORO GCC"},
    ]


def wrap_page(lang, P, head_html, parts, main, home, en_rel, ar_rel, current):
    hdr = relink(parts["header"], home, en_rel, ar_rel, current)
    ftr = relink(parts["footer"], home, en_rel, ar_rel, current)
    stk = relink(parts["sticky"], home, en_rel, ar_rel)
    return f'''{head_html}
<body>
{parts["sprite"]}
<a class="skip-link" href="#main">{UI[lang]["skip"]}</a>
{hdr}

<main id="main">
{main}
</main>

{ftr}

{stk}

<script src="{P}assets/js/app.js?v={parts["v"]}" defer></script>
</body>
</html>
'''


def landing(key, lang):
    pg, c = PAGES[key], PAGES[key][lang]
    slug = pg["slug"]
    other_slug = PAGES["tint" if key == "ppf" else "ppf"]["slug"]
    parts = shell_parts(lang)
    v = parts["v"]
    P = "../" if lang == "en" else "../../"          # to the site root (assets, icons)
    home = "../"                                       # to this language's homepage
    en_rel = f"{'' if lang == 'en' else '../'}../{slug}/" if lang == "ar" else "./"
    ar_rel = "./" if lang == "ar" else f"../ar/{slug}/"
    if lang == "ar":
        en_rel = f"../../{slug}/"
    page = url(lang, slug)
    links = {"ppf": f"{home}{PAGES['ppf']['slug']}/", "tint": f"{home}{PAGES['tint']['slug']}/", "quote": f"{home}#quote"}
    faq_items = PPF_FAQ[lang] if key == "ppf" else TINT_FAQ[lang]
    video, poster, lq = pg["video"]
    wa = f'https://wa.me/971509260313?text={__import__("urllib.parse").parse.quote(c["wa_text"])}'

    feats = "\n".join(f'        <article class="feature reveal"><span class="feature__n">{i+1:02d}</span><h3>{t}</h3><p>{d}</p></article>'
                      for i, (t, d) in enumerate(c["features"]))
    steps = "\n".join(f'        <article class="feature reveal"><span class="feature__n">{i+1:02d}</span><h3>{t}</h3><p>{d}</p></article>'
                      for i, (t, d) in enumerate(c["steps"]))
    why_list = ("<ul>" + "".join(f"<li>{li}</li>" for li in c.get("why_list", [])) + "</ul>") if c.get("why_list") else ""

    if key == "ppf":
        rows = []
        for k, name, fe, fa, th, wr, se, sa, be, ba in PPF_FILMS:
            w = (wr.split("|")[0 if lang == "en" else 1] if wr else c["ask"])
            rows.append(f'<tr><th scope="row"><bdi>{name}</bdi></th><td>{fe if lang=="en" else fa}</td><td><bdi>{th}</bdi></td><td>{w}</td><td>{se if lang=="en" else sa}</td><td>{be if lang=="en" else ba}</td></tr>')
        products = [name for k, name, *_ in PPF_FILMS]
    else:
        rows = []
        for k, name, ir, ue, ua, ts, th, ne, na in TINT_FILMS:
            rows.append(f'<tr><th scope="row"><bdi>{name}</bdi></th><td>{ir}</td><td>{ue if lang=="en" else ua}</td><td>{ts}</td><td><bdi>{th}</bdi></td><td>{ne if lang=="en" else na}</td></tr>')
        products = [name for _, name, *_ in TINT_FILMS]
    table = (f'<div class="spec-table-wrap reveal"><table class="spec-table"><thead><tr>' +
             "".join(f'<th scope="col">{h}</th>' for h in c["cols"]) + "</tr></thead><tbody>" + "".join(rows) + "</tbody></table></div>")
    extra = ""
    if c.get("extra"):
        ex = "\n".join(f'        <article class="feature reveal"><h3>{t}</h3><p>{d}</p></article>' for t, d in c["extra"])
        extra = f'''
<section class="section" data-theme="alt" aria-labelledby="extra-title">
  <div class="wrap">
    <div class="faq-head"><h2 class="h2" id="extra-title">{c["extra_h2"]}</h2></div>
    <div class="feature-grid">
{ex}
    </div>
  </div>
</section>
'''
    main = f'''
<section class="section page-hero" data-theme="dark" aria-labelledby="page-title">
  <div class="wrap page-hero__grid">
    <div class="page-hero__copy">
      {crumbs(lang, home, c["crumb"])}
      <span class="label">{c["label"]}</span>
      <h1 id="page-title">{c["h1"]}</h1>
      <p class="lead">{c["lead"]}</p>
      <p class="guide-meta">{UI[lang]["updated"]}: <time datetime="{TODAY}">{UI[lang]["date"]}</time></p>
      <div class="page-hero__ctas">
        <a class="btn btn--lime" href="{home}#quote"><span class="btn__label">{c["cta"]}</span><span class="btn__icon" aria-hidden="true">{ARROW}</span></a>
        <a class="btn btn--outline-light" href="{wa}" target="_blank" rel="noopener"><span class="btn__label">{c["wa"]}</span><span class="btn__icon" aria-hidden="true">{WA_ICON}</span></a>
      </div>
    </div>
    <figure class="page-hero__media media" style="--lq:url(../img/{lq}?v={v})"><video data-inview muted loop playsinline preload="none" disablepictureinpicture data-poster="{P}assets/img/{poster}?v={v}" aria-label="{html.escape(c["media_alt"])}"><source src="{P}assets/video/{video}?v={v}" type="video/mp4"></video></figure>
  </div>
</section>

<section class="section" aria-labelledby="what-title">
  <div class="wrap two-col">
    <div class="prose reveal">
      <h2 id="what-title">{c["what_h2"]}</h2>
      {"".join(f"<p>{p}</p>" for p in c["what_p"])}
    </div>
    <div class="feature-grid">
{feats}
    </div>
  </div>
</section>
{"" if key == "tint" else f"""
<section class="section" data-theme="alt" aria-labelledby="why-title">
  <div class="wrap two-col">
    <div class="faq-head"><span class="label reveal">{c["why_label"]}</span><h2 class="h2" id="why-title">{c["why_h2"]}</h2></div>
    <div class="prose reveal">{"".join(f"<p>{p}</p>" for p in c["why_p"]).replace("{home}", home)}{why_list}</div>
  </div>
</section>
"""}
<section class="section" aria-labelledby="range-title">
  <div class="wrap">
    <div class="faq-head"><span class="label reveal">{c["range_label"]}</span><h2 class="h2" id="range-title">{c["range_h2"]}</h2></div>
    {table}
    <p class="note">{c["range_note"].replace("{home}", home)}</p>
  </div>
</section>
{extra}{"" if key == "ppf" else f"""
<section class="section" aria-labelledby="why-title">
  <div class="wrap two-col">
    <div class="faq-head"><span class="label reveal">{c["why_label"]}</span><h2 class="h2" id="why-title">{c["why_h2"]}</h2></div>
    <div class="prose reveal">{"".join(f"<p>{p}</p>" for p in c["why_p"]).replace("{home}", home)}</div>
  </div>
</section>
"""}
<section class="section" data-theme="dark" aria-labelledby="how-title">
  <div class="wrap">
    <div class="faq-head"><span class="label reveal">{c["how_label"]}</span><h2 class="h2" id="how-title">{c["how_h2"]}</h2></div>
    <div class="feature-grid">
{steps}
    </div>
  </div>
</section>

<section class="section" id="faq" aria-labelledby="faq-title">
  <div class="wrap two-col">
    <div class="faq-head"><span class="label reveal">{c["faq_label"]}</span><h2 class="h2" id="faq-title">{c["faq_h2"]}</h2></div>
    <div class="faq reveal">
{faq_html(faq_items, lang, links)}
    </div>
  </div>
</section>
{related_section(pg["related"], lang, home)}
<section class="section" data-theme="dark" aria-labelledby="end-title">
  <div class="wrap cta-band">
    <div>
      <h2 class="h2" id="end-title">{c["end_h2"]}</h2>
      <p class="lead">{c["end_p"].replace("{other}", f"{home}{other_slug}/")}</p>
    </div>
    <div class="cta-band__actions">
      <a class="btn btn--lime" href="{home}#quote"><span class="btn__label">{c["cta"]}</span><span class="btn__icon" aria-hidden="true">{ARROW}</span></a>
    </div>
  </div>
</section>
'''
    graph = base_graph(lang, page, c["title"], c["desc"], c["crumb"])
    # a plain list of films (no Product markup: Google flags Product without price/reviews as invalid)
    graph[0]["mainEntity"] = {"@type": "ItemList", "itemListElement": [{"@type": "ListItem", "position": i + 1, "name": p, "url": f"{url(lang)}#films"} for i, p in enumerate(products)]}
    graph.append(faq_schema(faq_items, lang, page))
    h = head(lang, P, c["title"], c["desc"], page, url("en", slug), url("ar", slug), parts, graph)
    out = wrap_page(lang, P, h, parts, main, home, en_rel, ar_rel, slug)
    path = os.path.join(SITE, "" if lang == "en" else "ar", slug, "index.html")
    os.makedirs(os.path.dirname(path), exist_ok=True)
    open(path, "w", encoding="utf-8").write(out)
    return path


def privacy(lang):
    c = PRIVACY[lang]
    slug = "privacy"
    parts = shell_parts(lang)
    P = "../" if lang == "en" else "../../"
    home = "../"
    en_rel = "./" if lang == "en" else f"../../{slug}/"
    ar_rel = "./" if lang == "ar" else f"../ar/{slug}/"
    page = url(lang, slug)
    body = "\n".join(f'      <h2>{t}</h2>\n' + "".join(f"      <p>{p}</p>\n" for p in ps) for t, ps in c["body"])
    main = f'''
<section class="section page-hero" data-theme="dark" aria-labelledby="page-title">
  <div class="wrap page-hero__grid">
    <div class="page-hero__copy">
      {crumbs(lang, home, c["crumb"])}
      <h1 id="page-title">{c["h1"]}</h1>
      <p class="lead">{c["updated"]}</p>
    </div>
  </div>
</section>

<section class="section">
  <div class="wrap">
    <div class="prose legal">
{body}    </div>
  </div>
</section>
'''
    graph = base_graph(lang, page, c["title"], c["desc"], c["crumb"])
    h = head(lang, P, c["title"], c["desc"], page, url("en", slug), url("ar", slug), parts, graph)
    out = wrap_page(lang, P, h, parts, main, home, en_rel, ar_rel, slug)
    path = os.path.join(SITE, "" if lang == "en" else "ar", slug, "index.html")
    os.makedirs(os.path.dirname(path), exist_ok=True)
    open(path, "w", encoding="utf-8").write(out)
    return path


def services(lang):
    """Who we are / what we provide (the nav "Services" link)."""
    c, sv = SERVICES[lang], SERVICES
    slug = sv["slug"]
    parts = shell_parts(lang)
    v = parts["v"]
    P = "../" if lang == "en" else "../../"
    home = "../"
    en_rel = "./" if lang == "en" else f"../../{slug}/"
    ar_rel = "./" if lang == "ar" else f"../ar/{slug}/"
    page = url(lang, slug)
    stats = "\n".join(f'        <div class="svc-stat reveal"><strong><bdi>{n}</bdi></strong><span>{l}</span></div>' for n, l in c["stats"])
    rows = []
    for i, ((title, desc, chips, href, cta, alt), (video, poster, lq)) in enumerate(zip(c["rows"], sv["rows_media"])):
        chip_html = "".join(f'<li><svg viewBox="0 0 16 16" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M3.5 8.5l3 3 6-7"/></svg><span>{ch}</span></li>' for ch in chips)
        flip = " svc-row--flip" if i % 2 else ""
        rows.append(
            f'    <article class="svc-row{flip}">\n'
            f'      <figure class="svc-row__media media reveal" style="--lq:url(../img/{lq}?v={v})">'
            f'<video data-inview muted loop playsinline preload="none" disablepictureinpicture data-poster="{P}assets/img/{poster}?v={v}" aria-label="{html.escape(alt)}">'
            f'<source src="{P}assets/video/{video}?v={v}" type="video/mp4"></video></figure>\n'
            f'      <div class="svc-row__body reveal">\n'
            f'        <span class="svc-row__n" aria-hidden="true">{i + 1:02d}</span>\n'
            f'        <h3 class="svc-row__title">{title}</h3>\n'
            f'        <p class="svc-row__desc">{desc}</p>\n'
            f'        <ul class="svc-benefits">{chip_html}</ul>\n'
            f'        <a class="btn btn--outline-light" href="{href.replace("{home}", home)}"><span class="btn__label">{cta}</span><span class="btn__icon" aria-hidden="true">{ARROW}</span></a>\n'
            f'      </div>\n'
            f'    </article>')
    lead = "".join(f"<p>{p}</p>" for p in c["lead"])
    main = (
        f'\n<section class="section svc-hero grain" data-theme="dark" aria-labelledby="page-title">\n'
        f'  <div class="svc-hero__glow" aria-hidden="true"></div>\n'
        f'  <div class="wrap">\n'
        f'    {crumbs(lang, home, c["crumb"])}\n'
        f'    <span class="label">{c["label"]}</span>\n'
        f'    <h1 class="svc-hero__title" id="page-title">{c["h1"]}</h1>\n'
        f'    <div class="svc-hero__grid">\n'
        f'      <div class="svc-hero__lead">{lead}</div>\n'
        f'      <div class="svc-stats">\n{stats}\n      </div>\n'
        f'    </div>\n'
        f'  </div>\n'
        f'</section>\n\n'
        f'<section class="section svc-about" data-theme="dark" aria-label="{html.escape(c["mission_label"])} · {html.escape(c["vision_label"])}">\n'
        f'  <div class="wrap svc-mv">\n'
        f'    <figure class="svc-mv__card reveal"><span class="label">{c["mission_label"]}</span><blockquote>{c["mission"]}</blockquote></figure>\n'
        f'    <figure class="svc-mv__card svc-mv__card--alt reveal"><span class="label">{c["vision_label"]}</span><blockquote>{c["vision"]}</blockquote></figure>\n'
        f'  </div>\n'
        f'</section>\n\n'
        f'<section class="section svc-why" data-theme="alt" aria-labelledby="why-title">\n'
        f'  <div class="wrap">\n'
        f'    <div class="faq-head"><span class="label reveal">{c["why_label"]}</span><h2 class="h2" id="why-title">{c["why_h2"]}</h2></div>\n'
        f'    <ol class="svc-why__grid">\n' + "\n".join(f'      <li class="svc-why__item reveal"><span class="svc-why__n" aria-hidden="true">{i + 1:02d}</span><h3>{t}</h3><p>{d}</p></li>' for i, (t, d) in enumerate(c["why"])) + '\n    </ol>\n'
        f'  </div>\n'
        f'</section>\n\n'
        f'<section class="section svc-provide" data-theme="dark" aria-labelledby="provide-title">\n'
        f'  <div class="wrap">\n'
        f'    <div class="faq-head"><span class="label reveal">{c["provide_label"]}</span><h2 class="h2" id="provide-title">{c["provide_h2"]}</h2></div>\n'
        f'    <div class="svc-rows">\n' + "\n".join(rows) + '\n    </div>\n'
        f'  </div>\n'
        f'</section>\n\n'
        f'<section class="section" data-theme="alt" aria-labelledby="end-title">\n'
        f'  <div class="wrap cta-band">\n'
        f'    <div>\n      <h2 class="h2" id="end-title">{c["end_h2"]}</h2>\n      <p class="lead">{c["end_p"]}</p>\n    </div>\n'
        f'    <div class="cta-band__actions">\n'
        f'      <a class="btn btn--black" href="{home}#quote"><span class="btn__label">{c["cta"]}</span><span class="btn__icon" aria-hidden="true">{ARROW}</span></a>\n'
        f'    </div>\n'
        f'  </div>\n'
        f'</section>\n')
    graph = base_graph(lang, page, c["title"], c["desc"], c["crumb"])
    graph[0]["@type"] = ["WebPage", "AboutPage"]
    graph[0]["mainEntity"] = {"@id": D + "/#organization"}
    h = head(lang, P, c["title"], c["desc"], page, url("en", slug), url("ar", slug), parts, graph)
    out = wrap_page(lang, P, h, parts, main, home, en_rel, ar_rel, slug)
    path = os.path.join(SITE, "" if lang == "en" else "ar", slug, "index.html")
    os.makedirs(os.path.dirname(path), exist_ok=True)
    open(path, "w", encoding="utf-8").write(out)
    return path


CHECK = '<span class="field__check" aria-hidden="true"><svg viewBox="0 0 12 12" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path pathLength="1" d="M2.5 6.2l2.3 2.3 4.7-5"/></svg></span>'


def related_section(slugs, lang, home):
    cards = []
    for s in slugs:
        g = next(x for x in GUIDES if x["slug"] == s)
        cards.append(f'        <a class="feature feature--link" href="{home}guides/{s}/"><h3>{bidi(g[lang]["crumb"]) if lang == "ar" else g[lang]["crumb"]}</h3><p>{bidi(g[lang]["card"]) if lang == "ar" else g[lang]["card"]}</p></a>')
    return f"""
<section class="section" data-theme="alt" aria-labelledby="related-title">
  <div class="wrap">
    <div class="faq-head"><h2 class="h2" id="related-title">{UI[lang]["related"]}</h2></div>
    <div class="feature-grid">
{chr(10).join(cards)}
    </div>
  </div>
</section>
"""


def table_html(cols, rows, note, X):
    head_cells = "".join(f'<th scope="col">{X(c)}</th>' if c else "<td></td>" for c in cols)
    body = "".join("<tr>" + f'<th scope="row">{X(r[0])}</th>' + "".join(f"<td>{X(c)}</td>" for c in r[1:]) + "</tr>" for r in rows)
    n = f'<p class="note">{X(note)}</p>' if note else ""
    return f'<div class="spec-table-wrap"><table class="spec-table"><thead><tr>{head_cells}</tr></thead><tbody>{body}</tbody></table></div>{n}'


def reviews_html(lang):
    s = read("index.html" if lang == "en" else "ar/index.html")
    items = re.findall(r'<blockquote class="review[^"]*"[^>]*>\s*<p>(.*?)</p>\s*<footer><span class="review__name">(.*?)</span><span class="review__meta">(.*?)</span></footer>', s, re.S)
    assert len(items) == 5, "expected 5 homepage reviews"
    items.append(HAMAD[lang])
    cards = "".join(f'<figure class="quote-card"><blockquote><p>{q}</p></blockquote><figcaption><strong>{n}</strong><span>{m}</span></figcaption></figure>' for q, n, m in items)
    return f'<div class="quote-grid">{cards}</div><p class="note">{UI[lang]["review_note"]}</p>'


def blocks_html(blocks, lang, home, used):
    X = lambda t: expand(t, lang, home, used)
    out = []
    for b in blocks:
        k = b[0]
        if k == "h2":
            out.append(f'<h2 id="{b[1]}">{X(b[2])}</h2>')
        elif k == "h3":
            out.append(f"<h3>{X(b[1])}</h3>")
        elif k == "p":
            out.append(f"<p>{X(b[1])}</p>")
        elif k in ("ul", "ol"):
            out.append(f"<{k}>" + "".join(f"<li>{X(i)}</li>" for i in b[1]) + f"</{k}>")
        elif k == "table":
            out.append(table_html(b[1], b[2], b[3], X))
        elif k == "reviews":
            out.append(reviews_html(lang))
        else:
            raise ValueError(k)
    return "\n      ".join(out)


def faq_block(items, lang, home, used):
    rows = []
    for q, paras in items:
        body = "".join(f"<p>{expand(p, lang, home, used)}</p>" for p in paras)
        rows.append(f'        <details>\n          <summary>{bidi(q) if lang == "ar" else q}</summary>\n          <div class="faq__a">{body}</div>\n        </details>')
    return f"""
<section class="section" id="faq" aria-labelledby="faq-title">
  <div class="wrap two-col">
    <div class="faq-head"><span class="label">{UI[lang]["faq_label"]}</span><h2 class="h2" id="faq-title">{UI[lang]["faq_h2"]}</h2></div>
    <div class="faq">
{chr(10).join(rows)}
    </div>
  </div>
</section>
"""


def faq_ld(items, lang, page):
    return {"@type": "FAQPage", "@id": page + "#faq", "inLanguage": lang, "isPartOf": {"@id": page + "#webpage"},
            "mainEntity": [{"@type": "Question", "name": plain(q), "acceptedAnswer": {"@type": "Answer", "text": plain(unlink(" ".join(a)))}} for q, a in items]}


def sources_section(used, lang):
    items = [f'<li><bdi><a href="{SRC[k][1]}" target="_blank" rel="noopener">{html.escape(SRC[k][0])}</a></bdi></li>' for k in used]
    items.append(f'<li>{bidi(UI[lang]["brochure"]) if lang == "ar" else UI[lang]["brochure"]}</li>')
    return f"""
<section class="section sources-sec" aria-labelledby="sources-title">
  <div class="wrap">
    <h2 class="sources__title" id="sources-title">{UI[lang]["sources"]}</h2>
    <ol class="sources">{"".join(items)}</ol>
  </div>
</section>
"""


def hero_figure(item, c, P, v):
    img, w, h = item["img"]
    lq = f"lqip/{img}"
    style = f' style="--lq:url(../img/{lq}?v={v})"' if os.path.exists(os.path.join(SITE, "assets/img", lq)) else ""
    return (f'<figure class="page-hero__media media"{style}><img src="{P}assets/img/{img}?v={v}" alt="{html.escape(c["alt"])}" '
            f'width="{w}" height="{h}" fetchpriority="high" decoding="async"></figure>')


def rels(lang, path):
    """(root prefix, language home, EN page link, AR page link) for a page at <path>/."""
    up = "../" * (path.count("/") + 1)
    return (up if lang == "en" else up + "../"), up, ("./" if lang == "en" else f"{up}../{path}/"), ("./" if lang == "ar" else f"{up}ar/{path}/")


def trail_crumbs(lang, home, trail):
    links = "".join(f'<li><a href="{h}">{bidi(t) if lang == "ar" else t}</a></li>' for t, h in trail[:-1])
    last = bidi(trail[-1][0]) if lang == "ar" else trail[-1][0]
    return f'<nav class="crumbs" aria-label="{UI[lang]["crumbs"]}"><ol>{links}<li><span aria-current="page">{last}</span></li></ol></nav>'


def hero_html(lang, c, item, home, P, v, trail):
    B = (lambda t: bidi(t)) if lang == "ar" else (lambda t: t)
    u = UI[lang]
    return f"""
<section class="section page-hero guide-hero" data-theme="dark" aria-labelledby="page-title">
  <div class="wrap page-hero__grid">
    <div class="page-hero__copy">
      {trail_crumbs(lang, home, trail)}
      <span class="label">{B(c["label"])}</span>
      <h1 id="page-title">{B(c["h1"])}</h1>
      <div class="answer"><strong class="answer__label">{u["answer"]}</strong><p>{B(c["answer"])}</p></div>
      <p class="guide-meta">{u["updated"]}: <time datetime="{TODAY}">{u["date"]}</time> · {u["by"]}</p>
    </div>
    {hero_figure(item, c, P, v)}
  </div>
</section>
"""


def cta_section(lang, c, href, external=False):
    icon = WA_ICON if external else ARROW
    attrs = ' target="_blank" rel="noopener"' if external else ""
    B = (lambda t: bidi(t)) if lang == "ar" else (lambda t: t)
    return f"""
<section class="section" data-theme="dark" aria-labelledby="end-title">
  <div class="wrap cta-band">
    <div>
      <h2 class="h2" id="end-title">{B(c["cta_h2"])}</h2>
      <p class="lead">{B(c["cta_p"])}</p>
    </div>
    <div class="cta-band__actions">
      <a class="btn btn--lime" href="{href}"{attrs}><span class="btn__label">{B(c["cta"])}</span><span class="btn__icon" aria-hidden="true">{icon}</span></a>
    </div>
  </div>
</section>
"""


def write_page(lang, path, out):
    full = os.path.join(SITE, "" if lang == "en" else "ar", path, "index.html")
    os.makedirs(os.path.dirname(full), exist_ok=True)
    open(full, "w", encoding="utf-8").write(out)
    return full


def breadcrumb_ld(graph, lang, page, trail_abs):
    for n in graph:
        if n["@type"] == "BreadcrumbList":
            n["itemListElement"] = [{"@type": "ListItem", "position": i + 1, "name": plain(t), "item": h} for i, (t, h) in enumerate(trail_abs)]


def article_ld(page, lang, c, used):
    return {"@type": "Article", "@id": page + "#article", "headline": plain(c["h1"]), "description": c["desc"], "inLanguage": lang,
            "image": [D + "/og-image.jpg"], "datePublished": PUBLISHED, "dateModified": TODAY,
            "author": {"@id": D + "/#organization"}, "publisher": {"@id": D + "/#organization"},
            "mainEntityOfPage": {"@id": page + "#webpage"}, "citation": [SRC[k][1] for k in used]}


def article_page(item, lang, path, trail, cta_href=None):
    """Guide or brand page: answer-first hero, contents list, body, FAQ, sources, related, CTA."""
    c, u = item[lang], UI[lang]
    parts = shell_parts(lang)
    v = parts["v"]
    P, home, en_rel, ar_rel = rels(lang, path)
    page = url(lang, path)
    used = []
    body = blocks_html(c["blocks"], lang, home, used)
    faq = faq_block(c["faq"], lang, home, used)
    toc = "".join(f'<li><a href="#{b[1]}">{bidi(unlink(b[2])) if lang == "ar" else unlink(b[2])}</a></li>' for b in c["blocks"] if b[0] == "h2")
    trail_rel = [(u["home"], home)] + [(t, home + h) for t, h in trail] + [(c["crumb"], "")]
    main = (hero_html(lang, c, item, home, P, v, trail_rel) + f"""
<section class="section">
  <div class="wrap guide">
    <nav class="guide-toc" aria-label="{u["toc"]}"><p class="guide-toc__title">{u["toc"]}</p><ol>{toc}</ol></nav>
    <article class="guide-main prose">
      {body}
    </article>
  </div>
</section>
""" + faq + sources_section(used, lang) + related_section(item["related"], lang, home) + cta_section(lang, c, cta_href or f"{home}#quote"))
    graph = base_graph(lang, page, c["title"], c["desc"], c["crumb"])
    breadcrumb_ld(graph, lang, page, [(u["home"], url(lang))] + [(t, url(lang, h.rstrip("/"))) for t, h in trail] + [(c["crumb"], page)])
    graph.append(article_ld(page, lang, c, used))
    graph.append(faq_ld(c["faq"], lang, page))
    h = head(lang, P, c["title"], c["desc"], page, url("en", path), url("ar", path), parts, graph, og_type="article")
    return write_page(lang, path, wrap_page(lang, P, h, parts, main, home, en_rel, ar_rel, None))


def guide_page(g, lang):
    return article_page(g, lang, f'guides/{g["slug"]}', [(HUB[lang]["crumb"], "guides/")])


def brand_page(lang):
    return article_page(BRAND, lang, BRAND["slug"], [])


def hub_page(lang):
    c, u = HUB[lang], UI[lang]
    parts = shell_parts(lang)
    P, home, en_rel, ar_rel = rels(lang, HUB["slug"])
    page = url(lang, HUB["slug"])
    B = (lambda t: bidi(t)) if lang == "ar" else (lambda t: t)

    def grid(cards):
        return "\n".join(f'        <a class="feature feature--link" href="{h}"><h3>{B(t)}</h3><p>{B(d)}</p></a>' for h, t, d in cards)
    ppf = [(f'{g["slug"]}/', g[lang]["crumb"], g[lang]["card"]) for g in GUIDES if g["group"] == "ppf"]
    tint = [(f'{g["slug"]}/', g[lang]["crumb"], g[lang]["card"]) for g in GUIDES if g["group"] == "tint"]
    brand = [(link_url(k, home), t, d) for k, t, d in c["brand_cards"]]
    main = f"""
<section class="section page-hero guide-hero" data-theme="dark" aria-labelledby="page-title">
  <div class="wrap page-hero__grid">
    <div class="page-hero__copy">
      {crumbs(lang, home, c["crumb"])}
      <span class="label">{c["label"]}</span>
      <h1 id="page-title">{B(c["h1"])}</h1>
      <p class="lead">{B(c["lead"])}</p>
    </div>
  </div>
</section>

<section class="section" aria-labelledby="ppf-title">
  <div class="wrap">
    <div class="faq-head"><h2 class="h2" id="ppf-title">{B(c["ppf_h2"])}</h2></div>
    <div class="feature-grid">
{grid(ppf)}
    </div>
  </div>
</section>

<section class="section" data-theme="alt" aria-labelledby="tint-title">
  <div class="wrap">
    <div class="faq-head"><h2 class="h2" id="tint-title">{B(c["tint_h2"])}</h2></div>
    <div class="feature-grid">
{grid(tint)}
    </div>
  </div>
</section>

<section class="section" aria-labelledby="brand-title">
  <div class="wrap">
    <div class="faq-head"><h2 class="h2" id="brand-title">{B(c["brand_h2"])}</h2></div>
    <div class="feature-grid">
{grid(brand)}
    </div>
  </div>
</section>
"""
    graph = base_graph(lang, page, c["title"], c["desc"], c["crumb"])
    graph[0]["@type"] = ["WebPage", "CollectionPage"]
    graph[0]["mainEntity"] = {"@type": "ItemList", "itemListElement": [
        {"@type": "ListItem", "position": i + 1, "name": g[lang]["crumb"], "url": url(lang, f'guides/{g["slug"]}')} for i, g in enumerate(GUIDES)]}
    h = head(lang, P, c["title"], c["desc"], page, url("en", HUB["slug"]), url("ar", HUB["slug"]), parts, graph)
    return write_page(lang, HUB["slug"], wrap_page(lang, P, h, parts, main, home, en_rel, ar_rel, HUB["slug"]))


def dealer_form(lang, c, key):
    f = c["form"]
    opts = lambda items: "".join(f"<option>{i}</option>" for i in items)
    codes = "".join(f'<option value="{x}">{x}</option>' for x in ("+971", "+966", "+974", "+965", "+973", "+968"))
    def text(i, name, label, req=True, typ="text", extra="", cls="field"):
        return (f'<div class="{cls}"><input class="field__control" id="{i}" name="{name}" type="{typ}" placeholder=" "{extra}{" required" if req else ""}>'
                f'<label class="field__label" for="{i}">{label}</label>{CHECK}</div>')
    def sel(i, name, label, items):
        return (f'<div class="field field--select"><select class="field__control" id="{i}" name="{name}" required><option value="" selected disabled></option>{opts(items)}</select>'
                f'<label class="field__label" for="{i}">{label}</label>{CHECK}</div>')
    return f"""<form class="form" id="quoteForm" action="https://api.web3forms.com/submit" method="POST" data-endpoint="https://api.web3forms.com/submit" novalidate>
      <input type="hidden" name="access_key" value="{key}">
      <input type="hidden" name="subject" value="{f["subject"]}">
      <input type="hidden" name="from_name" value="TRORO GCC website">
      <input type="hidden" name="Language" value="{f["language"]}">
      <input type="checkbox" name="botcheck" tabindex="-1" autocomplete="off" class="sr-only" aria-hidden="true">
      {text("q-biz", "Business name", f["biz"], extra=' autocomplete="organization"', cls="field field--full")}
      {text("q-name", "Name", f["name"], extra=' autocomplete="name"')}
      {text("q-email", "email", f["email"], typ="email", extra=' autocomplete="email" inputmode="email"')}
      <div class="phone field--full"><div class="field field--select"><select class="field__control" id="q-code" name="Phone code" autocomplete="tel-country-code">{codes}</select><label class="field__label" for="q-code">{f["code"]}</label></div>
      {text("q-phone", "Phone", f["phone"], typ="tel", extra=' autocomplete="tel-national" inputmode="tel"')}</div>
      {sel("q-country", "Country", f["country"], f["countries"])}
      {sel("q-type", "Business type", f["type"], f["types"])}
      <div class="field field--full"><textarea class="field__control" id="q-msg" name="Message" placeholder=" " rows="4"></textarea><label class="field__label" for="q-msg">{f["msg"]}</label></div>
      <div class="form__actions">
        <button class="btn btn--black" type="submit"><span class="btn__label">{f["submit"]}</span><span class="btn__icon" aria-hidden="true">{ARROW}</span></button>
        <p class="form__note">{f["note"]}</p>
        <p class="form__note" data-form-status role="status" aria-live="polite"></p>
      </div>
      <div class="form__success" tabindex="-1">
        <h3 class="h3">{f["ok_h"]}</h3>
        <p>{f["ok_p"]}</p>
        <a class="form__fallback form__success-wa" href="https://wa.me/971509260313" target="_blank" rel="noopener" data-success-wa>{f["ok_wa"]}</a>
      </div>
    </form>"""


def dealer_page(lang):
    c, u = DEALER[lang], UI[lang]
    path = DEALER["slug"]
    parts = shell_parts(lang)
    v = parts["v"]
    P, home, en_rel, ar_rel = rels(lang, path)
    page = url(lang, path)
    used = []
    X = lambda t: expand(t, lang, home, used)
    key = re.search(r'name="access_key" value="([^"]+)"', read("index.html")).group(1)
    wa = f'https://wa.me/971509260313?text={__import__("urllib.parse").parse.quote(c["wa_text"])}'
    feats = "\n".join(f'        <article class="feature"><span class="feature__n">{i + 1:02d}</span><h3>{X(t)}</h3><p>{X(d)}</p></article>' for i, (t, d) in enumerate(c["why"]))
    main = (hero_html(lang, c, DEALER, home, P, v, [(u["home"], home), (c["crumb"], "")]) + f"""
<section class="section" aria-labelledby="why-title">
  <div class="wrap">
    <div class="faq-head"><h2 class="h2" id="why-title">{X(c["why_h2"])}</h2></div>
    <div class="feature-grid">
{feats}
    </div>
  </div>
</section>

<section class="section" data-theme="alt" aria-labelledby="range-title">
  <div class="wrap">
    <div class="faq-head"><h2 class="h2" id="range-title">{X(c["range_h2"])}</h2></div>
    {table_html(c["range_cols"], c["range"], c["range_note"], X)}
  </div>
</section>

<section class="section" id="quote" aria-labelledby="form-title">
  <div class="wrap two-col">
    <div class="faq-head"><h2 class="h2" id="form-title">{X(c["form_h2"])}</h2><p class="lead">{X(c["form_p"])}</p></div>
    {dealer_form(lang, c, key)}
  </div>
</section>
""" + faq_block(c["faq"], lang, home, used) + related_section(DEALER["related"], lang, home) + cta_section(lang, c, wa, external=True))
    graph = base_graph(lang, page, c["title"], c["desc"], c["crumb"])
    graph.append(faq_ld(c["faq"], lang, page))
    h = head(lang, P, c["title"], c["desc"], page, url("en", path), url("ar", path), parts, graph)
    return write_page(lang, path, wrap_page(lang, P, h, parts, main, home, en_rel, ar_rel, path))


SOCIAL = {"facebook": "https://www.facebook.com/p/TRORO-GCC-61583776184640/", "instagram": "https://www.instagram.com/troro_gcc/",
          "youtube": "https://www.youtube.com/@TRORO.I", "linkedin": "https://www.linkedin.com/company/trorointernational",
          "intl_instagram": "https://www.instagram.com/troro_international/"}
FOOTER_LINKS = {
    "en": [("guides/", "Guides"), ("troro-ppf/", "TRORO film specs"), ("ppf-distributor-uae/", "Dealers &amp; distributors")],
    "ar": [("guides/", "الأدلة"), ("troro-ppf/", "مواصفات أفلام <bdi>TRORO</bdi>"), ("ppf-distributor-uae/", "الوكلاء والموزعون")],
}


def sync_home(lang):
    """Homepage FAQ, JSON-LD and footer links come from the content files, so they can't drift."""
    p = "index.html" if lang == "en" else "ar/index.html"
    s = read(p)
    links = {"ppf": "paint-protection-film/", "tint": "window-tinting/", "quote": "#quote"}
    block = faq_html(HOME_FAQ[lang], lang, links) + f'\n        <p class="faq-more"><a class="link" href="guides/">{bidi(UI[lang]["more_guides"]) if lang == "ar" else UI[lang]["more_guides"]}</a></p>'
    s, n = re.subn(r'(<section class="section faq-sec".*?<div class="faq reveal">\n)(.*?)(\n\s*</div>)', lambda m: m.group(1) + block + m.group(3), s, count=1, flags=re.S)
    assert n == 1, "homepage FAQ block not found"

    m = re.search(r'(<script type="application/ld\+json">\s*)(\{.*?\})(\s*</script>)', s, re.S)
    data = json.loads(m.group(2))
    for node in data["@graph"]:
        t = node.get("@type")
        if t == "Organization":
            node["alternateName"] = ["TRORO", "Troro GCC", "TRORO Gulf"]
            node["legalName"] = "Manzee Global DWC LLC"
            node["brand"] = {"@type": "Brand", "name": "TRORO"}
            node["knowsAbout"] = ["Paint protection film", "PPF", "Window tint", "Car window film", "Heat rejection film", "Windshield protection film"]
            node["sameAs"] = [SOCIAL["instagram"], SOCIAL["facebook"]]
            node["parentOrganization"]["url"] = "https://trorointernational.com/"
            node["parentOrganization"]["sameAs"] = ["https://trorointernational.com/", SOCIAL["linkedin"], SOCIAL["youtube"], SOCIAL["intl_instagram"]]
        elif t == "WebSite":
            node["alternateName"] = ["TRORO", "TRORO GCC"]
        elif t == "FAQPage":
            node["mainEntity"] = faq_schema(HOME_FAQ[lang], lang, url(lang))["mainEntity"]
    s = s[:m.start(2)] + json.dumps(data, ensure_ascii=False, indent=1) + s[m.end(2):]

    if 'href="guides/"' not in s.split('<footer class="footer')[1]:
        add = "".join(f'\n        <a class="link" href="{h}">{t}</a>' for h, t in FOOTER_LINKS[lang])
        s, n = re.subn(r'(<a class="link" href="window-tinting/">[^\n]*</a>)', lambda m2: m2.group(1) + add, s, count=1)
        assert n == 1, "footer Explore links not found"
    if SOCIAL["facebook"] not in s.split('<footer class="footer')[1]:
        add = (f'\n        <a class="link" href="{SOCIAL["facebook"]}" target="_blank" rel="noopener">{"Facebook" if lang == "en" else "فيسبوك"}</a>'
               f'\n        <a class="link" href="{SOCIAL["youtube"]}" target="_blank" rel="noopener">{"YouTube" if lang == "en" else "يوتيوب"}</a>')
        s, n = re.subn(r'(<a class="link" href="https://www\.instagram\.com/troro_gcc/"[^\n]*</a>)', lambda m2: m2.group(1) + add, s, count=1)
        assert n == 1, "footer Instagram link not found"
    open(os.path.join(SITE, p), "w", encoding="utf-8").write(s)


def all_paths():
    return ["", "services", "paint-protection-film", "window-tinting", "troro-ppf", "ppf-distributor-uae", "guides"] + [f'guides/{g["slug"]}' for g in GUIDES] + ["privacy"]


def write_sitemap():
    out = ['<?xml version="1.0" encoding="UTF-8"?>', '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9" xmlns:xhtml="http://www.w3.org/1999/xhtml">']
    for path in all_paths():
        lastmod = "2026-11-04" if path == "privacy" else TODAY
        for lang in ("en", "ar"):
            out += ["  <url>", f"    <loc>{url(lang, path)}</loc>", f"    <lastmod>{lastmod}</lastmod>",
                    f'    <xhtml:link rel="alternate" hreflang="en" href="{url("en", path)}"/>',
                    f'    <xhtml:link rel="alternate" hreflang="ar" href="{url("ar", path)}"/>',
                    f'    <xhtml:link rel="alternate" hreflang="x-default" href="{url("en", path)}"/>', "  </url>"]
    out.append("</urlset>\n")
    open(os.path.join(SITE, "sitemap.xml"), "w", encoding="utf-8").write("\n".join(out))


def write_robots():
    bots = ["GPTBot", "OAI-SearchBot", "ChatGPT-User", "ClaudeBot", "Claude-SearchBot", "Claude-User", "PerplexityBot", "Perplexity-User",
            "Google-Extended", "Applebot-Extended", "Bingbot", "DuckAssistBot", "Meta-ExternalAgent"]
    txt = ("# TRORO GCC — https://trorogcc.com\n# Search engines and AI assistants are welcome to read and cite this site.\n"
           "User-agent: *\nAllow: /\n\n# Named so the intent is clear.\n" + "".join(f"User-agent: {b}\n" for b in bots) +
           "Allow: /\n\nSitemap: https://trorogcc.com/sitemap.xml\n# Site summary for AI assistants: https://trorogcc.com/llms.txt\n")
    open(os.path.join(SITE, "robots.txt"), "w", encoding="utf-8").write(txt)


def write_llms():
    facts = """> TRORO GCC supplies self-healing paint protection film (PPF) and heat-rejecting car window film (window tint) in the UAE, Saudi Arabia, Qatar, Kuwait, Bahrain and Oman. TRORO International is headquartered in London, and its PPF division launched in April 2017. In the GCC the brand is marketed by Manzee Global DWC LLC, Dubai South, UAE. TRORO GCC sells film only; independent shops fit it.

Key facts:
- Paint protection film: AX10 (190 µm, 10-year warranty, hydrophobic, heat self-healing, ΔE ≤1.2), AX7 Pro (200 µm, 7-year warranty, hydrophobic, heat self-healing, ΔE ≤1.5), AX5 (190 µm, 5-year warranty, clear gloss, hydrophilic, ΔE ≤1.5), AX3 Matte (190 µm), AX6 Black Gloss (220 µm), AX4 Matte Black (190 µm), Colour PPF (200 µm, hydrophobic). TPU films made with USA raw materials and USA Ashland adhesive.
- Window film: Premium GS Series (96% infrared rejected, 99% UV, 59% TSER, 2 mil), GS Premium (97% IR, 99% UV, 59% TSER, privacy package), Premium MQ Series (99% IR, 100% UV to 400 nm, 65% TSER, colour-stable 8+ years), MQ Premium (99.8% IR, 100% UV to 400 nm, 65% TSER). Also Sunroof Film and Windshield Film ZM Series.
- Prices: no public price list. Quotes via the form at https://trorogcc.com/#quote, WhatsApp +971 50 926 0313, or info@trorointernational.com.
- Trade supply for fitting shops and dealers: https://trorogcc.com/ppf-distributor-uae/
- Address: Manzee Global DWC LLC, Business Centre, 3rd Floor, Building A3, Business Park, Dubai South, PO Box 392128, UAE.
- Languages: English and Arabic.
- Profiles: https://www.instagram.com/troro_gcc/ and https://www.facebook.com/p/TRORO-GCC-61583776184640/ . Parent brand site: https://trorointernational.com/
"""
    core = [("Home", ""), ("TRORO PPF: range, specs, reviews, where to buy", "troro-ppf"), ("Paint protection film", "paint-protection-film"),
            ("Car window tint and heat rejection film", "window-tinting"), ("Our services", "services"), ("PPF distributor and trade supply", "ppf-distributor-uae"), ("All guides", "guides")]
    lines = ["# TRORO GCC", "", facts, "## Main pages"] + [f"- [{t}]({url('en', p)})" for t, p in core]
    lines += ["", "## Guides"] + [f"- [{g['en']['crumb']}]({url('en', 'guides/' + g['slug'])}): {g['en']['card']}" for g in GUIDES]
    lines += ["", "## Arabic pages"] + [f"- [{g['ar']['crumb']}]({url('ar', 'guides/' + g['slug'])})" for g in GUIDES]
    lines += [f"- [{t}]({url('ar', p)})" for t, p in [("الرئيسية", ""), ("أفلام حماية الطلاء", "paint-protection-film"), ("تظليل وعازل حراري", "window-tinting"), ("TRORO PPF", "troro-ppf"), ("الموزعون", "ppf-distributor-uae")]]
    lines += ["", "## Optional", "- [Full text summary for AI assistants](https://trorogcc.com/llms-full.txt)", "- [Privacy policy](https://trorogcc.com/privacy/)", ""]
    open(os.path.join(SITE, "llms.txt"), "w", encoding="utf-8").write("\n".join(lines))
    full = ["# TRORO GCC: full summary", "", facts]
    for g in [BRAND] + GUIDES:
        c = g["en"]
        path = BRAND["slug"] if g is BRAND else f"guides/{g['slug']}"
        full += [f"## {plain(c['h1'])}", url("en", path), "", plain(c["answer"]), ""]
        for q, a in c["faq"]:
            full += [f"Q: {plain(q)}", f"A: {plain(unlink(' '.join(a)))}", ""]
    open(os.path.join(SITE, "llms-full.txt"), "w", encoding="utf-8").write("\n".join(full))


if __name__ == "__main__":
    for lang in ("en", "ar"):
        sync_home(lang)
    for lang in ("en", "ar"):
        for key in ("ppf", "tint"):
            print("wrote", os.path.relpath(landing(key, lang), SITE))
        print("wrote", os.path.relpath(privacy(lang), SITE))
        print("wrote", os.path.relpath(services(lang), SITE))
        print("wrote", os.path.relpath(hub_page(lang), SITE))
        print("wrote", os.path.relpath(brand_page(lang), SITE))
        print("wrote", os.path.relpath(dealer_page(lang), SITE))
        for g in GUIDES:
            print("wrote", os.path.relpath(guide_page(g, lang), SITE))
    write_sitemap()
    write_robots()
    write_llms()
    open(os.path.join(SITE, INDEXNOW_KEY + ".txt"), "w").write(INDEXNOW_KEY)
    print("wrote sitemap.xml, robots.txt, llms.txt, llms-full.txt and the IndexNow key file")
