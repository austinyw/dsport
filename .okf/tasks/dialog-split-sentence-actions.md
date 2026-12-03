---
type: task
title: 'Merge a sentence cut by a switch when an action sits between them'
description: 'dialog-switch-print-merge only carries an unfinished sentence through pure control flow; text, then a SetGlobal, then a switch (G0220001 s20 -> "boots be free of sand.") is still one page per piece.'
status: draft
task_state: done
priority: 5
size: M
depends_on: []
touches: [tools/translate/dlgbuild.py, tests/scenarios/ability_roll_chains.json, tests/scenarios/stat_roll_dagger.json, .okf/translation/translator-internals.md]
tags: [translator, dialogs, text]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-01T23:50:00Z
---

# Merge a sentence cut by a switch when an action sits between them

## Goal
A sentence the GPL prints in pieces around a switch reads as one page per case even when the script runs an action (a flag write) between the first piece and the switch.

**Result (2026-12-02):** the stat-roll success halves were not cut by an action but by the ENDIF an IF without ELSE falls to; a carried sentence now passes `PREFIX_NOOP` (ENDIF, trace no-ops) and `quiet_set` SETs (static number into a named variable). G0760063 s8 and G1350001 s14 are one page each (scenarios ability_roll_chains, stat_roll_dagger); no TOO BIG; G2010001 1444 states; G1870250 967 -> 1285 states. G0220001's farewell is cut by a random switch: [dialog-split-sentence-random](/tasks/dialog-split-sentence-random.md).

## Context
[dialog-switch-print-merge](/tasks/dialog-switch-print-merge.md) added `DialogBuilder.split_text` / `prefix_flow` / `flush_prefix` (`tools/translate/dlgbuild.py`): text without sentence-end punctuation, followed only by control flow (and the effect-free ACCUM of an IF) up to a switch, is carried as `env['prefix']` into each case. Any action on the way flushes it as its own page, as before, and so does a random fork (`menu_trans` would keep one case if it moved up into a reply). Built `.d` files still hold about 410 SAYs that start with a comma or a lowercase letter (main had 817), e.g. the success halves of two stat rolls (`G0760063` s8 '<CHARNAME> yanks at the chains' -> s9 ', snapping them like twigs.'; `G1350001` s14 'Dagger is' -> s15 'impressed by your strength.', scenarios ability_roll_chains and stat_roll_dagger) while their failure halves are now one page, and `G0220001` s20 "You may wish to visit Larissa's wagon. ... may your" then `SET GF129 = 1`, then a RandomNum switch printing "boots be free of sand." / "head be shaded from the sun." / "water skins never run dry."; `G0120064`, `G0250001`, `G0270001` (", Tobrian, and Jark.") have more. Some of the rest are random switches, which need their own answer (keeping them on the cut page is what menu_trans requires).

## Approach
Sample the remaining fragments (a script over `work/ds1/src/dlg/*.d` for SAYs starting with `,`/lowercase, then the GPL around each) and sort them by what stops the merge. For SetGlobal-only actions (IE_DLG_IMMEDIATE, `stale_writes` empty) that the switch does not read dynamically, let `prefix_flow` / `split_text` pass them: they move onto the transition into the merged state. Check the TOO BIG list and `.d` sizes against main (resume.md pitfalls).

## Done when
The stat-roll success pages above read as one page each (update their scenarios' trace numbers), the fragment count drops with no new TOO BIG dialog, and G2010001 stays under `MAX_STATES` (resume.md).

## Depends on
- None
