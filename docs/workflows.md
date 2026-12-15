# Workflows

## `.github/workflows/test.yml` — Test

Runs on pushes to `main` and on pull requests, across Python
3.10/3.12/3.13: install, ruff lint + format check, pytest, Frozen-Flask
static build, and a Node syntax check of the shipped JavaScript.
There is no deploy workflow yet; publishing is a later, owner-approved
step.

Actions used:

- [`actions/checkout`](https://github.com/actions/checkout) — GitHub's
  official action; checks out the repository onto the runner. Typical
  usage: first step of nearly every workflow.
- [`actions/setup-python`](https://github.com/actions/setup-python) —
  GitHub's official action; installs the matrix Python version and
  caches pip downloads. Typical usage: before installing dependencies
  in Python CI.

## `.github/dependabot.yml` — Dependabot

GitHub's built-in dependency updater
([docs](https://docs.github.com/en/code-security/dependabot)). Monthly,
grouped updates for pip packages and for GitHub Actions versions, so
routine bumps arrive as one pull request per ecosystem instead of a
stream of single-package PRs.
