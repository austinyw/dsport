---
type: task
title: 'Push and open the PR: fullscreen window size fix'
description: 'The user pushes pr-upstream-fullscreen-window-size and opens the issue and PR prepared by upstream-fullscreen-window-size; a short session records the links.'
status: draft
task_state: done
priority: 4
size: XS
depends_on: [/tasks/upstream-fullscreen-window-size.md]
touches: [.okf/reference/gemrb-reference.md]
tags: [gemrb, upstream, display, claude-only]
generated:
  by: claude-code/claude-fable-5-2
  at: 2026-12-01T22:10:00Z
---

# Push and open the PR: fullscreen window size fix

Second half of the two-task shape ([GemRB upstream MR conventions](/reference/gemrb-upstream-mrs.md), "Who does what"; reshaped 2026-12-02). The user chose (b), a PR (2026-12-02). The rebase, retest and `/code-review medium` are in [upstream-fullscreen-window-size](/tasks/upstream-fullscreen-window-size.md), reopened for it.

**Result (2026-12-02): done.** The user pushed and opened issue https://github.com/gemrb/gemrb/issues/2597 and PR https://github.com/gemrb/gemrb/pull/2598; the PR carries exactly `7618334c1` and starts with `Fixes #2597`. Links recorded in [GemRB reference](/reference/gemrb-reference.md).

## Goal
The PR for `pr-upstream-fullscreen-window-size` is open on github.com/gemrb/gemrb, with its issue, and both links are recorded.

## Steps
1. Before pushing: say whether the shrink also happens without WindowBlinds. If it does, the commit message needs a new first paragraph (a small amend, done in a session before the push). (2026-12-02: a probe run where WindowBlinds did not skin the window kept its size on master, so most likely it does not; the issue text says so.)
2. Push `pr-upstream-fullscreen-window-size` to `origin` (austinyw/gemrb); open the issue from `D:\Downloads\gemrb\pr-text\issue-fullscreen-window-size.md`, then the PR from `pr-fullscreen-window-size.md` with `Fixes #<issue>`.
3. A short session checks both against the drafts and the pushed commits, records the links in [GemRB reference](/reference/gemrb-reference.md) and sets this task `done`. The 0.9.5 backport `test-fullscreen-window-size` stays until [ship-own-gemrb-build](/tasks/ship-own-gemrb-build.md) decides on it.
