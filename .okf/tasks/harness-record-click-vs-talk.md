---
type: task
title: 'Harness: check when a recorded click on an actor must replay as "click", not "talk"'
description: 'play2scenario drafts a player''s ordered dialog_open as "talk X", which replays as X''s StartDialogNoSet(Player1); find dialogs whose triggers differ for a real click (NIDSpecial1, PC as Sender) and draft "click" for them, or show none exist.'
status: draft
task_state: in-progress
priority: 8
size: S
depends_on: [/tasks/harness-script-dialog-start.md]
touches: [tools/play2scenario.py]
tags: [harness, testing]
verify_none: 'no scenario added: the click/talk experiments showed no dialog whose replays differ, so play2scenario only gained notes (checked by ad-hoc runs, see the concept''s Talk vs click)'
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-03T12:00:00Z
sources:
  - id: parent
    resource: /tasks/harness-script-dialog-start.md
    title: 'Harness: tell a script-started dialog from a player''s talk in recorded play'
---

# Harness: recorded click vs talk

Follow-up of [harness-script-dialog-start](/tasks/harness-script-dialog-start.md).

## Goal
A recorded player's talk replays the way the player started it, when that matters.

Result (2026-12-04): none found. A talk and a click open the same dialog with the same sides; they differ only in reach (a click walks in) and speaker (a talk is Player1). Tried the serfs (G0600001: a far click opens nothing) and Jasmine (G0760063: her whole room is in range), so play2scenario keeps `talk` and notes range-guarded dialogs and non-Player1 talkers ([Play-test harness](/testing/play-test-harness.md), "Talk vs click").

## Context
- `dialog_open ordered: true` becomes `{"talk": X}`; the harness's talk step runs `ActionOverride(X,StartDialogNoSet(Player1))` (X is the Sender, swapped to the PC), while a real click queues `NIDSpecial1` on the PC (`GameControl::TryToTalk`, BD_TARGET, CHECKDIST: the PC walks first).
- In `record_dialog_starts` both opened the prisoner's USEWITH root the same way. A PC-sent `StartDialogOverride` did not (the root's `Name("DS318",Myself)` failed), so dialogs testing `Myself`/`LastTalkedToBy` may differ.
- [Play-test harness](/testing/play-test-harness.md), "Dialog speaker in recorded play".

## Done when
A scenario shows a dialog whose talk and click replays differ (then play2scenario drafts `click` for it), or the concept records that none was found and why.

## Verifier

### Verifier fail 1 (2026-12-05)

Reasons: the verifier passed it, but session.py finish refused: lick-vs-talk: ds1: flaky (passed only on rerun): pickup_pile harness-record-click-vs-talk: merge refused (nothing merged), the suite gate (finish-suite-gate): ds2: no suite receipt (D:\Downloads\gemrb\dsport\.claude\worktrees\harness-record-click-vs-talk\build\receipt-ds2.json): run `& "D:\Downloads\gemrb\dsport\.venv\Scripts\python.exe" tools/harness.py --all --ds2` in the worktree (after its build), commit, then finish again task harness-record-click-vs-talk has no `verify: [scenario, ...]` (the scenarios that prove it) and no `verify_none: <reason>` line: add one to its task file and commit

- check-done-when: pass - `harness.py build/verify/v_serf.json` (my own scenario in build/verify, D1RG26, ~530 px from serf DS66_10) printed "expect ok far talk opens too-far root s0" and "expect ok far click did not open Who are you (s2)" (the report says FAIL only because of a trace-variable mismatch), so a far click opens nothing while a far talk opens the "too far" root, as the "Talk vs click" paragraph says; play2scenario's `convert` on the recorded rerun, with the talk event replaced by an ordered `dialog_open`, kept `talk DS66_10` and added the Range note (plus the Player1 note for pc=2); a scan of all dialogs with the new detectors gave 162 `Gender(LastTalkedToBy` triggers as claimed, but only 4 dialogs with a root testing `Range(LastTalkedToBy` where the concept says 5, a minor wording gap.
- check-scenarios: n/a - the branch adds or changes no files under tests/scenarios/ (`git diff main...HEAD --stat -- tests/` is empty); the author's experiments were ad-hoc runs kept only in build/harness/runs.
- check-loosened: pass - `git diff main...HEAD -- tests/` is empty, so no expect, wait or timeout of an existing scenario was touched.
- check-todo-delta: n/a - this is a harness and play2scenario task, not a translator or script-patch task.
- Answer (2026-12-05): the work is on main (af6000a); `verify_none` is set and the concept now says 4 dialogs; this attempt reran `harness.py --all` and `--all --ds2` on the final commit for the receipts (pickup_pile's ds1 flake is not touched by this task).
- check-followups: pass - harness-click-aim-jasmine (the click step cannot aim at DS249) and harness-talk-as-pc (a `pc` option on the talk step) are new scope, outside this task's Done-when, which the concept text already meets.
