---
type: task
title: 'UI mix: BG2-style action bar in DS art'
description: 'The bottom action bar (attack, guard, talk, quick weapons, quick spells and psionics, special abilities) in the chosen layout and DS art. Layout (user, 2026-12-06): mockup A, BG2 columns: the action bar right of the message log in the bottom panel, see [UI mix](/ideas/ui-mix.md) "Layout mockups".'
status: draft
task_state: done
priority: 5
size: M
depends_on: [/tasks/ui-mix-layout-choice.md, /tasks/art-ui-panels.md]
touches: [gemrb/GUIScripts/darksun/DSActionBar.py, gemrb/GUIScripts/darksun/DSDialogUI.py, tests/scenarios/ui_action_bar.json]
tags: [ui]
verify: [ui_action_bar]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-05T13:00:00Z
---

# UI mix: BG2-style action bar in DS art

**Opened (user, 2026-12-05):** split from the epic [phase-4-rules-ui](/tasks/phase-4-rules-ui.md) when the user asked to break every epic into real tasks; priority set by the agent.

## Goal
The bottom action bar (attack, guard, talk, quick weapons, quick spells and psionics, special abilities) in the chosen layout and DS art. Layout (user, 2026-12-06): mockup A, BG2 columns: the action bar right of the message log in the bottom panel, see [UI mix](/ideas/ui-mix.md) "Layout mockups".

## Context
The in-game UI today is mostly the GemRB demo's placeholder ([Dark Sun way or GemRB way](/decisions/ds-vs-gemrb.md), "Overall UI"); the goal is a mix of the original and BG2 ([UI mix](/ideas/ui-mix.md)). DS1 panel art is in RESOURCE.GFF (WIND/BUTN/BMP; `tools/dialogui.py` and `tools/storeui.py` show how to cut it). Build to the layout chosen in [ui-mix-layout](/tasks/ui-mix-layout.md).

## Do
- Buttons per the chosen layout; quick slots follow the selected PC.
- Scenario: the attack button then a click on a hostile creature starts an attack (game-set check).

## Done when
The window or bar works through the real buttons in a scenario, a shot shows the DS look, and all scenarios pass.

**Result (2026-12-10):** done. `DSActionBar.py`: mockup A's 2 x 5 bar of DS ICONs (talk, melee, missile, guard, abilities chooser; quick spells 1-3, stop, pause) as controls 100-109 at the right end of MSGWIN, which `DSDialogUI` makes 190 px high in the `DSUIMix.Frame` stone (hidden in dialogs). Scenario `ui_action_bar` (PASS): layout, quick spell 1 follows the selected PC, chooser opens and closes by real presses, melee press + click on the hostile drummer makes Player1 (Torvak) attack it, dialog layout hides the bar. Fix found on the way: closing the chooser inside the press handler left the next attack click doing nothing (2 of 2 FAIL; close from a `py` step PASS); it now closes on a 1 ms timer (pitfalls.md). Follow-ups: [ds1-quick-weapon-slots](/tasks/ds1-quick-weapon-slots.md), [psionic-power-icons](/tasks/psionic-power-icons.md).

**Result after Verifier fail 1 (2026-12-10):** done. (1) `psionics_psp_pool` failed because the branch predated main's fix 993d9902 (baseline-regression-2026-12-10-1); main merged in, it passes in the full DS1 run. (2) After the merge (main's harness now drives input in game) `ui_action_bar`'s attack check failed in 5 of 12 runs of the unchanged scenario. run.log showed why: the hostile drummer went for Kitik and Torvak's path to it was abandoned, or it walked under the click. A GAMEWIN focus after the chooser closes looked like a fix (3 of 3) but the scenario passes 4 of 4 without it, so it is not in the code. The scenario now stands Torvak next to the drummer, sends the rest of the party south and gives Torvak 200 HP (the drummer's hits once opened the death window): 6 of 6 PASS, 4 of 4 more without the focus change (new pitfalls.md entry). No change to `DSActionBar.py` in this round. (3) Full suites on this branch: DS1 `--all -j4` 175/176, DS2 `--all --ds2 -j4` 36/37 (quarantined 2/2). The one failure in each also fails on main, with the same messages, in main's own runs at 07:04 and 07:06: `ui_portrait_column` step 9 "no inventory window after the double click" (open suite-fix task [ui-portrait-column-double-click](/tasks/ui-portrait-column-double-click.md)) and `ds2_exit_d2rg01` "Exit0 takes the party to D2RG32" (open task [ds2-exit-walk-in](/tasks/ds2-exit-walk-in.md)). Neither scenario touches the action bar.

**Result after Finish refusal 1 (2026-12-10):** done. The refusal's two scenarios fail on main, not here: `ds2_exit_d2rg01` was fixed on main (suite-fix-dummy-input-keys, 630e9f69) and is merged in (4ef24b15, pitfalls.md conflict kept both sides); `ui_portrait_column` is main's open suite-fix [ui-portrait-column-double-click](/tasks/ui-portrait-column-double-click.md). `session.py gate ui-action-bar --build` on the merged branch: DS1 15/15, DS2 12/12, finish precheck passed. No code change in this round.

## Verifier

### Verifier fail 1 (2026-12-10)

Reasons: The "all scenarios pass" line was not met in my runs. In DS1 `psionics_psp_pool` failed 2 of 2 on this branch: after RestParty the pool read 32/40 instead of full, so a DSPS155 cast seems to fire after the rest. I couldn't check whether main fails the same way, because test runs were blocked mid-verification. The DS2 suite never completed (its run stopped after `ds2_area_load_screen` FAIL, probably killed by the worker stop). The author should show `psionics_psp_pool` passing on this branch, or failing the same way on main with a stated reason, and give a complete passing `--all --ds2` run before the task counts as done.

- check-done-when: fail - `harness.py ui_action_bar` passed (4/4, 32s, the shot shows the stone panel with the 2 x 5 DS icon bar), but my DS1 `harness.py --all -j4` ended "171/172 passed" with `psionics_psp_pool` failing twice (step 13 "AssertionError: (32, 40)", step 16 "(24, 40)"), and my DS2 `--all --ds2` was cut off at `ds2_area_load_screen` FAIL, so "all scenarios pass" is not shown.
- check-scenarios: pass - `ui_action_bar` presses MSGWIN 101 for real, asserts TARGET_MODE_ATTACK, clicks DS325_2, and the combat log shows "Torvak -> Drummer: Hit"; the chooser is opened and closed by real presses of 104, and quick spell 1's tooltip is checked after a real GameSelectPC change (the dialog-layout step calls `_layout` directly, but that is a side check).
- check-loosened: pass - `git diff main...HEAD --stat -- tests/` shows only the new `tests/scenarios/ui_action_bar.json` (35 insertions), so no existing scenario was changed.
- check-todo-delta: n/a - the branch changes only GUIScripts, the task files and one scenario, with no ds1_/ds2_ translator or script patch.
- check-followups: pass - `ds1-quick-weapon-slots` (quick weapon slots stay on the fist after arming a PC) and `psionic-power-icons` (icon BAMs for the psionic SPLs) are new scope the task's Result explicitly hands off, not parts of its "Done when".

## Finish

### Finish refusal 1 (2026-12-10)

Reason: gate-failed rerun still failed: ds1:ui_portrait_column, ds2:ds2_exit_d2rg01

### Finish refusal 2 (2026-12-10)

Reason: gate-failed rerun still failed: ds1:ui_portrait_column

Result after finish refusal 2 (2026-12-10): merged main (ui-portrait-column-double-click fix included); gate rerun on the merge commit.
