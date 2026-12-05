---
type: task
title: 'Open the issue: PERMITS_OBJECT_TO_FUNCTION_CAST check never compiles'
description: 'The user opens the GemRB issue drafted by upstream-cmake-object-cast-check; a short session records the link and, if the maintainers pick a fix, files the PR work task.'
status: draft
task_state: rejected
priority: 8
size: XS
depends_on: [/tasks/upstream-cmake-object-cast-check.md]
touches: [.okf/reference/gemrb-reference.md]
tags: [gemrb, upstream, claude-only]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-04T00:00:00Z
---

# Open the issue: PERMITS_OBJECT_TO_FUNCTION_CAST check never compiles

Second half of the two-task shape ([GemRB upstream MR conventions](/reference/gemrb-upstream-mrs.md), "Who does what"): [upstream-cmake-object-cast-check](/tasks/upstream-cmake-object-cast-check.md) drafted the issue. Issue only, no branch: the draft asks the maintainers whether to fix the snippet or drop the check.

## Goal
The issue is open on github.com/gemrb/gemrb and its link is recorded.

## Steps
1. The user opens the issue from `D:\Downloads\gemrb\pr-text\issue-cmake-object-cast-check.md` (title on its first line).
2. A short session checks it against the draft and records the link in [GemRB reference](/reference/gemrb-reference.md).
3. When a maintainer answers which fix they want, file a `proposed` work task `upstream-cmake-object-cast-fix` (drop the check: `config.cmake`, `cmake_config.h.in`, the `#else` branch and `<cassert>` in `PluginLoader.cpp`; or wrap the snippet in `int main()`), then set this task `done`.

Closed (user, 2026-12-05): the issue is not opened. The check only misleads; PluginLoader takes the portable path either way.
