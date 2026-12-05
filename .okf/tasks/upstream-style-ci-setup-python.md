---
type: task
title: 'Upstream: the style check fails on every PR (setup-python@v1 on ubuntu-slim)'
description: 'Since a0df8cfca moved style.yml to ubuntu-slim, its "Setup Python" step (actions/setup-python@v1) fails with "Version 3.x with arch x64 not found" before any check runs, on every PR. Draft an issue and a one-line PR (newer setup-python), tested on the fork.'
status: draft
task_state: done
priority: 4
size: S
depends_on: []
touches: [gemrb-wt/pr-style-ci-setup-python]
tags: [gemrb, upstream, ci, claude-only]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-03T21:00:00Z
---

# Upstream: the style check fails on every PR (setup-python@v1 on ubuntu-slim)

**Upstream workflow:** as in [GemRB upstream MR conventions](/reference/gemrb-upstream-mrs.md) (issue first, then the PR; the user pushes and opens them in a `-submit` task this task files).

## Context (checked 2026-12-03 through the GitHub API)
- `.github/workflows/style.yml` runs `actions/setup-python@v1`, then `pycodestyle` on `gemrb/GUIScripts` changes and `cpp-linter-action` (clang-format 17, changed lines only).
- `a0df8cfca` "github: use the lightweight ubuntu-slim for the two fast workflows" (2026-11-03) changed `runs-on` to `ubuntu-slim`. Every style run that reached a runner since then failed at "Setup Python": `##[error]Version 3.x with arch x64 not found` (our #2594 runs, and others' branches `touch-input-fixes` (#2580), `msys2_fixes`, `iwd_gui_issues`, `sdl12_fixes`). Last success: 2026-10-25 (`fixIwd2Stopping`). So no PR's style is checked at the moment, and every PR shows a red check.
- No existing issue or PR mentions it (searched "setup-python").
- Our merged PRs (#2588, #2589, #2592, #2598) show style "failure" with 0 jobs: those runs waited for approval (`action_required`) and were closed when the PR merged; they never ran.

## Steps
1. Find out what `ubuntu-slim` offers: GitHub's runner-images docs for ubuntu-slim (is Python 3 / pip preinstalled?) and which `actions/setup-python` versions support it. Prefer the smallest change: bump to the current major (`@v6`, with `python-version: '3.x'` if needed), or drop the step if the image already has Python and pip.
2. Branch `pr-style-ci-setup-python` from `upstream/master` in `D:\Downloads\gemrb\gemrb-wt\pr-style-ci-setup-python`; commit `github: <summary>` (the prefix the history uses for workflow changes).
3. Test without bothering upstream: the workflow runs on `pull_request` to `master`, so a PR inside the fork (austinyw/gemrb, branch -> fork's master) runs it on GitHub. The user pushes and opens that fork PR in the `-submit` task, or does it as a step here if they prefer; record the run's result.
4. Draft the issue and PR in `D:\Downloads\gemrb\pr-text\` (`issue-style-ci-setup-python.md`, `pr-style-ci-setup-python.md`) with the error line and the run links above, AI assistance disclosed. File `upstream-style-ci-setup-python-submit`.

## Done when
Branch ready, fork run result recorded (or the fork run named as the first step of the `-submit` task), texts written; `task_state: done`.

## Result (2026-12-03)
- **ubuntu-slim** ([runner-images readme](https://github.com/actions/runner-images/blob/main/images/ubuntu-slim/ubuntu-slim-Readme.md)) ships Python 3.12.3, pip 24.0 and pipx, but has no tool-cache Python. setup-python v1 only searches the tool cache, which is why it fails. v2+ downloads the interpreter instead. The current major is v7 (v7.1.0).
- **Change:** `actions/setup-python@v7` with `python-version: '3.x'`. Dropping the step was rejected: the job would then rely on the system pip, and Ubuntu 24.04's system pip may refuse `pip install` under PEP 668 (not checked on this image). Without `python-version`, v5+ falls back to the system Python.
- **Branch:** `pr-style-ci-setup-python` from `upstream/master` (58dbb886a), commit `327a5022a` "github: bump setup-python so the style check runs on ubuntu-slim" (signed), worktree `D:\Downloads\gemrb\gemrb-wt\pr-style-ci-setup-python`. Not pushed.
- **Failing runs confirmed** at the "Setup Python" step through the jobs API: [touch-input-fixes](https://github.com/gemrb/gemrb/actions/runs/46177881089/job/141122866251), [msys2_fixes](https://github.com/gemrb/gemrb/actions/runs/46289502196/job/141429628622).
- **Texts:** `D:\Downloads\gemrb\pr-text\issue-style-ci-setup-python.md` and `pr-style-ci-setup-python.md`. The PR text has a `<fork run link and result>` placeholder.
- **Fork run:** not done. It is step 1 of [upstream-style-ci-setup-python-submit](/tasks/upstream-style-ci-setup-python-submit.md).
- **Review** (`/code-review medium`): this change breaks nothing. Pre-existing: the pycodestyle pipe has no `pipefail`, filed as [upstream-style-ci-pycodestyle-pipefail](/tasks/upstream-style-ci-pycodestyle-pipefail.md). Kept `'3.x'` (the old default) rather than pinning a minor, and left the trailing spaces on the next line alone to keep the diff to one hunk.

Reopened (user, 2026-12-05): not pushed until the bug and the fix are verified for real, per "Everything verified for real" in [GemRB upstream MR conventions](/reference/gemrb-upstream-mrs.md). Check the evidence above against it: reproduce on a stock setup through the shipped code path with the real trigger, show the fix on that same path (before and after), record both here, rebase onto current upstream/master and rerun `tools/upstream_check.py lint`. If it cannot be verified, set `needs-user` asking for what is missing, or close it.

## Closed (2026-12-05): fixed upstream, no PR
Upstream fixed it two days before the reopen: `3acbe48e0` "style.yml: bump action to a working version" (lynx, 2026-12-03) changes `actions/setup-python@v1` to `@v7` (no `python-version`). Style runs pass again on real PRs, e.g. [pr-bcs-null-response-set](https://github.com/gemrb/gemrb/actions/runs/47502429238) and [pr-next-trigger-object](https://github.com/gemrb/gemrb/actions/runs/47480295694) (2026-12-05, `success`). That is the before (the failing runs above) and after on the real path, done by upstream, so there is nothing left to submit. The [-submit task](/tasks/upstream-style-ci-setup-python-submit.md) is rejected; the unpushed branch `pr-style-ci-setup-python` and its worktree were removed, and the drafts in `pr-text` are obsolete.

