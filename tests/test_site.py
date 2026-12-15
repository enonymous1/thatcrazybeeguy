import datetime
import re
from pathlib import Path

import pytest
import yaml

from thatcrazybeeguy import __version__
from thatcrazybeeguy.app import DATA_DIR, NAV, freeze, load_yaml, money

REPO = Path(__file__).resolve().parents[1]
TEMPLATES = REPO / "src" / "thatcrazybeeguy" / "templates"
STATIC = REPO / "src" / "thatcrazybeeguy" / "static"
PAGES = [path for _key, _label, path in NAV]


@pytest.mark.parametrize("path", PAGES)
def test_pages_render_with_preview_banner(client, path):
    response = client.get(path)
    assert response.status_code == 200
    html = response.get_data(as_text=True)
    assert "Preview for Jim" in html
    assert "pending his confirmation" in html
    assert "(614) 806-9234" in html
    assert 'href="tel:+16148069234"' in html
    assert "MY BUTTON" not in html
    assert "wixstatic" not in html
    assert "facebook.com/wix" not in html
    assert "AAA" not in html
    assert "USDA" not in html


def test_home_doors_and_trust(client):
    html = client.get("/").get_data(as_text=True)
    for text in [
        "Pre-order bees",
        "Shop gear",
        "Swarm or nest removal",
        "BBB A+",
        "County apiary inspector",
        "406 S Belmont Ave, Springfield, OH 45505",
        "Join the list",
    ]:
        assert text in html
    assert "https://www.facebook.com/honeybeehelper1" in html
    assert "https://twitter.com/helpshoneybees" in html


def test_catalog_is_single_price_truth(client):
    catalog = load_yaml("catalog.yaml")
    assert catalog["prices_confirmed"] is False
    ids = [p["id"] for p in catalog["products"]]
    assert len(ids) == len(set(ids))
    shop = client.get("/shop/").get_data(as_text=True)
    home = client.get("/").get_data(as_text=True)
    preorder = client.get("/bees-preorder/").get_data(as_text=True)
    for product in catalog["products"]:
        assert product["price"] > 0
        rendered = money(product["price"])
        if product["category"] == "bees":
            assert rendered in preorder
            deposit = product["price"] * catalog["deposit_fraction"]
            assert money(deposit) in preorder
            assert money(product["price"] - deposit) in preorder
        else:
            assert rendered in shop
        if product["best_seller"]:
            assert rendered in home


def test_no_price_literals_in_templates_or_js():
    price = re.compile(r"\$\s?[0-9]")
    offenders = []
    for path in list(TEMPLATES.glob("*.html")) + list(STATIC.rglob("*.js")):
        if price.search(path.read_text(encoding="utf-8")):
            offenders.append(str(path))
    assert offenders == []


def test_external_links_open_in_new_tab(client):
    for path in PAGES:
        html = client.get(path).get_data(as_text=True)
        for tag in re.findall(r"<a [^>]*href=\"https?://[^\"]*\"[^>]*>", html):
            assert 'target="_blank"' in tag, (path, tag)
            assert 'rel="noopener noreferrer"' in tag, (path, tag)
        # No external assets at all: no hotlinked images/scripts/styles.
        assert not re.search(r"<(?:img|script|link)[^>]+(?:src|href)=\"https?://", html)


def test_theme_control_markup(client):
    html = client.get("/").get_data(as_text=True)
    assert '<meta name="color-scheme" content="light dark">' in html
    assert 'id="theme-button"' in html
    assert 'aria-haspopup="menu"' in html
    for mode in ["light", "dark", "auto"]:
        assert f'data-theme-choice="{mode}"' in html
    assert html.count('class="checkmark"') == 3
    assert 'data-theme-mode="auto"' in html


def test_cache_busting_on_assets(client):
    html = client.get("/").get_data(as_text=True)
    assert f"css/site.css?v={__version__}" in html
    assert f"js/site.js?v={__version__}" in html
    assert f"favicon.svg?v={__version__}" in html


def test_redirect_targets_exist(client):
    redirects = load_yaml("redirects.yaml")["redirects"]
    assert redirects
    for entry in redirects:
        target = entry["to"].split("#")[0]
        assert client.get(target).status_code == 200, entry


def test_preorder_form_and_terms(client):
    html = client.get("/bees-preorder/").get_data(as_text=True)
    for field_id in [
        "po-name",
        "po-phone",
        "po-email",
        "po-product",
        "po-quantity",
        "po-pickup",
        "po-terms",
    ]:
        assert f'id="{field_id}"' in html
    assert 'type="checkbox" required' in html
    assert "No refunds on bees" in html
    assert "pickup only" in html.lower()
    assert "does not send yet" in html
    assert "to be confirmed with Jim" in html


def test_footer_year_is_current(client):
    html = client.get("/").get_data(as_text=True)
    assert f"&copy; {datetime.date.today().year}" in html
    assert "&copy; 2017" not in html


def test_404_page(client):
    response = client.get("/no-such-page/")
    assert response.status_code == 404
    assert "That page flew off" in response.get_data(as_text=True)


def _luminance(hex_color):
    channels = [int(hex_color[i : i + 2], 16) / 255 for i in (1, 3, 5)]
    linear = [c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4 for c in channels]
    return 0.2126 * linear[0] + 0.7152 * linear[1] + 0.0722 * linear[2]


def _contrast(fg, bg):
    lo, hi = sorted((_luminance(fg), _luminance(bg)))
    return (hi + 0.05) / (lo + 0.05)


def test_palette_contrast_aa():
    css = (STATIC / "css" / "site.css").read_text(encoding="utf-8")
    blocks = {
        "light": re.search(r":root \{(.*?)\}", css, re.S).group(1),
        "dark": re.search(r'html\[data-theme="dark"\] \{(.*?)\}', css, re.S).group(1),
    }
    for theme, block in blocks.items():
        vars_ = dict(re.findall(r"(--[a-z0-9-]+):\s*(#[0-9a-f]{6});", block))
        for fg, bg in [
            ("--text", "--bg"),
            ("--text", "--surface"),
            # Hero text sits on --surface-2 with --comb-line strokes;
            # both are effective backgrounds and must stay AA.
            ("--text", "--surface-2"),
            ("--text", "--comb-line"),
            ("--accent", "--surface-2"),
            ("--muted", "--bg"),
            ("--muted", "--surface"),
            ("--accent", "--bg"),
            ("--accent", "--surface"),
            ("--on-accent", "--accent-fill"),
            ("--banner-text", "--banner-bg"),
        ]:
            ratio = _contrast(vars_[fg], vars_[bg])
            assert ratio >= 4.5, (theme, fg, bg, round(ratio, 2))


def test_hero_comb_geometry():
    """Hero honeycomb must be a seamless pointy-top tiling.

    Circumradius 32: hex width sqrt(3)*32, row spacing 48, alternate
    rows offset half a hex width; tile is one hex wide, two rows tall,
    with edge hexes repeated across the boundary. A wrong tile size or
    offset is what made the first version read as broken scaffolding.
    """
    import math

    home = (TEMPLATES / "home.html").read_text(encoding="utf-8")
    pattern = re.search(r'<pattern id="comb" width="([\d.]+)" height="([\d.]+)"', home)
    assert pattern, "comb pattern missing"
    tile_w, tile_h = float(pattern.group(1)), float(pattern.group(2))
    radius = 32.0
    hex_w = math.sqrt(3) * radius
    assert tile_w == pytest.approx(hex_w, abs=0.01)
    assert tile_h == pytest.approx(3 * radius, abs=0.01)

    polygons = re.findall(r'<polygon points="([^"]+)"/>', home)
    assert len(polygons) == 5
    centers = set()
    for points_attr in polygons:
        points = [tuple(float(n) for n in pair.split(",")) for pair in points_attr.split()]
        assert len(points) == 6
        cx = sum(p[0] for p in points) / 6
        cy = sum(p[1] for p in points) / 6
        centers.add((round(cx, 3), round(cy, 3)))
        for x, y in points:
            assert math.hypot(x - cx, y - cy) == pytest.approx(radius, abs=0.01)
    half = round(hex_w / 2, 3)
    assert centers == {
        (0.0, 0.0),
        (round(hex_w, 3), 0.0),
        (half, 48.0),
        (0.0, 96.0),
        (round(hex_w, 3), 96.0),
    }


def test_freeze_build(tmp_path):
    out = Path(freeze(tmp_path / "build"))
    for page in [
        "index.html",
        "bees-preorder/index.html",
        "shop/index.html",
        "services/index.html",
        "learn/index.html",
        "about-contact/index.html",
        "static/css/site.css",
        "static/js/site.js",
        "static/favicon.svg",
    ]:
        assert (out / page).is_file(), page
    frozen_home = (out / "index.html").read_text(encoding="utf-8")
    assert "That Crazy Bee Guy" in frozen_home


def test_data_files_parse():
    for name in ["catalog.yaml", "redirects.yaml"]:
        with open(DATA_DIR / name, encoding="utf-8") as fh:
            assert yaml.safe_load(fh)
