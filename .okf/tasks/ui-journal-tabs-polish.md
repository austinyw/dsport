---
type: task
title: 'UI mix: journal tabs that show the open section, and a scrollbar'
description: 'The journal tabs (BTNHOR) do not mark the open section and overhang to the left; the entry list has no scrollbar.'
status: draft
task_state: done
parent: ui-journal-window
priority: 7
size: S
touches: [gemrb/GUIScripts/darksun/DSJournal.py, gemrb/GUIScripts/darksun/DSUIMix.py, tests/scenarios/ui_journal_window.json]
verify: [ui_journal_window]
tags: [ui]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-10T12:10:00Z
---

# UI mix: journal tabs that show the open section, and a scrollbar

## Goal
The journal (task [ui-journal-window](/tasks/ui-journal-window.md)) marks which tab is open and shows a scrollbar for a long list.

## Why
Shot `ui_journal_window`: BTNHOR's pressed frame looks like its up frame, so the open tab (Quests, Done quests, Journal, Notes) cannot be told apart, and its left curl hangs past each tab. With many entries the list scrolls only by the mouse wheel; nothing shows there is more.

## Do
- Mark the open tab: a selected sprite from the DS art (an ICON-style frame, or a gold label colour / rim as the portrait column's selection rim), or a cut of the button without the curl (`tools/uimixui.py`).
- Add a scrollbar to the text area from DS art, if a DS scroll piece exists (see `tools/storeui.py`).
- Scenario `ui_journal_window`: check the open tab's state after each press.

## Done when
A shot shows which tab is open and a scrollbar with a long list; all scenarios pass.

Result (2026-12-12): the open tab gets the portrait column's selection look, gold text and a 2 px gold rim that starts right of BTNHOR's left curl (`DSJournal.MarkTab`; the curl itself is unchanged). The text area comes from the new hook `DSUIMix.TextArea`, which shows storeui's stone scrollbar `DSSCRL` while the text is longer than the area. A script TextArea copies the `SBGLOB` template when it is built, so the hook points `SBGLOB` at a DS template while the area is built and then back at the demo's. Scenario `ui_journal_window` (PASS 5/5) checks the open tab after each press and adds 40 entries on the Journal tab. Shot `ui_journal_long` shows the gold Journal tab and the DS scrollbar.

## Finish

### Finish refusal 1 (2026-12-12)

Reason: REFUSED conflict .okf/ideas/ui-mix.md ui-journal-tabs-polish: merge conflict in .okf/ideas/ui-mix.md: aborted. In the worktree run `git merge main`, resolve, retest, commit, then finish again. Auto-merging .okf/ideas/ui-mix.md CONFLICT (content): Merge conflict in .okf/ideas/ui-mix.md Automatic merge failed; fix conflicts and then commit the result.

Merge 2026-12-12: merged main (conflict in .okf/ideas/ui-mix.md: kept this task's journal sentence and main's map-window sentence); gate rerun on the merged HEAD.
