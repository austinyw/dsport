---
type: task
title: 'Upstream: the style workflow''s pycodestyle step can pass silently (no pipefail)'
description: 'In style.yml, `git diff ... | pycodestyle --diff` runs without pipefail, so a failing git diff (e.g. no merge base in the 50-commit shallow clone) gives pycodestyle empty input and a green step. Confirm on the fork, then maybe an upstream issue + PR.'
status: draft
task_state: ready
priority: 5
size: S
depends_on: [/tasks/upstream-style-ci-setup-python-submit.md]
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
1. Wait until the setup-python fix is merged upstream (otherwise the step never runs).
2. On the fork, try to make `git diff` fail in the step (e.g. a branch over 50 commits ahead of a stale base) and see whether the step stays green.
3. If it does: a one-line PR (`shell: bash`, which GitHub runs with `-o pipefail`, or `set -o pipefail`), issue first, per [GemRB upstream MR conventions](/reference/gemrb-upstream-mrs.md). If it can't happen in practice, set `done` with the reason.
