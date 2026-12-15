"""Guards for the GitHub Pages project-site demonstration.

The demo lives under a subpath (/thatcrazybeeguy/), so frozen internal
URLs must never escape it; the public preview also carries noindex +
robots disallow-all until real launch.
"""

import re
from pathlib import Path
from urllib.parse import urlsplit

import yaml

from thatcrazybeeguy import __version__
from thatcrazybeeguy.app import freeze

REPO = Path(__file__).resolve().parents[1]
BASE = "/thatcrazybeeguy/"
URL_ATTRS = re.compile(r'(?:href|src|action)="([^"]*)"')


def _internal_urls(out):
    for html_file in sorted(out.rglob("*.html")):
        html = html_file.read_text(encoding="utf-8")
        for url in URL_ATTRS.findall(html):
            if url.startswith(("#", "tel:", "mailto:", "http://", "https://")):
                continue
            yield html_file, url


def _assert_target_exists(out, url_path):
    target = out / url_path.lstrip("/")
    if url_path.endswith("/") or not target.suffix:
        target = target / "index.html"
    assert target.is_file(), url_path


def test_freeze_pages_base_stays_in_subpath(tmp_path):
    out = Path(freeze(tmp_path / "build", base=BASE))
    seen = 0
    for html_file, url in _internal_urls(out):
        seen += 1
        assert url.startswith(BASE), (html_file, url)
        _assert_target_exists(out, urlsplit(url).path[len(BASE) - 1 :])
    assert seen > 50  # nav + body links + assets across all pages
    home = (out / "index.html").read_text(encoding="utf-8")
    assert f"{BASE}static/css/site.css?v={__version__}" in home
    assert f"{BASE}static/js/site.js?v={__version__}" in home
    assert (out / "404.html").is_file()


def test_freeze_root_has_no_root_absolute_urls(tmp_path):
    out = Path(freeze(tmp_path / "build"))
    for html_file, url in _internal_urls(out):
        assert not url.startswith("/"), (html_file, url)
        # Resolve relative to the page's own directory.
        resolved = (html_file.parent / urlsplit(url).path).resolve()
        if urlsplit(url).path.endswith("/") or not resolved.suffix:
            resolved = resolved / "index.html"
        assert resolved.is_file(), (html_file, url)


def test_demo_hygiene_noindex_and_robots(tmp_path):
    out = Path(freeze(tmp_path / "build", base=BASE))
    for html_file in out.rglob("*.html"):
        html = html_file.read_text(encoding="utf-8")
        assert '<meta name="robots" content="noindex, nofollow">' in html, html_file
        assert "Preview for Jim" in html, html_file
    robots = (out / "robots.txt").read_text(encoding="utf-8")
    assert "User-agent: *" in robots
    assert "Disallow: /" in robots
    assert (out / ".nojekyll").is_file()


def test_pages_workflow_shape():
    workflow = yaml.safe_load(
        (REPO / ".github" / "workflows" / "pages.yml").read_text(encoding="utf-8")
    )
    # YAML 1.1 parses the bare `on:` key as boolean True.
    triggers = workflow.get("on", workflow.get(True))
    assert triggers["push"]["branches"] == ["main"]
    assert "workflow_dispatch" in triggers
    assert workflow["concurrency"] == {"group": "pages", "cancel-in-progress": False}
    assert workflow["permissions"] == {"contents": "read"}

    jobs = workflow["jobs"]
    assert list(jobs) == ["validate", "build", "deploy"]
    assert "needs" not in jobs["validate"]
    assert jobs["build"]["needs"] == "validate"
    assert jobs["deploy"]["needs"] == "build"

    # Write permissions live only on the deploy job.
    assert jobs["deploy"]["permissions"] == {"pages": "write", "id-token": "write"}
    for name in ["validate", "build"]:
        assert "permissions" not in jobs[name], name
    assert jobs["deploy"]["environment"]["name"] == "github-pages"

    def uses(job):
        return [step["uses"] for step in jobs[job]["steps"] if "uses" in step]

    assert uses("validate") == ["actions/checkout@v7", "actions/setup-python@v7"]
    assert uses("build") == [
        "actions/checkout@v7",
        "actions/setup-python@v7",
        "actions/configure-pages@v6",
        "actions/upload-pages-artifact@v5",
    ]
    # Deploy is a single step with no checkout.
    assert uses("deploy") == ["actions/deploy-pages@v5"]
    assert len(jobs["deploy"]["steps"]) == 1

    upload = next(
        step
        for step in jobs["build"]["steps"]
        if step.get("uses", "").startswith("actions/upload-pages-artifact")
    )
    assert upload["with"]["path"] == "build"
    assert upload["with"]["retention-days"] == 7

    build_runs = " ".join(step.get("run", "") for step in jobs["build"]["steps"])
    assert "freeze --out build --base /thatcrazybeeguy/" in build_runs
    validate_runs = " ".join(step.get("run", "") for step in jobs["validate"]["steps"])
    assert "ruff check --no-cache" in validate_runs
    assert "pytest -q" in validate_runs
