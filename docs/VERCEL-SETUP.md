# Connecting this repo to Vercel — one-time setup

After this, pushing to `main` deploys trorogcc.com automatically. Until then the
site keeps running exactly as it does now, deployed by CLI.

## Who can do this

The Vercel team **`troro1` belongs to the client**, so the hosting is already in
their hands — one less thing to transfer. Connecting a Git repository authorizes the
Vercel GitHub App, which only someone signed in to that team can grant.

So this is done **either**:

- **by the client**, following this page, **or**
- **by the agency**, after the client adds them to the `troro1` team as a *Member*
  (Vercel → Settings → Members → Invite). That is the better arrangement if the
  agency is staying on for maintenance, because it means no shared passwords.

Either way the GitHub repository has to be reachable by that account — invite them
as a collaborator on `FARHANHYDER7/troro-gcc`, or transfer the repository to them.

The live site is **not touched** until step 4. Steps 1–3 are safe.

---

## What's already true

| | |
|---|---|
| Repository | `FARHANHYDER7/troro-gcc` (private) |
| Vercel team | `troro1` |
| Vercel project | `troro-vercel` — the one serving trorogcc.com today |

---

## 1. Connect the repository

Vercel dashboard → team **troro1** → project **troro-vercel** →
**Settings → Git → Connect Git Repository**.

Choose GitHub, authorize the Vercel app if prompted, and pick
**FARHANHYDER7/troro-gcc**.

Connecting alone does not deploy anything.

## 2. Set the root directory — the one setting that matters

**Settings → Build and Deployment → Root Directory → `site`**

> ### ⚠️ Get this right or the site breaks
> The repo keeps the website in `site/` and the build tooling beside it. Without
> this setting Vercel serves the repository root — visitors would get a directory
> with a README instead of the homepage.

While you're on that screen:

| Setting | Value |
|---|---|
| Framework Preset | **Other** |
| Build Command | **empty** (override off) |
| Output Directory | **empty** (override off) |
| Install Command | **empty** (override off) |
| Node.js Version | irrelevant — nothing is built |

There is no build step. Vercel serves the files as they are.

`site/vercel.json` supplies the headers, caching and `trailingSlash` — Vercel reads
it from inside the root directory, so it is already in the right place.

## 3. Test on a preview URL before production

Don't push to `main` first. Prove it on a branch:

```bash
git checkout -b deploy-test
git commit --allow-empty -m "Test the Vercel Git connection"
git push -u origin deploy-test
```

Vercel builds a **preview** at its own URL. Open it and check:

- [ ] Homepage loads with the hero video
- [ ] `/ar/` loads and reads right-to-left
- [ ] `/guides/best-ppf-uae/` loads
- [ ] `/services/` loads
- [ ] `/sitemap.xml` returns XML, not a 404
- [ ] Scroll the hero — the car video scrubs with the scroll
- [ ] A URL without a trailing slash (`/services`) redirects to `/services/`

If the preview is wrong, **the live site is still fine.** Fix the root directory and
push again.

## 4. Go live

Once the preview checks out:

```bash
git checkout main
git branch -D deploy-test
git push origin --delete deploy-test
git push origin main
```

That deploy goes to production. Then confirm on the real domain:

```bash
curl -sI https://trorogcc.com/ | head -1                      # 200
curl -sI https://www.trorogcc.com/ | grep -i location          # 308 → apex
curl -s https://trorogcc.com/sitemap.xml | head -2             # XML
curl -sI https://trorogcc.com/services | grep -i location      # → /services/
```

Nothing about DNS changes. The domain stays pointed at the same Vercel project —
only the way deploys reach it changes.

## 5. Afterwards

```bash
python3 tools/ping_indexnow.py
```

The old CLI route (`npx vercel deploy --prod`) still works as a fallback, but once
Git is connected, pushing is the way. Deploying both ways invites confusion about
which version is live.

---

## If something goes wrong

**Vercel → Deployments → the last good one → Promote to Production.** The site is
back in about ten seconds. Then fix the repo and push again.

Every previous deploy stays available, so there is no state to lose.
