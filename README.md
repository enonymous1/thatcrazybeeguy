# That Crazy Bee Guy!

Rebuild of [thatcrazybeeguy.com](https://www.thatcrazybeeguy.com/) —
honey bees, hives, gear, and swarm/nest removal from Jim Lyons in
Springfield, Ohio. Flask + Jinja2, frozen to a static site with
Frozen-Flask. No external requests: visuals are inline SVG/CSS, fonts are
system fonts.

**Status: v0.2.0 preview, prepped for a GitHub Pages demonstration.**
Home and Bees & Pre-Order are fully built; Shop, Services, Learn, and
About & Contact are real but lightweight. Every page carries a preview
banner: prices in `data/catalog.yaml` are drafts pending Jim's
confirmation, and forms validate but do not send yet. The current Wix
site is untouched; this demo does not replace it.

## Live demonstration (GitHub Pages)

Demo URL, live only after the first successful deploy:
<https://enonymous1.github.io/thatcrazybeeguy/>

The demo is a public preview with unconfirmed prices, so the frozen
output carries `noindex, nofollow` on every page plus a
`robots.txt` disallowing all crawlers. **Both come off at real
launch** (remove the robots meta in `templates/base.html` and the
`ROBOTS_TXT` write in `app.py`), along with the preview banner.

One-time setup (Justin):

1. Create the empty **public** repository `enonymous1/thatcrazybeeguy`
   on GitHub (no README/license/.gitignore — this repo brings its own).
   Public because GitHub Pages on a private repo may not be available
   on the current plan.
2. Extract the delivered zip fresh and push:
   `git push origin main` (origin is already preset).
3. In the repo, **Settings → Pages → Build and deployment → Source:
   GitHub Actions**.
4. If the first "Deploy demo to GitHub Pages" run happened before
   Pages was enabled and failed at deploy, re-run it from the Actions
   tab (or use its "Run workflow" button). Later pushes to `main`
   redeploy automatically.

## Commands

Install (Python >= 3.10):

```bash
python -m venv .venv
.venv/bin/pip install -e ".[dev]"
```

Run the preview (next free port from 5000, actual URL logged):

```bash
.venv/bin/thatcrazybeeguy serve
```

Build the static site into `build/` (relative URLs — works from a
local root or any subpath):

```bash
.venv/bin/thatcrazybeeguy freeze --out build
```

Build exactly what GitHub Pages serves (internal URLs prefixed with
the project-site subpath):

```bash
.venv/bin/thatcrazybeeguy freeze --out build --base /thatcrazybeeguy/
```

Full gate (lint + format + tests + both freezes), in order:

```bash
.venv/bin/ruff check --no-cache src tests
.venv/bin/ruff format --check src tests
.venv/bin/pytest -q
.venv/bin/thatcrazybeeguy freeze --out build
.venv/bin/thatcrazybeeguy freeze --out build --base /thatcrazybeeguy/
node --check src/thatcrazybeeguy/static/js/site.js
```

Single test: `.venv/bin/pytest -q tests/test_site.py -k catalog`

## How it fits together

- `data/catalog.yaml` — the single price truth. Templates render prices
  only from here; a guard test fails if a price literal appears in a
  template or script. Deposit math (half down on bees) is computed from
  the same file.
- `data/redirects.yaml` — old Wix paths mapped to new pages for cutover;
  targets are guard-tested to exist.
- `src/thatcrazybeeguy/app.py` — app factory, routes, freeze/serve CLI.
  All internal links go through `url_for`, so the freeze `--base`
  prefix (and the relative-URL root build) covers nav, body links,
  and `?v=` assets; guard tests freeze both ways and assert no
  internal URL escapes the subpath and every target exists.
- `.github/workflows/pages.yml` — validate → build → deploy as
  separate jobs; see `docs/workflows.md`.
- Light/Dark/Auto theme control (Auto default, follows the OS live),
  styled scrollbars, external links open in a new tab (guard-tested),
  shipped CSS/JS carry `?v=<version>` cache-busting, palette contrast is
  computed and asserted at WCAG AA in tests.

## Not yet decided

- License (owner's call).
- Final prices, hours, pickup windows, and inspector-title wording —
  all flagged unconfirmed in the preview.
- Form backend (planned: Apps Script to Sheets + email) and payment
  links for deposits; blog migration with slugs preserved.
