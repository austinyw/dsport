---
type: task
title: 'Push and open the PR: Raspberry Pi GLES configure order'
description: 'The user pushes pr-cmake-rpi-gles-order and opens the issue and PR prepared by upstream-cmake-rpi-gles-order; a short session records the links.'
status: draft
task_state: rejected
priority: 4
size: XS
depends_on: [/tasks/upstream-cmake-rpi-gles-order.md]
touches: [.okf/reference/gemrb-reference.md]
tags: [gemrb, upstream, build, display, claude-only]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-02T23:59:00Z
---

# Push and open the PR: Raspberry Pi GLES configure order

Second half of the two-task shape ([GemRB upstream MR conventions](/reference/gemrb-upstream-mrs.md), "Who does what") for [upstream-cmake-rpi-gles-order](/tasks/upstream-cmake-rpi-gles-order.md).

## Goal
The PR for `pr-cmake-rpi-gles-order` is open on github.com/gemrb/gemrb, with its issue, and both links are recorded.

## Steps
1. Optional before pushing: run `/code-review medium` on `pr-cmake-rpi-gles-order` (the worker could not; it reviewed the 5-line diff itself). Not testable on a Pi here; the evidence is the forced-RPi configure in the work task.
2. Push `pr-cmake-rpi-gles-order` (commit 67ea3e5fd, based on master, independent of the efx and platform-scope PRs) to `origin`; open the issue from `D:\Downloads\gemrb\pr-text\issue-cmake-rpi-gles-order.md`, then the PR from `pr-cmake-rpi-gles-order.md` with `Fixes #<issue>` (fill in or drop the `#<platform-scope PR>` line).
3. A short session checks both against the drafts and the pushed commit, records the links in [GemRB reference](/reference/gemrb-reference.md), sets this task `done`, and may remove the build dirs `D:\Downloads\gemrb\gemrb-build\rpi-gles-*`.

Closed (user, 2026-12-05): not submitted. The fix was only shown with a faked `RPI` configure (no Pi), which the "Everything verified for real" rule in GemRB upstream MR conventions does not accept.
