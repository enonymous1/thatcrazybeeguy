# Workflows

## `.github/workflows/test.yml` — Test

Runs on pushes to `main` and on pull requests, across Python
3.10/3.12/3.13: install, ruff lint + format check, pytest, Frozen-Flask
static build, and a Node syntax check of the shipped JavaScript.

Actions used:

- [`actions/checkout`](https://github.com/actions/checkout) — GitHub's
  official action; checks out the repository onto the runner. Typical
  usage: first step of nearly every workflow.
- [`actions/setup-python`](https://github.com/actions/setup-python) —
  GitHub's official action; installs the matrix Python version and
  caches pip downloads. Typical usage: before installing dependencies
  in Python CI.

## `.github/workflows/pages.yml` — Deploy demo to GitHub Pages

Publishes the preview demonstration to
<https://enonymous1.github.io/thatcrazybeeguy/> on pushes to `main`
(and manually via workflow_dispatch). This is a demo only: preview
banner on, prices unconfirmed, noindex + robots disallow-all in the
frozen output. Three separate jobs — validate (ruff + pytest), build
(freeze with `--base /thatcrazybeeguy/`, configure Pages, upload the
Pages artifact), deploy (single deploy step; `pages: write` +
`id-token: write` live only on this job). Concurrency group `pages`,
never cancel an in-progress deploy. One-time setup (create the public
repo, push, Settings → Pages → Source: GitHub Actions) is in the
README.

Actions used (checkout/setup-python as above, plus):

- [`actions/configure-pages`](https://github.com/actions/configure-pages)
  — GitHub's official action; enables/configures GitHub Pages for the
  repository and exposes the Pages base path. Typical usage: in the
  build job before uploading a Pages artifact.
- [`actions/upload-pages-artifact`](https://github.com/actions/upload-pages-artifact)
  — GitHub's official action; packages a directory as the special
  Pages deployment artifact (here `build/`, retained 7 days). Typical
  usage: last step of a Pages build job.
- [`actions/deploy-pages`](https://github.com/actions/deploy-pages) —
  GitHub's official action; deploys the uploaded Pages artifact to
  the `github-pages` environment. Typical usage: the only step of a
  dedicated deploy job with `pages: write` + `id-token: write`.

## `.github/dependabot.yml` — Dependabot

GitHub's built-in dependency updater
([docs](https://docs.github.com/en/code-security/dependabot)). Monthly,
grouped updates for pip packages and for GitHub Actions versions, so
routine bumps arrive as one pull request per ecosystem instead of a
stream of single-package PRs.
