"""Flask app factory for the That Crazy Bee Guy! rebuild preview.

Static-first: the same app is frozen to plain HTML with Frozen-Flask.
Prices render only from data/catalog.yaml (guard-tested).
"""

import argparse
import datetime
import os
import re
import socket
from pathlib import Path

import yaml
from flask import Flask, render_template, url_for

from thatcrazybeeguy import __version__

REPO_ROOT = Path(__file__).resolve().parents[2]
DATA_DIR = Path(os.environ.get("TCBG_DATA_DIR", REPO_ROOT / "data"))

SITE = {
    "name": "That Crazy Bee Guy!",
    "owner": "Jim Lyons",
    "phone_display": "(614) 806-9234",
    "phone_href": "tel:+16148069234",
    "email": "thatcrazybeeguy@aol.com",
    "address": "406 S Belmont Ave, Springfield, OH 45505",
    "service_area": "Springfield, Dayton, and the Miami Valley",
    # Hours are from public listings, not the old site: unconfirmed.
    "hours": "7 AM - 8 PM daily (to confirm)",
    "facebook": "https://www.facebook.com/honeybeehelper1",
    "twitter": "https://twitter.com/helpshoneybees",
    "bbb": "https://www.bbb.org/us/oh/springfield/profile/beekeeper/that-crazy-bee-guy-0322-53279",
    # TODO: confirm Jim's exact inspector title with him before launch.
    "credential": "County apiary inspector",
}

NAV = [
    ("home", "Home", "/"),
    ("preorder", "Bees & Pre-Order", "/bees-preorder/"),
    ("shop", "Shop", "/shop/"),
    ("services", "Services", "/services/"),
    ("learn", "Learn", "/learn/"),
    ("about", "About & Contact", "/about-contact/"),
]


def load_yaml(name):
    with open(DATA_DIR / name, encoding="utf-8") as fh:
        return yaml.safe_load(fh)


def money(value):
    if float(value) == int(value):
        return f"${int(value):,}"
    return f"${value:,.2f}"


def create_app():
    app = Flask(__name__)
    catalog = load_yaml("catalog.yaml")
    products = catalog["products"]
    by_id = {p["id"]: p for p in products}
    deposit_fraction = catalog["deposit_fraction"]
    for product in products:
        product["deposit_amount"] = (
            product["price"] * deposit_fraction if product.get("deposit") else None
        )

    app.jinja_env.filters["money"] = money

    @app.context_processor
    def inject_globals():
        return {
            "site": SITE,
            "nav": NAV,
            "catalog": catalog,
            "products": products,
            "by_id": by_id,
            "version": __version__,
            "year": datetime.date.today().year,
            # v goes through url_for so Frozen-Flask's relative-URL and
            # base-prefix rewriting sees the whole asset URL.
            "asset_url": lambda filename: url_for("static", filename=filename, v=__version__),
        }

    def page(template, active, title, description):
        return render_template(template, active=active, title=title, description=description)

    @app.route("/")
    def home():
        return page(
            "home.html",
            "home",
            "That Crazy Bee Guy! | Bees, Hives & Removal in Springfield, Ohio",
            "Honey bees, hives, starter kits, and swarm/nest removal from "
            "Jim Lyons in Springfield, Ohio.",
        )

    @app.route("/bees-preorder/")
    def preorder():
        return page(
            "preorder.html",
            "preorder",
            "Bees & Pre-Order | That Crazy Bee Guy!",
            "Pre-order spring nucs and bee packages for pickup in "
            "Springfield, Ohio. Half down, half on pickup.",
        )

    @app.route("/shop/")
    def shop():
        return page(
            "shop.html",
            "shop",
            "Shop | That Crazy Bee Guy!",
            "Hives, starter kits, and extractors from That Crazy Bee Guy! in Springfield, Ohio.",
        )

    @app.route("/services/")
    def services():
        return page(
            "services.html",
            "services",
            "Services | That Crazy Bee Guy!",
            "Bee, wasp, and yellow-jacket removal, pollination and hive "
            "brokerage, inspection, and classes.",
        )

    @app.route("/learn/")
    def learn():
        return page(
            "learn.html",
            "learn",
            "Learn | That Crazy Bee Guy!",
            "Beekeeping guides and seasonal notes from That Crazy Bee Guy!",
        )

    @app.route("/about-contact/")
    def about():
        return page(
            "about.html",
            "about",
            "About & Contact | That Crazy Bee Guy!",
            "Meet Jim Lyons, That Crazy Bee Guy! of Springfield, Ohio, and get in touch.",
        )

    @app.route("/404.html")
    def not_found_page():
        # Frozen to 404.html so GitHub Pages can serve it for unknown
        # paths; the errorhandler below covers the local dev server.
        return page(
            "404.html",
            "",
            "Page not found | That Crazy Bee Guy!",
            "That page could not be found.",
        )

    @app.errorhandler(404)
    def not_found(_error):
        return (not_found_page(), 404)

    return app


# Demo hygiene: the public preview carries unconfirmed prices, so the
# frozen output asks search engines to stay away (the noindex meta in
# base.html is the other half). Both come off at real launch.
ROBOTS_TXT = "User-agent: *\nDisallow: /\n"


def freeze(out_dir, base=None):
    """Freeze the site to static HTML.

    Without ``base`` URLs are relative, so the output works served from
    a local root or any subpath. With ``base`` (e.g.
    ``/thatcrazybeeguy/`` for the GitHub Pages project site) internal
    URLs are prefixed with that subpath via Frozen-Flask's script-name
    handling, which also keeps the custom 404 page's links correct at
    any depth. All internal links go through ``url_for`` so both modes
    cover nav, body links, and ``?v=`` assets alike.
    """
    from flask_frozen import Freezer

    app = create_app()
    destination = Path(out_dir).resolve()
    app.config["FREEZER_DESTINATION"] = str(destination)
    if base:
        if not (base.startswith("/") and base.endswith("/")):
            raise ValueError(f"--base must look like /thatcrazybeeguy/, got {base!r}")
        app.config["FREEZER_BASE_URL"] = f"http://localhost{base}"
        app.config["FREEZER_RELATIVE_URLS"] = False
    else:
        app.config["FREEZER_RELATIVE_URLS"] = True
    freezer = Freezer(app)

    @freezer.register_generator
    def pages():
        for _key, _label, path in NAV:
            yield path
        yield "/404.html"

    freezer.freeze()
    if not base:
        # Frozen-Flask's relative-URL rewrite skips URLs with query
        # strings, which leaves the ?v= asset URLs root-absolute.
        # Relativize what remains, by each page's depth, so the root
        # build also works served from any subpath.
        for html_file in destination.rglob("*.html"):
            depth = len(html_file.relative_to(destination).parts) - 1
            prefix = "../" * depth
            html = html_file.read_text(encoding="utf-8")
            html = re.sub(r'((?:href|src)=")/(?!/)', rf"\g<1>{prefix}", html)
            html_file.write_text(html, encoding="utf-8")
    (destination / "robots.txt").write_text(ROBOTS_TXT, encoding="utf-8")
    # Stop GitHub Pages running the output through Jekyll.
    (destination / ".nojekyll").write_text("", encoding="utf-8")
    return str(destination)


def serve(port=5000):
    app = create_app()
    chosen = None
    for candidate in range(port, port + 10):
        with socket.socket() as sock:
            try:
                sock.bind(("127.0.0.1", candidate))
            except OSError:
                continue
        chosen = candidate
        break
    if chosen is None:
        raise SystemExit(f"No free port in {port}-{port + 9}")
    if chosen != port:
        print(f"Port {port} taken; serving on http://127.0.0.1:{chosen}/ instead")
    else:
        print(f"Serving on http://127.0.0.1:{chosen}/")
    app.run(host="127.0.0.1", port=chosen)


def main(argv=None):
    parser = argparse.ArgumentParser(prog="thatcrazybeeguy")
    sub = parser.add_subparsers(dest="command", required=True)
    serve_parser = sub.add_parser("serve", help="Run the preview server")
    serve_parser.add_argument("--port", type=int, default=5000)
    freeze_parser = sub.add_parser("freeze", help="Build the static site")
    freeze_parser.add_argument("--out", default="build")
    freeze_parser.add_argument(
        "--base",
        default=None,
        help="URL subpath the frozen site will be served under, "
        "e.g. /thatcrazybeeguy/ for GitHub Pages (default: relative URLs)",
    )
    args = parser.parse_args(argv)
    if args.command == "serve":
        serve(args.port)
    else:
        print(f"Frozen site written to {freeze(args.out, base=args.base)}")


if __name__ == "__main__":
    main()
