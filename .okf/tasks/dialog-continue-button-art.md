---
type: task
title: 'Dialog continue button: Dark Sun art'
description: 'Replace the demo continue/end dialog button with art in the Dark Sun style.'
status: draft
task_state: done
priority: 6
size: S
depends_on: []
touches: [tools/dialogui.py, gemrb/GUIScripts/darksun/DSDialogUI.py]
tags: [dialog, ui]
verify: [click_look]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-11-27T21:00:00Z
---

# Dialog continue button: Dark Sun art

## Goal
User (2026-11-27): "we'll eventually replace the continue button". It is still the GemRB demo's art (GUIW window 9), placed inside the DS panel by DSDialogUI ([Dialog continue window](/engine/dialog-continue-window.md)).

## Approach
DS has no button of this kind (it pages on a click or key): build one from DS UI art (RESOURCE.GFF BMP/BUTN, written by tools/dialogui.py), or use a text-only label on the panel.

## Done when
A `click_look` shot shows the new button; all scenarios pass.

## Depends on
- Nothing.

## Result (2026-12-05)
`tools/dialogui.py` `continue_button` writes `DSDLGBTN.bam` (stone button face, BMP 5016 / DS2 19003, nine-sliced at scale 2 to 196x44; up/pressed/disabled frames); `DSDialogUI._place` applies it with `SetSprites` and resizes the button around the old centre. `click_look` `statue_look` shows it. Suites: DS1 136/136; DS2 17/18, `ds2_journal_end` fails on main too (receipt 2026-12-05 05:57, head 17a71fb), tracked in [ds2-journal-end-trace-mismatch](/tasks/ds2-journal-end-trace-mismatch.md). See [Dialog continue window](/engine/dialog-continue-window.md).

Opened (user, 2026-12-05): no more "later" tasks; can use the art from [art-ui-panels](/tasks/art-ui-panels.md) if it lands first.

## Verifier

### Verifier fail 1 (2026-12-05)

Reasons: the verifier passed it, but session.py finish refused: dialog-continue-button-art: ds2: accepted failures (they fail in main's baseline too): ds2_journal_end dialog-continue-button-art: merge refused (nothing merged), the suite gate (finish-suite-gate): task dialog-continue-button-art has no `verify: [scenario, ...]` (the scenarios that prove it) and no `verify_none: <reason>` line: add one to its task file and commit

- check-done-when: pass - `harness.py click_look` passed and its `statue_look` shot shows the new stone "CONTINUE" button; DS1 `--all` gave 136/136; DS2 `--all --ds2` gave 17/18, and the one failure, `ds2_journal_end`, is the trace mismatch (`L124N01 1->17`) that main already tracks in `ds2-journal-end-trace-mismatch` (commit 1c62ec4, filed 2026-12-04).
- check-scenarios: n/a - `git diff main...HEAD --stat` shows no new or changed files under tests/scenarios/; the existing `click_look` reaches the button through a real click on the statue and its continue steps.
- check-loosened: n/a - `git diff main...HEAD -- tests` is empty, so no expect, wait or timeout was touched.
- check-todo-delta: n/a - this is a UI art task that changes `tools/dialogui.py` and `DSDialogUI.py`, not the translator or script patches.
- check-followups: pass - the branch adds no files to .okf/tasks/; it only edits its own task file and the `dialog-continue-window` concept.

## Needs user (2026-12-06)
Fixed verifier fail 1: added `verify: [click_look]` and merged main (9d1e963a), then rebuilt DS1 and DS2 (full `ab`). DS1 `--all` passed 136/136, including `click_look` (receipt `build/receipt-ds1.json`). DS2 `--all --ds2` passed 18/20: `ds2_death_give` and `ds2_journal_end` hang loading D2RG44. Main's DS2 baseline passed 20/20, so the suite gate will refuse the merge.

The hang does not come from this change. `harness.py --prove ds2_death_give --ds2` fails the same way on main's own built game, and two other worktrees hit the same failures in the same hour. Details and leads are in [ds2-d2rg44-load-hang](/tasks/ds2-d2rg44-load-hang.md) (suite-fix).

Question: merge now with `session.py finish dialog-continue-button-art --force "ds2 D2RG44 hang fails on main's game too (ds2-d2rg44-load-hang)"`, or wait for the suite-fix to land and rerun `harness.py --all --ds2` here?

`session.py finish` (2026-12-06) refused as expected. It also said main changed `tests/repro/savegame_args.json` and `tests/scenarios/arena_opening.json` after this branch's merge (main 6702106c, 51cafeca). Neither touches DS2, and main's own game fails the same way under `--prove`, so merging main again would not clear the gate.

## Merged (user, 2026-12-06)
Merged without --force (7c457425): main's DS2 baseline (2026-12-06 03:26) now fails `ds2_death_give` and `ds2_journal_end` too, so the gate accepted them; the hang is tracked in [ds2-d2rg44-load-hang](/tasks/ds2-d2rg44-load-hang.md).
