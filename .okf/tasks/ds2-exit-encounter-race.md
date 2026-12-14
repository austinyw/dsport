---
type: task
title: 'DS2 D2RG01: encounter NOORDERS dialog drops the exit dialog''s Yes actions'
description: 'With object 3508''s NOORDERS loop (PN3508_1) on, S0304D5A''s Yes reply at D2RG01 Exit0 sometimes never travels: S045D078 opens and the queued LeaveAreaLUA/gflag actions are lost. Timing-dependent; no suite scenario covers it (both exit scenarios pin PN3508_1 = 9).'
status: draft
task_state: proposed
parent: ds2-exit-walk-in
priority: 3
size: M
touches: [tools/translate/dlgbuild.py, tests/scenarios]
tags: [ds2, translator]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-13T00:00:00Z
---

# DS2 D2RG01: encounter NOORDERS dialog drops the exit dialog's Yes actions

**Opened (agent, 2026-12-13):** from [ds2-exit-walk-in](/tasks/ds2-exit-walk-in.md). That task showed walking into an exit works once the whole party walks (scenario `ds2_exit_walk_in`), but its evidence also records a race: with `PN3508_1` left at its default, a click on Exit0 then Yes travelled only 2 of 4 runs under `-j4`, and `ds2_exit_d2rg01` failed every run after an unrelated DSHotkeys.py change. Every failing run opened `s045d078.dlg` (object 3508's NOORDERS loop, GPL 45@0x0a46) and the harness reported "trace var mismatch": transition 15's actions (gflag[83], gnum[22] = 256, LeaveAreaLUA D2RG32) never ran.

**Why it matters:** in a real game the player can hit the same race and stay in D2RG01 after answering Yes.

**Leads:** whether the encounter's StartDialogOverride (or its dialog start) clears Player1's action queue while the Yes reply's actions are still queued; what the original engine does when a NOORDERS dialog fires during another dialog's actions (guard in dlgbuild.py, e.g. skip while `InDialog` / a party action is pending).

## Done when
A scenario with the NOORDERS loop on (no `PN3508_1` pin) says Yes at Exit0 and travels on 5 of 5 `-j4` runs, with a fix in the translator or a recorded reason GemRB cannot.
