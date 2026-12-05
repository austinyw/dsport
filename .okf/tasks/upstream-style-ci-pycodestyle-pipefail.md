---
type: task
title: 'Upstream: the style workflow''s pycodestyle step can pass silently (no pipefail)'
description: 'In style.yml, `git diff ... | pycodestyle --diff` runs without pipefail, so a failing git diff (e.g. no merge base in the 50-commit shallow clone) gives pycodestyle empty input and a green step. Confirm on the fork, then maybe an upstream issue + PR.'
status: draft
task_state: done
priority: 5
size: S
depends_on: []
touches: [gemrb-wt/pr-style-ci-pycodestyle-pipefail]
tags: [gemrb, upstream, ci, claude-only]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-03T22:10:00Z
---

# Upstream: the style workflow's pycodestyle step can pass silently (no pipefail)

Found by the `/code-review medium` of [upstream-style-ci-setup-python](/tasks/upstream-style-ci-setup-python.md). It was already there before that change and is kept out of that PR on purpose.

## Context
- `.github/workflows/style.yml`, "python-lint whitespace check": `git fetch origin && pip install ... && git diff -u origin/${{github.base_ref}}... -- gemrb/GUIScripts | pycodestyle ... --diff`. The default `run:` shell is `bash -e {0}` without `pipefail`, so the step's status is pycodestyle's alone.
- Suspected trigger: `fetch-depth: 50` plus a PR branch with no merge base in that depth, so `A...B` errors out. Not reproduced yet. `git fetch origin` may deepen enough that this never happens in practice.

## Steps
1. (Met 2026-12-05: upstream fixed setup-python in `3acbe48e0`, so the step runs again.)
2. On the fork, try to make `git diff` fail in the step (e.g. a branch over 50 commits ahead of a stale base) and see whether the step stays green.
3. If it does: a one-line PR (`shell: bash`, which GitHub runs with `-o pipefail`, or `set -o pipefail`), issue first, per [GemRB upstream MR conventions](/reference/gemrb-upstream-mrs.md). If it can't happen in practice, set `done` with the reason.

## Outcome (2026-12-05): done, cannot happen in practice, no PR
Reproduced the CI checkout for real against `gemrb/gemrb` (in a throwaway clone under the worktree's `build/`, since deleted): the `actions/checkout` fetch `--depth=50 origin +<refs/pull/1788/merge sha>`, detached checkout, then the step's `git fetch origin` and `git diff -u origin/master... -- gemrb/GUIScripts`. PR #1788 (opened 2023, 30 commits) is the worst case available: its stored merge ref `d83a6c2a6` has first parent `2d7426072`, 3882 commits behind today's master `e4bb74900`, far outside the 50-commit depth. Result: `git fetch origin` pulls the new master history down to commits the shallow clone already has (it connects at `2d7426072`), and `git diff` exits 0 with a 5900-line diff.
Why it cannot fail: `HEAD` is GitHub's merge commit, whose first parent is a commit of the base branch, so `origin/<base>...HEAD` always has a merge base inside the clone (that parent, or the newer tip's ancestry fetched in full down to it). A PR branch far ahead of a stale base does not matter, since the diff never needs the PR's own fork point. Only a force-pushed `master` could break it. If `git fetch origin` fails, the `&&` chain already fails the step. Adding `pipefail` would be harmless but fixes no reachable bug, so no issue or PR.
