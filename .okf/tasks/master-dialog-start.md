---
type: task
title: 'GemRB master: some dialogs do not start (talk clicks, prisoner, arena)'
description: 'On a master build talk_click_serf, talk_click_far_serf and prisoner_free report "dialog did not start", and arena_opening, bout_pacing, hostile_turn miss one or two expects.'
status: draft
task_state: done
verify_none: Documentation and triage only. Six existing DS1 scenarios run against fade-before-install.
priority: 5
size: M
depends_on: [/tasks/ds-on-gemrb-master.md]
touches: [tools/translate/dlgbuild.py, gemrb/GUIScripts/darksun/DSDialogUI.py, tests/scenarios]
tags: [gemrb, upstream, compatibility, dialog]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-02T23:40:00Z
---

# GemRB master: some dialogs do not start (talk clicks, prisoner, arena)

## Goal
**Result** (2026-12-16) — Arena passed 25/25, three creature clicks timed out and two combat reports lost names after f728a909a. See [master evidence](/reference/gemrb-reference.md#master-dialog-recheck) and proposed master-creature-click-trace and master-combat-log-names.

We know why these scenarios fail on GemRB master and what it takes to make them pass there (our fix, or an upstream report), without breaking `ship-install`.

## Context
- Found by [ds-on-gemrb-master](/tasks/ds-on-gemrb-master.md) (2026-12-02), full suite on a worktree build against `pr-upstream-fullscreen-window-size-install` (master 1900789bd): 86 scenarios pass.
- `talk_click_serf`, `talk_click_far_serf`: step 1 `dialog did not start` (clicking a creature to talk). `prisoner_free`: step 7 `dialog did not start`. These pass on ship.
- `arena_opening` 23/24 expects (step 22 `dialog did not start`), `bout_pacing` 5/7, `hostile_turn` 9/10: read their `report.txt` for which expects fail.
- Master changed `GameControl`/dialog code since 0.9.5; compare with `git -C D:\Downloads\gemrb\gemrb-wt\pr-upstream-fullscreen-window-size log b33f0e727..HEAD -- gemrb/core/GUI/GameControl.cpp gemrb/core/DialogHandler.cpp`. Possibly the same GUIScripts drift as [master-guiscripts-api-drift](/tasks/master-guiscripts-api-drift.md): check `run.log` for Python errors first.

## Done when
Each scenario's cause is written down, and they pass on master or the remaining work is filed.
