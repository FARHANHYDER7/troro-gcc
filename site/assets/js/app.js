/* ============================================================
   TRORO — interactions (vanilla, no dependencies)
   ============================================================ */
(() => {
  "use strict";

  const doc = document.documentElement;
  doc.classList.add("js");

  const $ = (s, r = document) => r.querySelector(s);
  const $$ = (s, r = document) => Array.from(r.querySelectorAll(s));
  const clamp = (v, a = 0, b = 1) => Math.min(b, Math.max(a, v));
  const easeInOut = t => (t < .5 ? 4 * t * t * t : 1 - Math.pow(-2 * t + 2, 3) / 2);
  const easeOut = t => 1 - Math.pow(1 - t, 3);
  const pad = n => String(n).padStart(2, "0");

  const reducedMQ = matchMedia("(prefers-reduced-motion: reduce)");
  const reduced = () => reducedMQ.matches;
  const DIR = doc.dir === "rtl" ? -1 : 1;
  const LANG = (doc.lang || "en").slice(0, 2);
  const I18N = (() => { try { return JSON.parse($("#i18n")?.textContent || "{}"); } catch { return {}; } })();
  const t = (k, fallback) => I18N[k] || fallback;
  const fmt = n => Math.round(n).toLocaleString("en-US");

  /* ---------- one rAF-coalesced scroll/resize loop ---------- */
  const scrollFns = [];
  const resizeFns = [];
  let scrollQueued = false;
  const runScroll = () => { scrollQueued = false; const vh = innerHeight; scrollFns.forEach(fn => fn(vh)); };
  const queueScroll = () => { if (!scrollQueued) { scrollQueued = true; requestAnimationFrame(runScroll); } };
  addEventListener("scroll", queueScroll, { passive: true });
  let resizeTimer;
  addEventListener("resize", () => {
    clearTimeout(resizeTimer);
    resizeTimer = setTimeout(() => { resizeFns.forEach(fn => fn()); queueScroll(); }, 120);
  });
  const onScroll = fn => scrollFns.push(fn);
  const onResize = fn => resizeFns.push(fn);

  const inView = (els, cb, opts = {}) => {
    const io = new IntersectionObserver(entries => {
      entries.forEach(e => {
        if (e.isIntersecting) { cb(e.target); if (!opts.repeat) io.unobserve(e.target); }
      });
    }, { threshold: opts.threshold ?? .18, rootMargin: opts.rootMargin ?? "0px 0px -8% 0px" });
    els.forEach(el => io.observe(el));
    return io;
  };

  /* ---------- language preference ---------- */
  (function language() {
    const KEY = "troro-lang";
    $$("a[data-lang]").forEach(a => a.addEventListener("click", () => {
      try { localStorage.setItem(KEY, a.dataset.lang); } catch {}
    }));
    try {
      const stored = localStorage.getItem(KEY);
      if (!stored || stored === LANG || sessionStorage.getItem("troro-lang-redirect")) return;
      const alt = $(`link[rel="alternate"][hreflang="${stored}"]`);
      if (!alt) return;
      sessionStorage.setItem("troro-lang-redirect", "1");
      // hreflang hrefs are absolute (https://trorogcc.com/…); keep only the path so previews
      // and test deploys switch language on their own host instead of jumping to the live site
      const path = new URL(alt.getAttribute("href"), location.href).pathname;
      location.replace(new URL(path, location.origin).href + location.hash);
    } catch {}
  })();

  /* ---------- nav: tone over dark sections, solid after hero, drawer ---------- */
  (function nav() {
    const nav = $(".nav");
    if (!nav) return;
    const burger = $(".nav__burger", nav);
    const hero = $(".hero");
    const darkSections = $$('[data-theme="dark"]');
    const line = 64;

    onScroll(() => {
      let dark = false;
      for (const s of darkSections) {
        const r = s.getBoundingClientRect();
        if (r.top <= line && r.bottom > line) { dark = true; break; }
      }
      const hr = hero ? hero.getBoundingClientRect() : null;
      const overHero = hr && hr.bottom > line;
      nav.dataset.tone = dark ? "dark" : "light";
      nav.classList.toggle("is-solid", !overHero);
    });

    const setOpen = open => {
      nav.classList.toggle("is-open", open);
      burger.setAttribute("aria-expanded", String(open));
      document.body.classList.toggle("no-scroll", open);
    };
    burger?.addEventListener("click", () => setOpen(!nav.classList.contains("is-open")));

    // "Products" dropdown: opens on hover (CSS) and on click/tap/keyboard (here)
    $$(".nav__dd", nav).forEach(dd => {
      const btn = $(".nav__dd-btn", dd);
      const set = open => { dd.classList.toggle("is-open", open); btn.setAttribute("aria-expanded", String(open)); };
      btn.addEventListener("click", e => { e.stopPropagation(); set(!dd.classList.contains("is-open")); });
      document.addEventListener("click", e => { if (!dd.contains(e.target)) set(false); });
      dd.addEventListener("keydown", e => { if (e.key === "Escape") { set(false); btn.focus(); } });
      dd.addEventListener("focusout", e => { if (!dd.contains(e.relatedTarget)) set(false); });
    });
    $$(".nav__drawer a", nav).forEach(a => a.addEventListener("click", () => setOpen(false)));
    addEventListener("keydown", e => { if (e.key === "Escape" && nav.classList.contains("is-open")) { setOpen(false); burger.focus(); } });
  })();

  /* ---------- scroll progress line ---------- */
  (function progress() {
    const bar = $(".progress");
    if (!bar) return;
    onScroll(vh => {
      const max = document.documentElement.scrollHeight - vh;
      bar.style.transform = `scaleX(${max > 0 ? clamp(scrollY / max) : 0})`;
    });
  })();

  /* ---------- reveals: blocks, lines, words, curtains, image scale ---------- */
  (function reveals() {
    $$("[data-stagger]").forEach(group => {
      $$(".reveal", group).forEach((el, i) => el.style.setProperty("--delay", `${i * 80}ms`));
    });
    $$(".lines").forEach(el => $$(".line > span", el).forEach((s, i) => s.style.setProperty("--i", i)));
    const targets = $$(".reveal, .lines, .scale-in, .stars, .step");
    const curtains = $$(".curtain");
    if (reduced()) { [...targets, ...curtains].forEach(el => el.classList.add("is-in")); return; }
    inView(targets, el => el.classList.add("is-in"));
    // a fully clipped element never intersects, so watch its parent instead
    const curtainFor = new Map(curtains.map(c => [c.parentElement, c]));
    inView([...curtainFor.keys()], parent => curtainFor.get(parent).classList.add("is-in"), { threshold: .12 });
  })();

  /* ---------- brand intro: lock scroll while it plays, once per session ---------- */
  const INTRO_MS = doc.classList.contains("is-intro") ? 1650 : 0;
  if (INTRO_MS) {
    doc.classList.add("is-intro-lock");
    try { sessionStorage.setItem("troro-intro", "1"); } catch {}
    setTimeout(() => doc.classList.remove("is-intro-lock"), INTRO_MS);
    setTimeout(() => doc.classList.remove("is-intro"), INTRO_MS + 900);
  }

  /* ---------- statement: words light up as it scrolls past ---------- */
  (function scrubWords() {
    const el = $("[data-scrub-words]");
    if (!el) return;
    const text = el.textContent.replace(/\s+/g, " ").trim();
    el.setAttribute("aria-label", text);
    el.textContent = "";
    const words = text.split(" ").map((word, i, arr) => {
      const w = document.createElement("span");
      w.className = "w";
      w.setAttribute("aria-hidden", "true");
      w.textContent = word;
      el.appendChild(w);
      if (i < arr.length - 1) el.appendChild(document.createTextNode(" "));
      return w;
    });
    if (reduced()) { words.forEach(w => w.classList.add("is-lit")); return; }
    let lit = -1;
    onScroll(vh => {
      const r = el.getBoundingClientRect();
      if (r.bottom < -vh || r.top > vh * 2) return;
      const p = clamp((vh * .82 - r.top) / (r.height + vh * .3));
      const n = Math.round(p * words.length);
      if (n === lit) return;
      lit = n;
      words.forEach((w, i) => w.classList.toggle("is-lit", i < n));
    });
  })();

  /* ---------- marquee: steady drift, faster while scrolling ---------- */
  (function marquee() {
    const root = $("[data-marquee]");
    if (!root) return;
    const track = $(".marquee__track", root);
    const group = $(".marquee__group", track);
    const fill = () => {
      $$(".marquee__group", track).slice(1).forEach(g => g.remove());
      const copies = Math.max(2, Math.ceil((innerWidth * 2) / Math.max(1, group.offsetWidth)) + 1);
      for (let i = 1; i < copies; i++) track.appendChild(group.cloneNode(true));
    };
    fill();
    onResize(fill);
    if (reduced()) return;

    let x = 0, last = 0, lastY = scrollY, boost = 0, visible = false, raf = 0;
    const loop = now => {
      const dt = Math.min(50, last ? now - last : 16);
      last = now;
      const dy = scrollY - lastY; lastY = scrollY;
      boost += (Math.min(40, Math.abs(dy)) * 0.9 - boost) * 0.08;
      const w = group.offsetWidth;
      x = (x + (0.05 + boost * 0.06) * dt) % w;
      track.style.transform = `translate3d(${-x * DIR}px,0,0)`;
      raf = visible ? requestAnimationFrame(loop) : 0;
    };
    new IntersectionObserver(([en]) => {
      visible = en.isIntersecting;
      if (visible && !raf) { last = 0; lastY = scrollY; raf = requestAnimationFrame(loop); }
    }).observe(root);
  })();

  /* ---------- intro aside: seal rotates with scroll, image drifts ---------- */
  (function introAside() {
    const aside = $(".intro__aside");
    if (!aside || reduced()) return;
    const ring = $(".seal__ring", aside);
    const img = $(".intro__media img", aside);
    onScroll(vh => {
      const r = aside.getBoundingClientRect();
      if (r.bottom < -100 || r.top > vh + 100) return;
      const k = clamp((vh - r.top) / (vh + r.height)) * 2 - 1;
      ring?.style.setProperty("--seal-rot", `${(scrollY * 0.18 * DIR).toFixed(1)}deg`);
      img?.style.setProperty("--py", `${(k * -26).toFixed(1)}px`);
    });
  })();

  /* ---------- blur-up images ---------- */
  $$(".media > img").forEach(img => {
    const done = () => { img.classList.add("is-loaded"); img.parentElement.classList.add("is-loaded"); };
    if (img.complete && img.naturalWidth) done(); else img.addEventListener("load", done, { once: true });
  });

  /* ---------- deferred posters: a video's poster image loads only when it nears the
     viewport (16 posters on the page were ~1.3 MB on first load otherwise) ---------- */
  (function deferredPosters() {
    const vids = $$("video[data-poster]");
    if (!vids.length) return;
    const give = v => {
      if (!v.dataset.poster) return;
      const src = v.dataset.poster;
      delete v.dataset.poster;
      const img = new Image();
      img.onload = () => v.closest(".media")?.classList.add("is-loaded");
      img.src = src;
      v.poster = src;
    };
    if (!("IntersectionObserver" in window)) { vids.forEach(give); return; }
    const io = new IntersectionObserver(es => es.forEach(e => { if (e.isIntersecting) { io.unobserve(e.target); give(e.target); } }), { rootMargin: "1200px 600px" });
    vids.forEach(v => io.observe(v));
  })();

  /* ---------- blur-up videos: same backdrop, cleared once a frame exists ---------- */
  $$(".media video").forEach(v => {
    const done = () => v.closest(".media")?.classList.add("is-loaded");
    if (v.readyState >= 2) done();
    else {
      v.addEventListener("loadeddata", done, { once: true });
      // a poster is a real frame too - drop the blur as soon as it paints
      if (v.poster) { const p = new Image(); p.onload = done; p.src = v.poster; }
    }
  });

  /* ---------- section videos: play only while visible ---------- */
  (function sectionVideos() {
    const vids = $$("video[data-inview]");
    if (!vids.length) return;
    const inView = new Set();
    const play = v => { if (inView.has(v) && !document.hidden && !reduced() && v.paused) v.play().catch(() => {}); };
    // load() (the warm-up below) cancels a play() fired in the same frame, e.g. when arriving
    // by a nav link, so retry once data arrives while the clip is still on screen
    vids.forEach(v => { v.muted = true; v.setAttribute("muted", ""); v.addEventListener("loadeddata", () => play(v)); v.addEventListener("canplay", () => play(v)); });
    const io = new IntersectionObserver(entries => {
      entries.forEach(({ target: v, isIntersecting }) => {
        if (isIntersecting) { inView.add(v); play(v); }
        else { inView.delete(v); v.pause(); }
      });
    }, { threshold: .25 });
    // self-heal anything on screen that stalled or was paused by the system
    setInterval(() => inView.forEach(play), 1500);
    vids.forEach(v => io.observe(v));

    // Fetch a clip a little before it scrolls into view, so it is ready to play when it
    // arrives instead of loading on sight (the main cause of "videos take time to load").
    const warmUp = v => { if (v.preload !== "auto") { v.preload = "auto"; if (v.readyState === 0) { try { v.load(); } catch (e) {} } } };
    if ("IntersectionObserver" in window) {
      const track = $(".films__track");
      const inTrack = v => track && track.contains(v);
      const warm = new IntersectionObserver(entries => entries.forEach(({ target: v, isIntersecting }) => {
        if (isIntersecting) { warm.unobserve(v); warmUp(v); }
      }), { rootMargin: "700px 0px" });
      vids.filter(v => !inTrack(v)).forEach(v => warm.observe(v));
      // film cards sit in a sideways carousel, clipped by it: once the carousel is near,
      // warm the cards just beyond the visible ones so swiping stays smooth
      if (track) {
        const near = new IntersectionObserver(([en]) => {
          if (!en.isIntersecting) return;
          near.disconnect();
          const side = new IntersectionObserver(entries => entries.forEach(({ target: v, isIntersecting }) => {
            if (isIntersecting) { side.unobserve(v); warmUp(v); }
          }), { root: track, rootMargin: "0px 110%" });
          vids.filter(inTrack).forEach(v => side.observe(v));
        }, { rootMargin: "700px 0px" });
        near.observe(track);
      }
    }
    // pause while the tab is hidden, and resume what's on screen when it comes back
    document.addEventListener("visibilitychange", () => { if (document.hidden) vids.forEach(v => v.pause()); else inView.forEach(play); });
  })();

  /* ============================================================
     HERO — pinned stage; scroll sets the clip position,
     cursor travel nudges it forward, both eased in rAF
     ============================================================ */
  (function hero() {
    const hero = $(".hero");
    if (!hero) return;
    const stage = $(".hero__stage", hero);
    const card = $(".hero__card", hero);
    const video = $("video", card);
    const lines = $$(".hero__title .line > span", hero);
    const fades = $$(".hero__intro, .hero__region", hero);
    const hint = $(".hero__hint", hero);
    const specs = $$(".spec", hero);
    const desktopMQ = matchMedia("(min-width: 901px)");

    const ready = () => {
      hero.classList.add("is-ready");
      setTimeout(() => hero.classList.add("is-settled"), 1500);
    };
    Promise.race([document.fonts?.ready || Promise.resolve(), new Promise(r => setTimeout(r, 900))])
      .then(() => setTimeout(() => requestAnimationFrame(ready), INTRO_MS ? INTRO_MS - 250 : 0));

    // data saver or a slow connection: keep the static poster hero and never download the clip
    const conn = navigator.connection || {};
    const lite = conn.saveData === true || /(^|-)(2g|3g)$/.test(conn.effectiveType || "");
    if (reduced() || lite || !video) return;

    hero.classList.add("is-scrub");
    // phones get a lighter cut of the same clip: 720p, still every frame a keyframe so it scrubs
    const heroSrc = $("source[data-src-mobile]", video);
    if (heroSrc) heroSrc.src = desktopMQ.matches ? (heroSrc.dataset.src || heroSrc.getAttribute("src")) : heroSrc.dataset.srcMobile;
    video.muted = true;
    // the poster paints first; the clip (several MB) is fetched only once the page has loaded,
    // or as soon as the visitor starts scrolling / moving the cursor, whichever comes first
    let started = false;
    const startVideo = () => {
      if (started) return;
      started = true;
      video.preload = "auto";
      if (video.readyState === 0) video.load();
    };
    if (document.readyState === "complete") setTimeout(startVideo, 200);
    else addEventListener("load", () => setTimeout(startVideo, 200), { once: true });
    ["scroll", "pointermove", "touchstart", "keydown"].forEach(ev => addEventListener(ev, startVideo, { once: true, passive: true }));
    setTimeout(startVideo, 4000);

    const CONFIG = { introEnd: .38, scaleEnd: .72, specsStart: .56, specsSpan: .24, cursorPxPerClip: 2600, touchPxPerClip: 1400, smoothingMs: 45 };

    let duration = 0, progress = 0, nudge = 0, current = 0, target = 0;
    let lastX = null, lastY = null, rafId = 0, lastFrame = 0, s0 = .64, visible = true;

    const pingPong = (time, d) => {
      const period = d * 2, x = ((time % period) + period) % period;
      return x <= d ? x : period - x;
    };

    const measure = () => {
      const vh = innerHeight;
      const cardH = Math.min(vh, 1280);
      s0 = clamp((vh * .62) / cardH, .3, 1);
    };

    const readProgress = () => {
      const dist = hero.offsetHeight - stage.offsetHeight;
      return dist > 0 ? clamp(-hero.getBoundingClientRect().top / dist) : 0;
    };

    const renderVisuals = p => {
      const desktop = desktopMQ.matches;
      const a = clamp(p / CONFIG.introEnd);
      const e = easeInOut(clamp(p / CONFIG.scaleEnd));
      card.style.scale = desktop ? String(s0 + (1 - s0) * e) : "";
      const shift = (desktop ? 22 : 12) * a * DIR;
      if (lines[0]) { lines[0].style.translate = `${-shift}vw 0`; lines[0].style.opacity = String(1 - a); }
      if (lines[1]) { lines[1].style.translate = `${shift}vw 0`; lines[1].style.opacity = String(1 - a); }
      if (p > 0 && !hero.classList.contains("is-settled")) hero.classList.add("is-settled");
      if (hero.classList.contains("is-settled")) {
        const f = clamp(p / (CONFIG.introEnd * .8));
        fades.forEach(el => { el.style.opacity = String(1 - f); el.style.translate = `0 ${-f * 24}px`; el.style.visibility = f >= 1 ? "hidden" : ""; });
      }
      if (hint) hint.style.opacity = String(1 - clamp(p / .05));
      specs.forEach((s, i) => {
        const b = easeOut(clamp((p - CONFIG.specsStart - i * .05) / CONFIG.specsSpan));
        s.style.opacity = String(b);
        s.style.translate = `0 ${(1 - b) * 20}px`;
      });
    };

    const tick = now => {
      const dt = Math.min(64, lastFrame ? now - lastFrame : 16);
      lastFrame = now;
      const k = 1 - Math.exp(-dt / CONFIG.smoothingMs);
      current += (target - current) * k;
      if (Math.abs(target - current) < .0008) current = target;

      let needsSeek = false;
      if (duration) {
        const time = pingPong(current, duration - .04);
        needsSeek = Math.abs(video.currentTime - time) > .015;
        if (needsSeek && !video.seeking) video.currentTime = time;
      }
      if (visible && (current !== target || needsSeek)) rafId = requestAnimationFrame(tick);
      else { rafId = 0; lastFrame = 0; }
    };

    const kick = () => {
      target = progress * Math.max(0, duration - .04) + nudge;
      if (!rafId && visible) rafId = requestAnimationFrame(tick);
    };

    const onMeta = () => {
      duration = video.duration || 0;
      // prime frame decoding on iOS/Safari, then hand control to scroll + cursor
      const p = video.play();
      if (p) p.then(() => { video.pause(); kick(); }).catch(() => kick());
      else { video.pause(); kick(); }
    };
    if (video.readyState >= 1) onMeta(); else video.addEventListener("loadedmetadata", onMeta, { once: true });
    video.addEventListener("seeked", () => { if (!rafId) kick(); });
    video.addEventListener("play", () => { if (hero.dataset.primed) video.pause(); hero.dataset.primed = "1"; });

    stage.addEventListener("pointermove", e => {
      if (lastX !== null && duration) {
        const dx = e.clientX - lastX, dy = e.clientY - lastY;
        const perClip = e.pointerType === "mouse" ? CONFIG.cursorPxPerClip : CONFIG.touchPxPerClip;
        const travel = e.pointerType === "mouse" ? Math.hypot(dx, dy) : Math.abs(dx);
        nudge += travel * (duration / perClip);
        kick();
      }
      lastX = e.clientX; lastY = e.clientY;
    });
    const resetPointer = () => { lastX = lastY = null; };
    stage.addEventListener("pointerleave", resetPointer);
    stage.addEventListener("pointercancel", resetPointer);
    stage.addEventListener("pointerdown", e => { lastX = e.clientX; lastY = e.clientY; });

    new IntersectionObserver(([en]) => {
      visible = en.isIntersecting;
      if (visible) kick();
    }).observe(hero);

    onScroll(() => {
      progress = readProgress();
      renderVisuals(progress);
      kick();
    });
    onResize(() => { measure(); renderVisuals(readProgress()); });
    measure();
    progress = readProgress();
    renderVisuals(progress);
  })();

  /* ---------- counters: ease out, then a small settle ---------- */
  const settle = el => {
    if (reduced() || !el.animate) return;
    el.animate([{ scale: 1 }, { scale: 1.045 }, { scale: .992 }, { scale: 1 }], { duration: 560, easing: "cubic-bezier(.2,0,0,1)" });
  };
  const countTo = (el, to, { duration = 1400, suffix = "", onFrame } = {}) => {
    if (reduced()) { el.textContent = fmt(to) + suffix; onFrame?.(1); return; }
    const start = performance.now();
    const step = now => {
      const k = easeOut(clamp((now - start) / duration));
      el.textContent = fmt(to * k) + suffix;
      onFrame?.(k);
      if (k < 1) requestAnimationFrame(step); else settle(el);
    };
    requestAnimationFrame(step);
  };
  inView($$("[data-count]"), el => {
    const target = $(".num-val", el) || el;
    countTo(target, +el.dataset.count, { suffix: el.dataset.suffix || "" });
  }, { threshold: .6 });

  /* ---------- heat: thermal sweep tied to scroll (reversible) ---------- */
  (function thermal() {
    const el = $("[data-thermal]");
    if (!el) return;
    const num = $("[data-thermal-num]", el);
    const max = +(num?.dataset.value || 0);
    let last = -1;
    const set = p => {
      if (Math.abs(p - last) < .001) return;
      last = p;
      el.style.setProperty("--p", p.toFixed(4));
      if (num) num.textContent = fmt(max * p);
    };
    if (reduced()) { set(1); show(0); return; }
    onScroll(vh => {
      const r = el.getBoundingClientRect();
      if (r.bottom < -100 || r.top > vh + 100) return;
      const center = r.top + r.height / 2;
      set(easeInOut(clamp((vh * .92 - center) / (vh * .62))));
    });
  })();

  /* ============================================================
     SELF-HEALING CANVAS — scratch, shake, heat particles, glow
     ============================================================ */
  (function heal() {
    const stage = $("#healStage");
    const cv = $("#healCanvas");
    if (!stage || !cv) return;
    const ctx = cv.getContext("2d");
    const HOLD = 900, HEAL = 1700, GLOW = 700;
    let W = 0, H = 0, dpr = Math.min(2, devicePixelRatio || 1), base = null;
    let scratches = [], particles = [], last = null, rafId = 0, lastShake = 0, visible = false;

    const buildBase = () => {
      base = document.createElement("canvas");
      base.width = Math.round(W * dpr); base.height = Math.round(H * dpr);
      const b = base.getContext("2d");
      b.scale(dpr, dpr);
      let g = b.createLinearGradient(0, 0, W, H);
      g.addColorStop(0, "#2a2a31"); g.addColorStop(.45, "#141418"); g.addColorStop(1, "#0a0a0d");
      b.fillStyle = g; b.fillRect(0, 0, W, H);
      g = b.createLinearGradient(0, H, W, 0);
      g.addColorStop(.30, "rgba(255,255,255,0)"); g.addColorStop(.48, "rgba(255,255,255,.11)"); g.addColorStop(.58, "rgba(255,255,255,0)");
      b.fillStyle = g; b.fillRect(0, 0, W, H);
      b.globalCompositeOperation = "screen";
      [[.16, 1.4, .9], [.58, 2.2, .55], [.84, 1.1, .7]].forEach(([x, w, a]) => {
        const cx = W * x, half = 60 * w;
        const lg = b.createLinearGradient(cx - half, 0, cx + half, 0);
        lg.addColorStop(0, "rgba(210,215,230,0)");
        lg.addColorStop(.5, `rgba(210,215,230,${.1 * a})`);
        lg.addColorStop(1, "rgba(210,215,230,0)");
        b.fillStyle = lg; b.fillRect(cx - half, 0, half * 2, H);
      });
      b.globalCompositeOperation = "source-over";
      const rg = b.createRadialGradient(W / 2, H / 2, Math.min(W, H) * .2, W / 2, H / 2, Math.max(W, H) * .75);
      rg.addColorStop(0, "rgba(0,0,0,0)"); rg.addColorStop(1, "rgba(0,0,0,.5)");
      b.fillStyle = rg; b.fillRect(0, 0, W, H);
    };

    const size = () => {
      const r = stage.getBoundingClientRect();
      if (r.width < 1 || r.height < 1) return;
      W = r.width; H = r.height; dpr = Math.min(2, devicePixelRatio || 1);
      cv.width = Math.round(W * dpr); cv.height = Math.round(H * dpr);
      ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
      buildBase();
      draw(performance.now());
    };

    const emit = (s, density) => {
      if (reduced()) return;
      const len = Math.hypot(s.x2 - s.x1, s.y2 - s.y1);
      const n = Math.min(40, Math.ceil(len / density));
      for (let i = 0; i < n && particles.length < 900; i++) {
        const k = Math.random();
        particles.push({
          x: s.x1 + (s.x2 - s.x1) * k + (Math.random() - .5) * 4, y: s.y1 + (s.y2 - s.y1) * k,
          vx: (Math.random() - .5) * .3, vy: -(.35 + Math.random() * .8),
          age: 0, life: 900 + Math.random() * 900, r: 1.1 + Math.random() * 2.2,
          hue: 62 + Math.random() * 12
        });
      }
    };

    const draw = now => {
      if (!W || !H) return;
      ctx.clearRect(0, 0, W, H);
      if (base && base.width && base.height) ctx.drawImage(base, 0, 0, W, H);
      ctx.lineCap = "round";

      scratches = scratches.filter(s => {
        const age = now - s.t;
        const total = HOLD + HEAL + GLOW;
        if (age > total) return false;
        const healK = clamp((age - HOLD) / HEAL);
        const a = 1 - easeInOut(healK);

        if (a > 0) {
          ctx.globalCompositeOperation = "screen";
          ctx.strokeStyle = `rgba(170,180,210,${.42 * a})`; ctx.lineWidth = 8;
          ctx.beginPath(); ctx.moveTo(s.x1, s.y1); ctx.lineTo(s.x2, s.y2); ctx.stroke();
          ctx.strokeStyle = `rgba(255,255,255,${.95 * a})`; ctx.lineWidth = 2.2;
          ctx.beginPath(); ctx.moveTo(s.x1, s.y1); ctx.lineTo(s.x2, s.y2); ctx.stroke();
        }
        if (healK > 0) {
          const glowK = age < HOLD + HEAL ? Math.sin(healK * Math.PI * .5) : 1 - clamp((age - HOLD - HEAL) / GLOW);
          ctx.globalCompositeOperation = "lighter";
          ctx.strokeStyle = `rgba(238,255,91,${.22 * glowK})`; ctx.lineWidth = 22;
          ctx.beginPath(); ctx.moveTo(s.x1, s.y1); ctx.lineTo(s.x2, s.y2); ctx.stroke();
          ctx.strokeStyle = `rgba(246,255,190,${.5 * glowK})`; ctx.lineWidth = 5;
          ctx.beginPath(); ctx.moveTo(s.x1, s.y1); ctx.lineTo(s.x2, s.y2); ctx.stroke();
          if (!s.e1 && healK > .04) { s.e1 = true; emit(s, 6); }
          if (!s.e2 && healK > .45) { s.e2 = true; emit(s, 10); }
        }
        return true;
      });

      if (particles.length) {
        ctx.globalCompositeOperation = "lighter";
        particles = particles.filter(p => {
          p.age += 16;
          if (p.age > p.life) return false;
          p.x += p.vx; p.y += p.vy; p.vy *= .995; p.vx += (Math.random() - .5) * .02;
          const k = p.age / p.life;
          const alpha = (k < .15 ? k / .15 : 1 - (k - .15) / .85) * .95;
          ctx.fillStyle = `hsla(${p.hue},100%,${66 + (1 - k) * 18}%,${alpha})`;
          ctx.beginPath(); ctx.arc(p.x, p.y, p.r * (1 - k * .5), 0, Math.PI * 2); ctx.fill();
          return true;
        });
      }
      ctx.globalCompositeOperation = "source-over";
    };

    const loop = now => {
      draw(now);
      if (visible && (scratches.length || particles.length)) rafId = requestAnimationFrame(loop);
      else rafId = 0;
    };
    const start = () => { if (!rafId && visible) rafId = requestAnimationFrame(loop); };

    const point = e => { const r = stage.getBoundingClientRect(); return { x: e.clientX - r.left, y: e.clientY - r.top }; };
    const shake = () => {
      const now = performance.now();
      if (reduced() || now - lastShake < 380) return;
      lastShake = now;
      stage.classList.remove("is-shaking");
      void stage.offsetWidth;
      stage.classList.add("is-shaking");
    };
    const addScratch = p => {
      if (last) {
        const d = Math.hypot(p.x - last.x, p.y - last.y);
        if (d < 2) return;
        if (performance.now() - (last.t || 0) > 260) shake();
        scratches.push({ x1: last.x, y1: last.y, x2: p.x, y2: p.y, t: performance.now() });
        stage.classList.add("is-touched");
        start();
      }
      last = { ...p, t: performance.now() };
    };

    // Touch: the panel allows vertical panning (touch-action: pan-y), so a vertical swipe
    // scrolls the page and the browser cancels the pointer. A drag only scratches once it
    // has clearly gone sideways; mouse and pen behave as before.
    let down = false, axis = null, sx = 0, sy = 0;
    stage.addEventListener("pointerdown", e => {
      down = true; sx = e.clientX; sy = e.clientY;
      axis = e.pointerType === "touch" ? null : "x";
      last = { ...point(e), t: 0 };
      if (e.pointerType !== "touch") stage.setPointerCapture?.(e.pointerId);
    });
    stage.addEventListener("pointermove", e => {
      if (e.pointerType === "mouse" && !down) { addScratch(point(e)); return; }
      if (!down) return;
      if (axis === null) {
        const dx = Math.abs(e.clientX - sx), dy = Math.abs(e.clientY - sy);
        if (dx < 6 && dy < 6) return;
        axis = dx > dy ? "x" : "y";
        if (axis === "y") { down = false; last = null; return; }
        last = { ...point(e), t: 0 };
      }
      addScratch(point(e));
    });
    const up = () => { down = false; last = null; };
    stage.addEventListener("pointerup", up);
    stage.addEventListener("pointercancel", up);
    stage.addEventListener("pointerleave", () => { if (!down) last = null; });
    $("#healReset")?.addEventListener("click", () => { scratches = []; particles = []; draw(performance.now()); });

    new IntersectionObserver(([en]) => { visible = en.isIntersecting; if (visible) start(); }).observe(stage);
    onResize(size);
    size();
  })();

  /* ============================================================
     FILMS SLIDER — native scroll-snap + drag + buttons + keys
     ============================================================ */
  (function films() {
    const track = $(".films__track");
    if (!track) return;
    const cards = $$(".film-card", track);
    const prev = $("[data-films-prev]");
    const next = $("[data-films-next]");
    const count = $("[data-films-count]");
    const hoverMQ = matchMedia("(hover: hover) and (min-width: 721px)");

    const stepSize = () => cards[0].getBoundingClientRect().width + parseFloat(getComputedStyle(track).columnGap || 16);
    const maxScroll = () => track.scrollWidth - track.clientWidth;
    const index = () => clamp(Math.round(Math.abs(track.scrollLeft) / stepSize()), 0, cards.length - 1);

    const bar = $(".films__progress i");
    const update = () => {
      const pos = Math.abs(track.scrollLeft);
      if (bar) bar.style.setProperty("--fp", clamp((pos + track.clientWidth) / track.scrollWidth, .05, 1).toFixed(3));
      if (count) count.textContent = `${pad(index() + 1)} / ${pad(cards.length)}`;
      if (prev) prev.disabled = pos < 4;
      if (next) next.disabled = pos > maxScroll() - 4;
    };
    const go = delta => track.scrollBy({ left: delta * stepSize() * DIR, behavior: reduced() ? "auto" : "smooth" });
    prev?.addEventListener("click", () => go(-1));
    next?.addEventListener("click", () => go(1));
    track.addEventListener("scroll", () => requestAnimationFrame(update), { passive: true });
    track.addEventListener("keydown", e => {
      if (e.key !== "ArrowRight" && e.key !== "ArrowLeft") return;
      e.preventDefault();
      const visualNext = e.key === "ArrowRight" ? 1 : -1;
      go(visualNext * DIR);
    });

    let dragging = false, moved = false, startX = 0, startLeft = 0;
    track.addEventListener("pointerdown", e => {
      if (e.pointerType !== "mouse" || e.button !== 0) return;
      dragging = true; moved = false; startX = e.clientX; startLeft = track.scrollLeft;
    });
    addEventListener("pointermove", e => {
      if (!dragging) return;
      const dx = e.clientX - startX;
      if (!moved && Math.abs(dx) > 5) { moved = true; track.classList.add("is-dragging"); }
      if (moved) track.scrollLeft = startLeft - dx;
    });
    addEventListener("pointerup", () => {
      if (!dragging) return;
      dragging = false;
      if (!moved) return;
      track.classList.remove("is-dragging");
      track.scrollTo({ left: index() * stepSize() * DIR, behavior: reduced() ? "auto" : "smooth" });
    });
    track.addEventListener("click", e => { if (moved) { e.preventDefault(); e.stopPropagation(); moved = false; } }, true);

    const measureShift = () => {
      cards.forEach(card => {
        const specs = $(".film-card__specs", card);
        card.style.setProperty("--shift", hoverMQ.matches && specs ? `${specs.offsetHeight + 14}px` : "0px");
      });
    };
    onResize(() => { measureShift(); update(); });
    document.fonts?.ready.then(measureShift);
    measureShift();
    update();
  })();

  /* ---------- warranty: gauge 0 → 10 years ---------- */
  (function warranty() {
    const gauge = $("[data-gauge]");
    if (!gauge) return;
    const fill = $(".gauge__fill", gauge);
    const num = $("[data-gauge-num]");
    const years = +(num?.dataset.value || 10);
    const paint = k => { fill.style.transform = `scaleX(${k})`; };
    if (reduced()) { paint(1); if (num) num.textContent = years; return; }
    paint(0); if (num) num.textContent = "0";
    inView([gauge], () => {
      countTo(num, years, { duration: 1700, onFrame: paint });
    }, { threshold: .5 });
  })();

  /* ---------- process: rail draws itself with scroll ---------- */
  (function timeline() {
    const tl = $("[data-timeline]");
    if (!tl) return;
    const fill = $(".timeline__fill", tl);
    const steps = $$(".step", tl);
    const clips = $$(".process__clip");
    let shown = -1, want = -1;
    const apply = i => {
      const prev = shown >= 0 ? clips[shown] : null;
      shown = i;
      clips.forEach((v, k) => {
        const on = k === i;
        v.classList.toggle("is-active", on);
        if (on && !reduced()) v.play().catch(() => {}); else v.pause();
      });
      // the clip we are leaving stays solid underneath while the new one fades in,
      // so the cross-fade never shows the background through
      clips.forEach(v => { if (v !== prev) v.classList.remove("is-prev"); });
      if (prev && prev !== clips[i]) {
        prev.classList.add("is-prev");
        clearTimeout(prev._prevTimer);
        prev._prevTimer = setTimeout(() => prev.classList.remove("is-prev"), 800);
      }
    };
    // hold the clip that is already playing until the next one actually has a frame,
    // so stepping through never drops back to the blurred placeholder
    const show = i => {
      if (!clips.length || i === want) return;
      want = i;
      const next = clips[i];
      if (next.readyState >= 2) { apply(i); return; }
      next.preload = "auto";
      try { next.load(); } catch (e) {}
      next.addEventListener("loadeddata", () => { if (want === i) apply(i); }, { once: true });
    };
    // start fetching all four before the section reaches the viewport
    if (clips.length && "IntersectionObserver" in window) {
      const warm = new IntersectionObserver(entries => {
        if (!entries.some(e => e.isIntersecting)) return;
        clips.forEach(v => { if (v.preload !== "auto") { v.preload = "auto"; try { v.load(); } catch (e) {} } });
        warm.disconnect();
      }, { rootMargin: "900px 0px" });
      warm.observe(tl);
    }
    const set = p => {
      fill.style.transform = `scaleY(${p})`;
      const h = tl.offsetHeight;
      let active = 0;
      steps.forEach((s, i) => {
        const on = (s.offsetTop + 20) / h <= p + .001;
        s.classList.toggle("is-active", on);
        if (on) active = i;
      });
      show(active);
    };
    if (reduced()) { set(1); return; }
    onScroll(vh => {
      const r = tl.getBoundingClientRect();
      if (r.bottom < -200 || r.top > vh + 200) return;
      set(clamp((vh * .62 - r.top) / r.height));
    });
  })();

  /* ---------- sticky CTA: after the hero, hidden near the form/footer ---------- */
  (function stickyCta() {
    const cta = $(".sticky-cta");
    if (!cta) return;
    const hero = $(".hero");
    const hideZones = $$("#quote, .footer");
    onScroll(vh => {
      const pastHero = hero ? hero.getBoundingClientRect().bottom < vh * .35 : scrollY > vh;
      const inZone = hideZones.some(z => { const r = z.getBoundingClientRect(); return r.top < vh * .85 && r.bottom > 0; });
      const show = pastHero && !inZone;
      cta.classList.toggle("is-visible", show);
      cta.toggleAttribute("inert", !show);
    });
  })();

  /* ---------- carry a chosen film into the quote form (film details sheet + price guide) ---------- */
  const FORM_FILM = { gs: "Premium GS Series", mq: "Premium MQ Series", sunroof: "Sunroof Film", windshield: "Windshield Film ZM Series" };
  const WINDOW_FILMS = ["gs", "mq", "sunroof", "windshield"];
  const carryFilm = (key, name) => {
    const pick = (sel, wanted) => {
      const el = $(sel); if (!el) return;
      const o = Array.from(el.options).find(o => wanted.some(w => o.value === w || o.text.trim() === w));
      if (o) { el.value = o.value; el.dispatchEvent(new Event("change", { bubbles: true })); }
    };
    pick("#q-film", [name, FORM_FILM[key] || name]);
    pick("#q-product", [WINDOW_FILMS.includes(key) ? "Window film" : "Paint protection film"]);
  };
  const waBase = () => {
    const a = $('a[href*="wa.me/"]');
    return a ? a.getAttribute("href").split("?")[0] : "https://wa.me/971509260313";
  };

  /* ============================================================
     QUOTE FORM — floating labels, live checks, Web3Forms AJAX (WhatsApp fallback)
     ============================================================ */
  (function quoteForm() {
    const form = $("#quoteForm");
    if (!form) return;
    const endpoint = form.dataset.endpoint;
    const fields = $$(".field", form).filter(f => $(".field__control", f));
    const emailRe = /^[^\s@]+@[^\s@]+\.[^\s@]{2,}$/;

    const check = (field, show) => {
      const c = $(".field__control", field);
      const val = c.value.trim();
      let msg = "";
      if (c.required && !val) msg = t("required", "Please fill this in.");
      else if (val && c.type === "email" && !emailRe.test(val)) msg = t("email", "Enter a valid email address.");
      else if (val && c.type === "tel" && (val.replace(/\D/g, "").length < 6 || val.replace(/\D/g, "").length > 14)) msg = t("phone", "Enter a valid phone number.");
      field.classList.toggle("is-valid", !msg && val !== "");
      let err = $(".field__error", field);
      if (show && msg) {
        field.classList.add("is-invalid");
        if (!err) {
          err = document.createElement("span");
          err.className = "field__error";
          err.id = `${c.id}-err`;
          field.appendChild(err);
        }
        err.textContent = msg;
        c.setAttribute("aria-invalid", "true");
        c.setAttribute("aria-describedby", err.id);
      } else if (!msg) {
        field.classList.remove("is-invalid");
        err?.remove();
        c.removeAttribute("aria-invalid");
        c.removeAttribute("aria-describedby");
      }
      return !msg;
    };

    fields.forEach(f => {
      const c = $(".field__control", f);
      c.addEventListener("input", () => check(f, f.classList.contains("is-invalid")));
      c.addEventListener("change", () => check(f, true));
      c.addEventListener("blur", () => { if (c.value.trim()) check(f, true); });
    });

    const btn = $("button[type=submit]", form);
    const btnLabel = btn ? $(".btn__label", btn) : null;
    const status = $("[data-form-status]", form);

    // if the email service can't take the request (offline, not activated yet, blocked),
    // offer the same request as a ready-to-send WhatsApp message so the lead isn't lost
    let fallback = null;
    const waMessage = () => {
      const lines = [t("quoteWaIntro", "Hi TRORO, I'd like a quote."), ""];
      fields.forEach(f => {
        const c = $(".field__control", f), lab = $(".field__label", f);
        if (!c || c.id === "q-code") return;
        let v = c.tagName === "SELECT" ? (c.selectedOptions[0]?.text || "") : c.value;
        if (c.id === "q-phone") v = `${$("#q-code", form)?.value || ""} ${v}`;
        if (v.trim()) lines.push(`${(lab?.textContent || c.name).replace(/\s*\(.*?\)\s*$/, "")}: ${v.trim()}`);
      });
      return `${waBase()}?text=${encodeURIComponent(lines.join("\n"))}`;
    };
    const showFallback = () => {
      if (!fallback) {
        fallback = document.createElement("a");
        fallback.className = "form__fallback"; fallback.target = "_blank"; fallback.rel = "noopener";
        status?.insertAdjacentElement("afterend", fallback);
      }
      fallback.textContent = t("waFallback", "Send this request on WhatsApp instead");
      fallback.href = waMessage();
      fallback.hidden = false;
    };

    form.addEventListener("submit", async e => {
      e.preventDefault();
      const results = fields.map(f => check(f, true));
      const firstBad = fields[results.indexOf(false)];
      if (firstBad) { $(".field__control", firstBad).focus(); return; }

      const idle = btnLabel?.textContent;
      if (btn) btn.disabled = true;
      if (btnLabel) btnLabel.textContent = t("sending", "Sending…");
      if (status) status.textContent = "";
      // put the chosen film in the email subject so the team sees it in the inbox list
      const subj = $('input[name="subject"]', form), film = $("#q-film", form);
      if (subj) {
        subj.dataset.base = subj.dataset.base || subj.value;
        subj.value = film && film.value ? `${subj.dataset.base} · ${film.value}` : subj.dataset.base;
      }
      if (fallback) fallback.hidden = true;
      // Email (Web3Forms -> info@trorointernational.com) is primary. If it fails or times out,
      // the visitor gets the same request ready to send on WhatsApp, so no lead is lost.
      const wa = waMessage();
      const ok = $("[data-success-wa]", form);
      if (ok) ok.href = wa;
      try {
        const ctl = "AbortController" in window ? new AbortController() : null;
        const timer = ctl ? setTimeout(() => ctl.abort(), 15000) : 0;
        const res = await fetch(endpoint, { method: "POST", headers: { Accept: "application/json" }, body: new FormData(form), signal: ctl?.signal });
        clearTimeout(timer);
        const json = await res.json().catch(() => ({}));
        if (!res.ok || json.success === false || String(json.success) === "false") throw new Error(json.message || res.status);
        form.classList.add("is-sent");
        $(".form__success", form)?.focus();
      } catch (err) {
        if (status) status.textContent = t("failed", "Something went wrong. Please try again, or message us on WhatsApp.");
        showFallback();
      } finally {
        if (btn) btn.disabled = false;
        if (btnLabel && idle) btnLabel.textContent = idle;
      }
    });
  })();

  /* ---------- newsletter ---------- */
  (function newsletter() {
    const form = $("#newsForm");
    if (!form) return;
    const msg = $("[data-news-status]");
    form.addEventListener("submit", async e => {
      e.preventDefault();
      const input = $("input[type=email]", form);
      if (!/^[^\s@]+@[^\s@]+\.[^\s@]{2,}$/.test(input.value.trim())) {
        msg.textContent = t("email", "Enter a valid email address.");
        input.focus();
        return;
      }
      msg.textContent = t("sending", "Sending…");
      try {
        const res = await fetch(form.dataset.endpoint, { method: "POST", headers: { Accept: "application/json" }, body: new FormData(form) });
        if (!res.ok) throw new Error();
        form.reset();
        msg.textContent = t("subscribed", "Thanks — you're on the list.");
      } catch {
        msg.textContent = t("failed", "Something went wrong. Please try again.");
      }
    });
  })();

  /* ============================================================
     CLIENT REVIEWS — one quote at a time. Advances every 7s while on
     screen; pauses on hover or focus; swipe or tap the dots to move.
     No auto-advance for people who have asked for reduced motion.
     ============================================================ */
  (function reviews() {
    const root = $("[data-reviews]");
    if (!root) return;
    const slides = $$("[data-review]", root);
    const dots = $$("[data-review-dot]");
    const prev = $("[data-reviews-prev]"), next = $("[data-reviews-next]");
    if (slides.length < 2) return;
    const area = root.closest(".reviews") || root;
    let i = 0, timer = 0, hold = false, inView = false;

    const show = (n, byUser) => {
      i = (n + slides.length) % slides.length;
      slides.forEach((el, k) => {
        const on = k === i;
        el.classList.toggle("is-active", on);
        if (on) el.removeAttribute("aria-hidden"); else el.setAttribute("aria-hidden", "true");
      });
      dots.forEach((d, k) => d.setAttribute("aria-current", String(k === i)));
      root.setAttribute("aria-live", byUser ? "polite" : "off");   // announce only what the visitor asked for
    };
    const stop = () => { clearInterval(timer); timer = 0; };
    const run = () => { stop(); if (inView && !hold && !reduced()) timer = setInterval(() => show(i + 1), 7000); };
    const go = n => { show(n, true); run(); };

    prev?.addEventListener("click", () => go(i - 1));
    next?.addEventListener("click", () => go(i + 1));
    dots.forEach((d, k) => d.addEventListener("click", () => go(k)));
    area.addEventListener("mouseenter", () => { hold = true; stop(); });
    area.addEventListener("mouseleave", () => { hold = false; run(); });
    area.addEventListener("focusin", () => { hold = true; stop(); });
    area.addEventListener("focusout", e => { if (!area.contains(e.relatedTarget)) { hold = false; run(); } });

    // swipe: a clearly sideways drag moves one quote; vertical swipes still scroll
    let sx = null, sy = 0;
    root.addEventListener("pointerdown", e => { sx = e.clientX; sy = e.clientY; });
    root.addEventListener("pointerup", e => {
      if (sx === null) return;
      const dx = e.clientX - sx, dy = e.clientY - sy; sx = null;
      if (Math.abs(dx) > 44 && Math.abs(dx) > Math.abs(dy) * 1.4) go(i + (dx < 0 ? 1 : -1) * DIR);
    });
    root.addEventListener("pointercancel", () => { sx = null; });

    new IntersectionObserver(([en]) => { inView = en.isIntersecting; if (inView) run(); else stop(); }, { threshold: .35 }).observe(area);
    document.addEventListener("visibilitychange", () => { if (document.hidden) stop(); else run(); });
    show(0, false);
  })();

  /* ============================================================
     BEFORE / AFTER — a drag slider. "Before" fills the stage, "after" sits
     on top, clipped from the handle to the right edge. Each side plays its full
     clip (dusty car / finished car) on a loop, only while on screen.
     ============================================================ */
  (function beforeAfter() {
    const stage = $("[data-ba-stage]");
    if (!stage) return;
    const handle = $(".ba__handle", stage);
    let pos = 50, dragging = false;
    const set = v => {
      pos = clamp(v, 0, 100);
      stage.style.setProperty("--pos", pos.toFixed(2) + "%");
      if (handle) { handle.setAttribute("aria-valuenow", String(Math.round(pos))); handle.setAttribute("aria-valuetext", Math.round(pos) + "%"); }
    };
    const fromX = x => { const r = stage.getBoundingClientRect(); set(((x - r.left) / r.width) * 100); };

    // horizontal drags move the handle; vertical swipes still scroll the page (touch-action: pan-y)
    stage.addEventListener("pointerdown", e => {
      if (e.button !== 0) return;
      dragging = true; stage.classList.add("is-dragging");
      try { stage.setPointerCapture(e.pointerId); } catch (err) {}
      if (e.pointerType === "mouse") fromX(e.clientX);   // touch: wait for a sideways drag, so a scroll never jumps it
    });
    stage.addEventListener("pointermove", e => { if (dragging) fromX(e.clientX); });
    const end = () => { dragging = false; stage.classList.remove("is-dragging"); };
    stage.addEventListener("pointerup", end);
    stage.addEventListener("pointercancel", end);
    stage.addEventListener("lostpointercapture", end);

    if (handle) handle.addEventListener("keydown", e => {
      const step = e.shiftKey ? 10 : 5;
      const k = { ArrowLeft: -step, ArrowDown: -step, ArrowRight: step, ArrowUp: step }[e.key];
      if (k !== undefined) { set(pos + k); e.preventDefault(); }
      else if (e.key === "Home") { set(0); e.preventDefault(); }
      else if (e.key === "End") { set(100); e.preventDefault(); }
    });

    const vids = $$(".ba__src", stage);
    let visible = false;
    // load() (the pre-fetch below) cancels a play() fired in the same frame, e.g. when
    // arriving by the nav link, so restart once data is in if the stage is still on screen
    const play = v => { if (visible && !reduced() && v.paused) v.play().catch(() => {}); };
    vids.forEach(v => { v.muted = true; v.addEventListener("loadeddata", () => play(v)); v.addEventListener("canplay", () => play(v)); });
    new IntersectionObserver(([en]) => {
      if (!en.isIntersecting) return;
      vids.forEach(v => { if (v.preload !== "auto") { v.preload = "auto"; if (v.readyState === 0) { try { v.load(); } catch (e) {} } } });
    }, { rootMargin: "900px 0px" }).observe(stage);
    new IntersectionObserver(([en]) => {
      visible = en.isIntersecting;
      vids.forEach(v => { if (visible) play(v); else v.pause(); });
    }).observe(stage);
    setInterval(() => vids.forEach(v => { if (v.readyState >= 2) play(v); }), 1000);   // self-heal a stalled start
    set(50);
  })();

  /* ============================================================
     PRICE GUIDE — starting prices in AED / SAR, read from
     assets/data/prices.json. Nothing appears until a film has a price.
     ============================================================ */
  /* ============================================================
     FILM DETAILS — tap a card: video, every spec, and a button
     that drops the film straight into the quote form
     ============================================================ */
  (function filmSheet() {
    const cards = $$(".film-card[data-film]");
    if (!cards.length) return;
    const PLUS = '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" aria-hidden="true"><path d="M12 5v14M5 12h14"/></svg>';
    const ARROW = '<svg class="arrow" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M5 12h14M13 6l6 6-6 6"/></svg>';
    const WA = '<svg viewBox="0 0 24 24" fill="currentColor" aria-hidden="true"><path d="M12.05 21.5a9.4 9.4 0 0 1-4.8-1.31l-.34-.2-3.57.93.95-3.48-.22-.36a9.43 9.43 0 0 1-1.45-5.03c0-5.21 4.24-9.45 9.46-9.45 2.52 0 4.9.99 6.68 2.77a9.4 9.4 0 0 1 2.77 6.69c0 5.21-4.24 9.44-9.47 9.44zm8.05-17.5A11.32 11.32 0 0 0 12.05.67C5.78.67.68 5.77.67 12.04c0 2 .52 3.96 1.52 5.69L.57 23.33l5.73-1.5a11.35 11.35 0 0 0 5.74 1.46c6.27 0 11.37-5.1 11.38-11.37 0-3.04-1.18-5.9-3.33-8.05z"/></svg>';

    const sheet = document.createElement("div");
    sheet.className = "film-sheet"; sheet.hidden = true;
    sheet.setAttribute("role", "dialog"); sheet.setAttribute("aria-modal", "true"); sheet.setAttribute("aria-labelledby", "film-sheet-title");
    sheet.innerHTML = `
      <div class="film-sheet__backdrop" data-close></div>
      <div class="film-sheet__panel">
        <button class="film-sheet__close" type="button" data-close aria-label="${t("filmClose", "Close")}">&times;</button>
        <figure class="film-sheet__media" data-media></figure>
        <div class="film-sheet__body">
          <span class="film-sheet__kind" data-kind></span>
          <h3 class="film-sheet__name" id="film-sheet-title"></h3>
          <p class="film-sheet__line" data-line></p>
          <dl class="film-sheet__specs" data-specs></dl>
          <div class="film-sheet__actions">
            <a class="btn btn--lime" href="#quote" data-quote><span class="btn__label">${t("filmQuote", "Get a quote for this film")}</span><span class="btn__icon" aria-hidden="true">${ARROW}</span></a>
            <a class="btn btn--outline" href="#" target="_blank" rel="noopener" data-wa><span class="btn__label">${t("filmWhatsApp", "Ask about it on WhatsApp")}</span><span class="btn__icon" aria-hidden="true">${WA}</span></a>
          </div>
        </div>
      </div>`;
    document.body.appendChild(sheet);
    const media = $("[data-media]", sheet), title = $("#film-sheet-title", sheet);
    let current = null, opener = null;

    const read = card => ({
      key: card.dataset.film,
      name: ($(".film-card__name", card)?.textContent || "").trim(),
      line: ($(".film-card__line", card)?.textContent || "").trim(),
      tag: ($(".film-card__tag", card)?.textContent || "").trim(),
      specs: $$(".film-card__specs > div", card).map(d => [$("dt", d)?.textContent.trim(), $("dd", d)?.textContent.trim()]),
      video: card.querySelector("video source")?.getAttribute("src"),
      poster: card.querySelector("video")?.getAttribute("poster") || card.querySelector("video")?.dataset.poster,
      label: card.querySelector("video")?.getAttribute("aria-label") || "",
    });

    const show = card => {
      const f = read(card);
      current = f; opener = $(".film-card__cta", card) || card;
      title.textContent = f.name;
      $("[data-kind]", sheet).textContent = WINDOW_FILMS.includes(f.key) ? t("filmWindow", "Window film") : t("filmPPF", "Paint protection film");
      $("[data-line]", sheet).textContent = f.line;
      $("[data-specs]", sheet).innerHTML = "";
      f.specs.forEach(([dt, dd]) => {
        const d = document.createElement("div");
        d.innerHTML = "<dt></dt><dd></dd>";
        $("dt", d).textContent = dt; $("dd", d).textContent = dd;
        $("[data-specs]", sheet).appendChild(d);
      });
      media.innerHTML = "";
      if (f.tag) { const tg = document.createElement("span"); tg.className = "film-sheet__tag"; tg.textContent = f.tag; media.appendChild(tg); }
      if (f.video) {
        const v = document.createElement("video");
        Object.assign(v, { muted: true, loop: true, playsInline: true, autoplay: !reduced(), preload: "auto" });
        v.setAttribute("muted", ""); v.setAttribute("playsinline", ""); v.setAttribute("aria-label", f.label);
        if (f.poster) v.poster = f.poster;
        v.src = f.video;
        media.appendChild(v);
        if (!reduced()) v.play().catch(() => {});
      } else if (f.poster) {
        const img = new Image(); img.src = f.poster; img.alt = f.label; media.appendChild(img);
      }
      $("[data-wa]", sheet).href = `${waBase()}?text=${encodeURIComponent(t("filmWaText", "Hi TRORO, I'd like a quote for {film}.").replace("{film}", f.name))}`;
      sheet.hidden = false; document.body.classList.add("has-sheet");
      $(".film-sheet__close", sheet).focus();
    };
    const hide = (restore = true) => {
      if (sheet.hidden) return;
      sheet.hidden = true; document.body.classList.remove("has-sheet");
      media.innerHTML = "";                              // stop and drop the clip
      if (restore && opener) opener.focus({ preventScroll: true });
      current = null;
    };

    cards.forEach(card => {
      const name = ($(".film-card__name", card)?.textContent || "").trim();
      // the card stays a real list item; a real button inside it carries focus and the keyboard,
      // and a tap anywhere on the card still opens the sheet
      const line = $(".film-card__line", card);
      if (line) line.insertAdjacentHTML("afterend", `<button type="button" class="film-card__cta" aria-haspopup="dialog" aria-label="${t("filmOpen", "View details")}: ${name}">${t("filmCta", "View details")}${ARROW}</button>`);
      card.addEventListener("click", e => { if (e.target.closest("a, button:not(.film-card__cta)")) return; show(card); });
    });

    sheet.addEventListener("click", e => {
      if (e.target.closest("[data-close]")) hide();
      if (e.target.closest("[data-quote]") && current) {
        carryFilm(current.key, current.name);
        hide(false);                                     // the link then scrolls to the form
        setTimeout(() => $("#q-name")?.focus({ preventScroll: true }), 900);
      }
    });
    addEventListener("keydown", e => {
      if (sheet.hidden) return;
      if (e.key === "Escape") hide();
      if (e.key === "Tab") {                             // keep focus inside the dialog
        const f = $$("button, a[href]", sheet).filter(x => x.offsetParent !== null);
        if (!f.length) return;
        if (e.shiftKey && document.activeElement === f[0]) { e.preventDefault(); f[f.length - 1].focus(); }
        else if (!e.shiftKey && document.activeElement === f[f.length - 1]) { e.preventDefault(); f[0].focus(); }
      }
    });
  })();

  (function priceGuide() {
    const cards = $$(".film-card[data-film]");
    const self = document.currentScript && document.currentScript.src;
    if (!cards.length || !self || !window.fetch) return;
    const PEG = 3.75 / 3.6725;                    // SAR per AED: both are pegged to the US dollar
    const ARROW = '<svg class="arrow" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M5 12h14M13 6l6 6-6 6"/></svg>';
    const store = { get: k => { try { return localStorage.getItem(k); } catch (e) { return null; } },
                    set: (k, v) => { try { localStorage.setItem(k, v); } catch (e) {} } };
    let cur = store.get("troro-cur") === "SAR" ? "SAR" : "AED";
    const fmt = (n, c) => {
      const num = Math.round(n).toLocaleString("en-US"), label = t(c, c);
      return I18N.curBefore === false ? `${num} ${label}` : `${label} ${num}`;
    };

    fetch(new URL("../data/prices.json", self).href, { cache: "no-store" })   // always the current file, never a cached one
      .then(r => (r.ok ? r.json() : null))
      .then(data => {
        const films = (data && data.films) || {};
        const priced = cards.map(card => {
          const e = films[card.dataset.film] || {};
          const aed = Number(e.aed);
          if (!(aed > 0)) return null;
          const sar = Number(e.sar) > 0 ? Number(e.sar) : Math.round(aed * PEG / 10) * 10;
          return { card, name: ($(".film-card__name", card) || {}).textContent || "", key: card.dataset.film, price: { AED: aed, SAR: sar } };
        }).filter(Boolean);
        if (!priced.length) return;                 // no prices yet: leave the page as it is
        build(priced);
      })
      .catch(() => {});

    function build(priced) {
      const sheet = document.createElement("div");
      sheet.className = "price-sheet"; sheet.hidden = true;
      sheet.setAttribute("role", "dialog"); sheet.setAttribute("aria-modal", "true"); sheet.setAttribute("aria-labelledby", "price-title");
      sheet.innerHTML = `
        <div class="price-sheet__backdrop" data-close></div>
        <div class="price-sheet__panel">
          <button class="price-sheet__close" type="button" data-close aria-label="${t("priceClose", "Close")}">&times;</button>
          <span class="label">${t("priceGuide", "Price guide")}</span>
          <h3 class="price-sheet__name" id="price-title"></h3>
          <p class="price-sheet__from"><small>${t("priceStarting", "Starting from")}</small><strong data-amount></strong></p>
          <div class="price-sheet__cur" role="group" aria-label="${t("priceCurrency", "Currency")}">
            <button type="button" data-cur="AED">${t("AED", "AED")}</button><button type="button" data-cur="SAR">${t("SAR", "SAR")}</button>
          </div>
          <p class="price-sheet__note">${t("priceNote", "")}</p>
          <a class="btn btn--lime" href="#quote" data-quote><span class="btn__label">${t("priceQuote", "Get an exact quote")}</span><span class="btn__icon" aria-hidden="true">${ARROW}</span></a>
        </div>`;
      document.body.appendChild(sheet);
      const amount = $("[data-amount]", sheet), title = $("#price-title", sheet);
      let open = null, opener = null;

      const pills = priced.map(item => {
        const pill = document.createElement("button");
        pill.type = "button"; pill.className = "film-card__price";
        const line = $(".film-card__line", item.card);
        (line || $(".film-card__stack", item.card)).insertAdjacentElement(line ? "afterend" : "beforeend", pill);
        pill.addEventListener("click", e => { e.stopPropagation(); show(item, pill); });
        return { item, pill };
      });
      const paint = () => {
        pills.forEach(({ item, pill }) => { pill.textContent = `${t("priceFrom", "From")} ${fmt(item.price[cur], cur)}`; });
        $$("[data-cur]", sheet).forEach(b => b.setAttribute("aria-pressed", String(b.dataset.cur === cur)));
        if (open) amount.textContent = fmt(open.price[cur], cur);
      };
      const show = (item, from) => {
        open = item; opener = from;
        title.textContent = item.name;
        paint();
        sheet.hidden = false; document.body.classList.add("has-sheet");
        $(".price-sheet__close", sheet).focus();
      };
      const hide = () => {
        if (sheet.hidden) return;
        sheet.hidden = true; document.body.classList.remove("has-sheet");
        opener && opener.focus(); open = null;
      };
      sheet.addEventListener("click", e => {
        if (e.target.closest("[data-close]")) hide();
        const c = e.target.closest("[data-cur]");
        if (c) { cur = c.dataset.cur; store.set("troro-cur", cur); paint(); }
        if (e.target.closest("[data-quote]")) {
          // carry the film into the enquiry form
          if (open) carryFilm(open.key, open.name.trim());
          hide();
        }
      });
      addEventListener("keydown", e => { if (e.key === "Escape") hide(); });
      paint();
    }
  })();

  queueScroll();
})();
