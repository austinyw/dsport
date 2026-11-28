---
type: task
title: 'Talk range guards'
description: 'Translate GPL RANGE conditions in dialogs instead of assuming them true, so "too far away" guards no longer cut whole talks to one line.'
status: draft
task_state: done
priority: 1
size: M
depends_on: []
touches: [tools/translate/dlgbuild.py, tools/translate/core.py, tools/translate/try_dialog.py, gemrb/GUIScripts/darksun/DSHarness.py]
tags: [dialog, translator]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-11-27T23:00:00Z
---

# Talk range guards

## Goal
Found by [Dialog portrait gaps](/tasks/dialog-portrait-gaps.md) (2026-11-27): DialogBuilder cannot translate `RANGE(a, b) <op> n`, assumes it true, and so cuts talks short. The Serf (G0600001, D1RG26), the Announcer (G108014E and G1080001, D1RG12), G154014C and S002F0D3 build as one state: "You are too far away to talk to ...". The real talk behind the guard never shows. 166 dialog files carry a RANGE condition assumed true (e.g. `RANGE(gname[5], name(-285)) < 20`, `== 999` / `!= 999` for "not in the area").

Result (2026-11-28): `core.range_formula` translates RANGE to `Range`/`InMyArea` (see translator-internals). The Serf (G0600001) builds 66 states, the Announcer (G108014E) 33; dialog RANGE notes 310 -> 24; portrait_gaps lists only the Outcast. Scenario `talk_range_guard` (talk step). The harness now takes `Range()` as true in dialog triggers (EvaluateString can't measure from the speaker). Clicking a serf still opens nothing: new task [talk-unreachable-npc](/tasks/talk-unreachable-npc.md).

## Context
- `dlgbuild.cond_of`: untranslatable -> true, except an exit guard that runs straight into EXIT_GPL with no text (`exit_guard`). The range guard prints a line first, so it is not taken as one.
- GemRB walks the talker into talk range before a talk starts, so in a talk handler the "too far" branch (`RANGE(talker, speaker) > n`) is false at start.
- IE has `Range(object, n)` (less than n) and `!Range`, and `InMyArea` / `!InMyArea` (area presence, DS's 999). Check the units against DS's RANGE (gpl.md, core.py).

## Approach
- Translate RANGE comparisons to `Range`/`!Range` triggers where both objects map to IE objects; 999 -> `InMyArea`.
- Where a side does not map, a talk-handler range guard (`RANGE(gname[5]/[6], gname[7]) > n` whose branch prints and exits) is assumed false.
- Rerun `tools/portrait_gaps.py`: the Serf and the Announcer should drop out.

## Done when
A scenario talking to the Serf (or the Announcer) gets past the first line; all scenarios pass.

## Depends on
- Nothing.
