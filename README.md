# That Crazy Bee Guy!

Rebuild of [thatcrazybeeguy.com](https://www.thatcrazybeeguy.com/) —
honey bees, hives, gear, and swarm/nest removal from Jim Lyons in
Springfield, Ohio. Flask + Jinja2, frozen to a static site with
Frozen-Flask. No external requests: visuals are inline SVG/CSS, fonts are
system fonts.

**Status: v0.1.0 preview.** Home and Bees & Pre-Order are fully built;
Shop, Services, Learn, and About & Contact are real but lightweight.
Every page carries a preview banner: prices in `data/catalog.yaml` are
drafts pending Jim's confirmation, and forms validate but do not send
yet. Nothing here is live; the current Wix site is untouched.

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

Build the static site into `build/`:

```bash
.venv/bin/thatcrazybeeguy freeze --out build
```

Full gate (lint + format + tests + freeze), in order:

```bash
.venv/bin/ruff check --no-cache src tests
.venv/bin/ruff format --check src tests
.venv/bin/pytest -q
.venv/bin/thatcrazybeeguy freeze --out build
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
- Light/Dark/Auto theme control (Auto default, follows the OS live),
  styled scrollbars, external links open in a new tab (guard-tested),
  shipped CSS/JS carry `?v=<version>` cache-busting, palette contrast is
  computed and asserted at WCAG AA in tests.

## Not yet decided

- Repository name/visibility and license (owner's call).
- Final prices, hours, pickup windows, and inspector-title wording —
  all flagged unconfirmed in the preview.
- Form backend (planned: Apps Script to Sheets + email) and payment
  links for deposits; blog migration with slugs preserved.
