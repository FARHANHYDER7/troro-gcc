# Content rules

Constraints on the site's wording. Some come from regional law, some from what the
TRORO brochure actually supports. Several were mistakes that have already been made
and corrected once — please don't reintroduce them.

Read this before changing any claim, figure or FAQ answer.

---

## 1. TRORO GCC sells film. It does not fit it.

Independent shops and dealers do the installation. The copy carries **no** fitting
steps, no "our skilled technicians", no "how to get it fitted". Buyer's guides
("which film is right for you") replaced that content deliberately.

The only remaining mentions of installation are inside **two real customer reviews**
(Khalid and Omar). Those can't be reworded — see §5.

## 2. Product claims come from the brochure, and nowhere else

| Claim | Status |
|---|---|
| TRORO specs, warranty lengths, film grades | **Brochure only.** Don't widen them. |
| Colour PPF is **hydrophobic** | ✅ supported |
| Colour PPF is **self-healing** | ❌ **No source says this.** Never claim it. |
| "Up to 99% of UV blocked" | ✅ current approved wording |
| Heat rejection figures | Keep the brochure's own numbers and phrasing |

## 3. Prices

Figures quoted from outside sources are **other shops' fitted market ranges in the
region — not TRORO prices.** They must always stay labelled that way.

The on-site price guide is **hidden** (`prices set for: none`). Don't publish TRORO
prices without written sign-off from Manzee Global.

## 4. Regional law — the part most likely to cause real harm

### Windshield film

> **Kuwait and Bahrain ban film on the windshield.**
> An earlier version of the FAQ answered "Yes" to whether film can be applied to a
> windshield. That was wrong and is fixed. **Never reintroduce it.**

### Window tint limits

Each country words its rule differently, and the terms are **not interchangeable**:

- *tint level*, *darkness*, *visibility* and *VLT* measure different things
- so each country's section keeps **its own government's phrasing**, not a
  normalised number

Don't "tidy" these into one consistent format. The inconsistency is the point.

Before changing any tint-law date or figure, re-check
`tools/content/guide_sources.py` — every outside fact is sourced there, and the
source is rendered into the page's Sources list and its `Article.citation`.

**Bahrain:** the most recent report available is from **2024**. Don't imply newer.

## 5. Customer reviews

The ten supplied reviews are **real and used with the customers' permission**. Five
are on the site.

- **Never alter a real review's wording.**
- Translating for the Arabic page is fine, and is labelled as a translation.
- Only swap which reviews appear if the client asks.

## 6. Arabic

- Saudi searchers use **"عازل حراري"** as well as **"تظليل"**. Keep both — dropping
  either loses real search traffic.
- Latin text inside Arabic copy is wrapped in `<bdi>` automatically by `bidi()` in
  the build. Don't hand-wrap it.
- Arabic pages are genuine translations, not machine output. Keep that standard.

## 7. Citations

In the content files:

- `{s:key|text}` — links an outside source and adds it to the page's Sources list
  and `Article.citation`
- `{l:key#frag|text}` — an internal link

Every outside fact should carry a `{s:…}`. If you can't source it, don't state it.
