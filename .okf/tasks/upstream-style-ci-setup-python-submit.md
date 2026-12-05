---
type: task
title: 'Push and open the PR: Upstream: the style check fails on every PR (setup-python@v1 on ubuntu-slim)'
description: 'The user tests pr-style-ci-setup-python with a PR inside the fork, then pushes it and opens the issue and PR prepared by upstream-style-ci-setup-python; a short session records the links.'
status: draft
task_state: rejected
priority: 4
size: XS
depends_on: [/tasks/upstream-style-ci-setup-python.md]
touches: [.okf/reference/gemrb-reference.md]
tags: [gemrb, upstream, claude-only]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-03T22:00:00Z
---

# Push and open the PR: Upstream: the style check fails on every PR (setup-python@v1 on ubuntu-slim)

Second half of the two-task shape ([GemRB upstream MR conventions](/reference/gemrb-upstream-mrs.md), "Who does what"): [upstream-style-ci-setup-python](/tasks/upstream-style-ci-setup-python.md) prepared the commit (`327a5022a` on `pr-style-ci-setup-python`, worktree `D:\Downloads\gemrb\gemrb-wt\pr-style-ci-setup-python`) and texts.

## Goal
The fork test run has passed "Setup Python", the PR for `pr-style-ci-setup-python` is open on github.com/gemrb/gemrb with its issue, and all links are recorded.

## Steps
1. **Fork test first.** Push `pr-style-ci-setup-python` to `origin` (austinyw/gemrb). Make sure the fork's `master` is close to `upstream/master` and Actions are enabled on the fork, then open a PR inside the fork (`pr-style-ci-setup-python` -> fork's `master`). `pull_request` runs use the PR's merge ref, so the changed `style.yml` is what runs. Check that "Setup Python" passes and pycodestyle and cpp-linter run. Close the fork PR afterwards.
   - If "Setup Python" still fails on ubuntu-slim, stop and reopen [upstream-style-ci-setup-python](/tasks/upstream-style-ci-setup-python.md) with the log. The fallback is to drop the step and use the image's Python 3.12 / pip 24 (check whether its pip refuses installs under PEP 668).
2. Put the fork run link and its result into `D:\Downloads\gemrb\pr-text\pr-style-ci-setup-python.md` (placeholder `<fork run link and result>`). The "I have tested" box is ticked in the draft: untick it if the run didn't happen.
3. Open the issue from `issue-style-ci-setup-python.md`, then the PR from `pr-style-ci-setup-python.md` with `Fixes #<issue>`.
4. A short session checks both against the drafts and the pushed commit, records the links in [GemRB reference](/reference/gemrb-reference.md) and sets this task `done`.

Reopened (user, 2026-12-05): waits for [upstream-style-ci-setup-python](/tasks/upstream-style-ci-setup-python.md) to be verified for real again before the push.

Closed (2026-12-05): not submitted. Upstream already made the same fix in `3acbe48e0` (2026-12-03), see [upstream-style-ci-setup-python](/tasks/upstream-style-ci-setup-python.md).

