---
type: task
title: 'Drop the local live-test shims from gemrb_build.py once upstream runs the suites on Windows'
description: 'After pr-live-tests-windows is merged upstream, remove tools/gemrb_live_tests.cmake (CMAKE_PROJECT_INCLUDE) and fix_tester_cfg from tools/gemrb_build.py.'
status: draft
task_state: rejected
rejected_reason: 'Not related to the port and not critical (user, 2026-12-06; user-answers-2026-12-06c)'
priority: 9
size: XS
depends_on: [/tasks/upstream-live-tests-windows-submit.md]
touches: [tools/gemrb_build.py, tools/gemrb_live_tests.cmake]
tags: [tools, gemrb]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-03T23:00:00Z
---

# Drop the local live-test shims

## Goal
`tools/gemrb_build.py` has no `gemrb_live_tests.cmake` injection and no `fix_tester_cfg`, and `--only test` still reports the live suites on a build of current upstream master.

## Context
[upstream-live-tests-windows](/tasks/upstream-live-tests-windows.md) removes the guard and generates `tester.cfg` per config in the tests' working dir; on that branch both shims are already inert. Only start once [the submit task](/tasks/upstream-live-tests-windows-submit.md) records the PR as merged. Older source trees (e.g. a 0.9.5 `ship` build) still need the shims: keep them if such builds still run tests, or gate them on the source having the guard (`git grep "excluding non-linux"`).

## Steps
1. Check which source trees `gemrb_build.py --only test` is still used on.
2. Remove or gate the shims, update the tool's docstring and `.okf/reference/gemrb-source-build.md`, run a build + `--only test`.
