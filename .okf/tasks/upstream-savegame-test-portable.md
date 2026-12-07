---
type: task
title: 'Upstream PR: make Test_SaveGame work outside a Linux build tree'
description: 'Test_SaveGame.cpp writes per-game cfgs with Linux build-relative paths (PluginsPath = ../plugins), looks them up as "./<game>.cfg" (never matches the backslash PathJoinExt on Windows) and runs saveDiffer.sh; with a saveTesting.ini it only works on Linux.'
status: draft
task_state: rejected
rejected_reason: 'Not related to the port and not critical (user, 2026-12-06; user-answers-2026-12-06c)'
priority: 8
size: S
depends_on: [/tasks/upstream-live-tests-windows-submit.md]
touches: [gemrb-wt/pr-savegame-test-portable]
tags: [gemrb, upstream, tests, claude-only]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-03T23:00:00Z
---

# Upstream PR: make Test_SaveGame work outside a Linux build tree

## Goal
With a `tests/resources/saves/saveTesting.ini` listing a local game, `SaveGameTest` runs (not skips) on our VS 2022 build.

## Context
Found by the `/code-review medium` of [upstream-live-tests-windows](/tasks/upstream-live-tests-windows.md), which removed the guard so the suite now builds on Windows/macOS but skips there without an ini (as on the bots). `Test_SaveGame.cpp` ~58-82: `GemRBPath = ../../../gemrb/`, `PluginsPath = ../plugins`, `SavePath = ../../../gemrb/tests/resources` relative to `<build>/gemrb/core`; the cfg set is keyed by `PathJoinExt<false>(".", gameType, "cfg")` but looked up as `fmt::format("./{}.cfg")`; the diff step calls `system("tests/resources/saves/saveDiffer.sh ...")`.

## Steps
1. Wait until the live-tests PR is merged (it generates `tester.cfg` in the working dir: reuse its GemRBPath/PluginsPath, e.g. read them from `tester.cfg`).
2. Fix the lookup key, take the paths from the generated config, and skip or port the shell diff on Windows.
3. Test with a real game (BG1/BG2 from the user's installs, see the gemrb reference), lint, `/code-review medium <target>`, drafts, `-submit` task.
