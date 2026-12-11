---
type: task
title: 'UI mix: journal window in a DS frame'
description: 'The BG2 journal window (quests, done quests, entries) restyled to DS art.'
status: draft
task_state: open
priority: 6
size: S
depends_on: [/tasks/ui-mix-layout-choice.md, /tasks/art-ui-panels.md]
touches: [gemrb/GUIScripts/darksun/DSJournal.py, gemrb/GUIScripts/darksun/DSUIMix.py, tests/scenarios/ui_hotkeys.json, tests/scenarios/ui_journal_window.json, gemrb/override/keymap.ini, gemrb/override/keymap.2da, gemrb/GUIScripts/darksun/DSHarness.py, tools/harness.py]
verify: [ui_journal_window, ui_hotkeys, ui_window_ids, walk_jog_toggle, journal_escape]
tags: [ui]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-05T13:00:00Z
---

# UI mix: journal window in a DS frame

**Opened (user, 2026-12-05):** split from the epic [phase-4-rules-ui](/tasks/phase-4-rules-ui.md) when the user asked to break every epic into real tasks; priority set by the agent.

## Goal
The BG2 journal window (quests, done quests, entries) restyled to DS art.

## Context
The in-game UI today is mostly the GemRB demo's placeholder ([Dark Sun way or GemRB way](/decisions/ds-vs-gemrb.md), "Overall UI"); the goal is a mix of the original and BG2 ([UI mix](/ideas/ui-mix.md)). DS1 panel art is in RESOURCE.GFF (WIND/BUTN/BMP; `tools/dialogui.py` and `tools/storeui.py` show how to cut it). Build to the layout chosen in [ui-mix-layout](/tasks/ui-mix-layout.md).

## Do
- Restyle the journal; keep its BG2 sections.
- Scenario: open the journal after a quest entry is set and check the entry is listed.

## Done when
The window or bar works through the real buttons in a scenario, a shot shows the DS look, and all scenarios pass.

**Result:** done. `gemrb/GUIScripts/darksun/DSJournal.py` (run by `DSUIMix.Install`): BG2's journal built in code (DS has no `GUIJRNL.chu`; the demo's `GUIJRNL.py` is empty), alias `WIN_JRNL`, a modal stone window (`DSUIMix.Frame`, 760x560 at most) that pauses the game quietly while open. BG2's sections are four BTNHOR radio tabs: Quests (section 1), Done quests (2), Journal (0), Notes (3/4). The text area lists every chapter's entries newest first as a gold title, a "Day N, hour H" line and the text. Close or Esc shuts it and restores the pause state. The **J** key opens and closes it (`override/keymap.ini` + `keymap.2da` -> `DSJournal.ToggleJournalWindow`, the function the menu column should call); the harness learned the `j` key (`DSHarness._SDL_KEYS`, `harness.py` `KEYS`). Scenario `ui_journal_window` (DS1): GF548 adds the escape quest, a posted J opens the journal on Quests with the entry, real presses on Done quests (empty) and Quests (entry back), Close shuts it and unpauses; shot `ui_journal_window` shows the DS look. Two GemRB facts went into `gemrb-facts.md` (GUI): a script-made TextArea asserts on `[color]` until `SetColor` is called, and binding a radio button writes its var.
Limits: the BTNHOR tab art's left curl overhangs each tab and its pressed frame barely differs, so the open tab is not clearly marked; no scrollbar (the mouse wheel scrolls); no user-note editing (BG2's Add needs its CHU sub-windows).

## Finish

### Finish refusal 1 (2026-12-10)

Reason: REFUSED conflict .okf/ideas/ui-mix.md ui-journal-window: merge conflict in .okf/ideas/ui-mix.md: aborted. In the worktree run `git merge main`, resolve, retest, commit, then finish again. Auto-merging .okf/engine/gemrb-facts.md Auto-merging .okf/ideas/ui-mix.md CONFLICT (content): Merge conflict in .okf/ideas/ui-mix.md Auto-merging gemrb/GUIScripts/darksun/DSHarness.py Automatic merge failed; fix conflicts and then commit the result.

Resolved (2026-12-10): merged main, kept both the Journal and the Map window / Character record lines in `.okf/ideas/ui-mix.md`; retested through `session.py gate --build`.

## Verifier

### Verifier fail 1 (2026-12-10)

Reasons: The check is incomplete, not a code defect: the user's workers.stop file ended my DS2 run partway (27 scenarios passed, none failed) and the hook then refused any more runs, and my DS1 run took no screenshot because it used dummy video; rerun the full DS2 suite and `tools/harness.py ui_journal_window --video hidden` to get the shot, then verify again with nothing changed if both pass.

- check-done-when: fail - My DS1 run passed 185/185 including `ui_journal_window`, `journal_escape` and `walk_jog_toggle` (build/verify_ds1_all.log), but its dummy-video run skipped the shot, and my DS2 run (build/verify_ds2_all.log) stopped after 27 passes because the workers.stop file ended runs, so "a shot shows the DS look" and "all scenarios pass" are not shown by my own runs.
- check-scenarios: pass - The diff of tests/scenarios/ui_journal_window.json shows it only uses `do SetGlobal(GF548)` to set the quest entry, then opens the journal with a real `j` key through keymap.ini/keymap.2da (its log expect matched `RunFunction(DSJournal::ToggleJournalWindow)`) and drives the tabs and Close with real `press` steps; its expects read journal text and pause state the scenario did not set itself.
- check-loosened: pass - `git diff main...HEAD -- tests/` shows only the new file ui_journal_window.json; no existing scenario was changed.
- check-todo-delta: n/a - This is a UI task (DSJournal.py, keymap, harness key) with no translator changes.
- check-followups: pass - The branch adds only .okf/tasks/ui-journal-tabs-polish.md (marking the open tab and adding a scrollbar), which the task lists as Limits, not as part of its "Done when".

Resolved (2026-12-10, no code change): reran everything the verifier was missing on the same code. `session.py gate ui-journal-window --build` passed DS1 and DS2 and printed "finish precheck passed". `tools/harness.py ui_journal_window --video hidden` passed and wrote `build/harness/current/shots/ui_journal_window.png`, which shows the stone frame, the four tabs and the "Escape from the Slave Pens" entry on Quests. `tools/harness.py --all --ds2` passed 46/46 (`build/ds2_all.log`).

### Verifier fail 2 (2026-12-10)

Reasons: The check is incomplete, not a code defect: the user's `work/workers.stop` file appeared during my full DS2 run and killed it (`ds2_ask_yes_no_set` and `ds2_death_party_of_one` failed 2 seconds after the stop file was written), and the hook then refused all further runs, so I could not show that every scenario passes; once the user removes the stop file, verify again with nothing changed, including a full DS1 and DS2 run (`ui_journal_window` with its shot already passed in my run).

- check-done-when: fail - My `ui_journal_window --video hidden` run passed and its screenshot shows the DS look, but my full DS2 run was cut off when the user's `work/workers.stop` appeared (12 passed, then `ds2_ask_yes_no_set` and `ds2_death_party_of_one` ended as FAIL 2 seconds after the stop file was written) and the hook then refused all further runs, so "all scenarios pass" is not shown by my own runs.
- check-scenarios: pass - `tests/scenarios/ui_journal_window.json` sets the quest only with `do SetGlobal(GF548)`, opens the journal with a real `j` key (my run matched the expect for `RunFunction(DSJournal::ToggleJournalWindow)`), drives the tabs and Close with real `press` steps, and checks journal text and pause state that the scenario never set itself.
- check-loosened: pass - `git diff main...HEAD -- tests/` shows only the new `ui_journal_window.json`; no existing scenario was changed.
- check-todo-delta: n/a - This is a UI task (`DSJournal.py`, keymap files, a harness key) with no translator changes.
- check-followups: pass - The branch files only `.okf/tasks/ui-journal-tabs-polish.md` (marking the open tab, adding a scrollbar), which the task lists under Limits, not in its "Done when".

**Question (workers.py):** the verifier sent this task back 2 times. Fix it by hand, rewrite its "Done when", or merge it anyway (`session.py finish --force`, yours alone)?

**Answer (user, 2026-12-10):** re-verify with nothing changed. Both fails came from the workers.stop file, not from the code. The next session only sets `task_state: done` again (after refreshing the gate if needed), so the verifier runs once more with no stop file.

Resolved (2026-12-11): the re-run gate first failed for reasons outside the task (`items_inventory` hit SDL "Out of memory" and the run died on "paging file is too small" while a ComfyUI process held 31 GB; `ds2_exit_d2rg01` failed because the branch was 248 commits behind main, which had already fixed that scenario). Merged main: kept both keymap keys (V portrait column, J journal) in `keymap.ini`/`keymap.2da`, `harness.py` `KEYS` and `DSHarness._SDL_KEYS`, and both ui-mix lines. After the merge `ui_journal_window` failed for real: main's `DSMenuButtons` uses window id 80, the journal's id, so `CreateView` raised "null ref"; the journal now uses 82 (pitfall added). Also added `DSJournal.Toggle` (= `ToggleJournalWindow`), the name the menu column's journal button looks up, so that button now opens this window. Then `session.py gate ui-journal-window --build` passed DS1 and DS2.

### Finish refusal 2 (2026-12-11)

Reason: gate-failed rerun still failed: ds1:count_creatures_cap, ds1:lever_guards, ds1:set_door

Resolved (2026-12-11): the branch was 97 commits behind main, which had reworked the keys and window ids. Merged main: main's `keymap.ini`/`keymap.2da` now bind J to `DSHotkeys.Journal`, which presses the menu column's journal button (`DSJournal.Toggle`), so the journal's own keymap row went away and `ui_journal_window` now expects `RunFunction(DSHotkeys::Journal)`. Main's `DSUIMix.WINDOW_IDS` gave 82 to `DSABIL`, so the journal is registered there as `WIN_JRNL: 85`. `ui_hotkeys` (main) checked `WIN_TOP` for J "once DSJournal exists"; it now checks `WIN_JRNL` opens and `DSJournal.Close()` shuts it. Both pitfall lines kept.

### Finish refusal 3 (2026-12-11)

Reason: gate-failed rerun still failed: ds1:count_creatures_cap, ds1:dialog_event_cell_row, ds1:lever_guards, ds1:set_door

Resolved (2026-12-11): not this branch. `build/vfy3_main4.log` shows main failed `lever_guards`, `set_door` and `count_creatures_cap` the same way (filed as [baseline-regression-2026-12-11-1](/tasks/baseline-regression-2026-12-11-1.md), since fixed on main). Merged main (49 commits, no conflicts) and reran `session.py gate ui-journal-window --build`. Parked: that gate's DS2 build died silently (`build/gate4.log`); after reseeding `work/ds2` from main (pitfall, Stage A), the next gate's DS1 and DS2 runs both stopped at once because the user's `work/workers.stop` was present (`build/gate5.log`). Next session: once the stop file is gone, check `work/ds2` holds main's Stage A (only `src.next` was left), reseed if not, and run the gate again.
