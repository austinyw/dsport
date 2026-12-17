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
**Result** (2026-12-17) — Causes found; the remaining work is filed. Evidence: [master dialog recheck](/reference/gemrb-reference.md#master-dialog-recheck).
- `talk_click_serf`, `talk_click_far_serf`, `prisoner_free`: master's `Selectable::IsOver` leaves out the left and top edge of a small creature's own tile, so the click selects no actor and no talk is queued. Changing two comparisons in a private master build took them from 0/3 to 3/3. Filed as [upstream-isover-tile-edge](/tasks/upstream-isover-tile-edge.md).
- `hostile_turn`, `bout_pacing`: upstream f728a909a moved the attack header to another log channel, so the harness loses the names. Filed as [master-combat-log-names](/tasks/master-combat-log-names.md).
- `arena_opening`: passes 25/25 on master.

We know why these scenarios fail on GemRB master and what it takes to make them pass there (our fix, or an upstream report), without breaking `ship-install`.

## Context
- Found by [ds-on-gemrb-master](/tasks/ds-on-gemrb-master.md) (2026-12-02), full suite on a worktree build against `pr-upstream-fullscreen-window-size-install` (master 1900789bd): 86 scenarios pass.
- `talk_click_serf`, `talk_click_far_serf`: step 1 `dialog did not start` (clicking a creature to talk). `prisoner_free`: step 7 `dialog did not start`. These pass on ship.
- `arena_opening` 23/24 expects (step 22 `dialog did not start`), `bout_pacing` 5/7, `hostile_turn` 9/10: read their `report.txt` for which expects fail.
- Master changed `GameControl`/dialog code since 0.9.5; compare with `git -C D:\Downloads\gemrb\gemrb-wt\pr-upstream-fullscreen-window-size log b33f0e727..HEAD -- gemrb/core/GUI/GameControl.cpp gemrb/core/DialogHandler.cpp`. Possibly the same GUIScripts drift as [master-guiscripts-api-drift](/tasks/master-guiscripts-api-drift.md): check `run.log` for Python errors first.

## Done when
Each scenario's cause is written down, and they pass on master or the remaining work is filed.

## Verifier

### Verifier fail 1 (2026-12-16)

Reasons: Establish and document why both serf clicks and the freed prisoner click fail on master, distinguishing actor selection, talk dispatch and dialog detection with evidence. The implementation fix or upstream report can remain a follow-up.

- check-done-when: fail - My `tools/harness.py --all -j 4 --retry 0` six-case run returned 1/6 passed, and the reference explicitly leaves the cause of all three creature-click timeouts unresolved.
- check-scenarios: n/a - `git diff main...HEAD -- tests/` produced no output.
- check-loosened: pass - `git diff main...HEAD -- tests/` showed no changes to existing assertions, waits or timeouts.
- check-todo-delta: n/a - `git diff main...HEAD --name-only` listed only six `.okf` files.
- check-followups: fail - `Get-Content .okf/tasks/master-creature-click-trace.md -Tail 7` assigns the unresolved click diagnosis to a follow-up despite the parent requiring each cause to be documented.
