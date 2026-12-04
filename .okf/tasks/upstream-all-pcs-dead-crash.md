---
type: task
title: 'Offer GemRB upstream a fix for the quicksave/rest crash with every PC dead'
description: 'In protagonist mode 2 (IWD) the death screen opens 10 ticks after the last PC is STATE_DEAD; a quicksave or rest key in those ticks reaches GetPC(0, true) == nullptr in CanSave / CanPartyRest and crashes. Reproduced on 0.9.5; same code on master.'
status: draft
task_state: open
priority: 6
size: S
depends_on: [/tasks/upstream-getpc-onlyalive.md]
touches: [.okf/tasks/upstream-all-pcs-dead-crash.md, .okf/tasks/upstream-all-pcs-dead-crash-submit.md]
tags: [gemrb, upstream, crash, claude-only]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-04T03:10:00Z
---

# Offer GemRB upstream a fix for the quicksave/rest crash with every PC dead

**Opened (agent, 2026-12-04):** from [upstream-all-pcs-dead-null](/tasks/upstream-all-pcs-dead-null.md), which reproduced both crashes.

**Upstream workflow (user decision, 2026-12-01):** do the change, test it, and commit it on `pr-<slug>` ready to push to `origin` (`austinyw/gemrb`), with the adversarial self-review in [GemRB upstream MR conventions](/reference/gemrb-upstream-mrs.md) ("Perfect commits") and one `/code-review medium <target>`. The task ends `done`; [upstream-all-pcs-dead-crash-submit](/tasks/upstream-all-pcs-dead-crash-submit.md) is the user's push.

## Goal
A quicksave or rest request with every PC dead is refused instead of crashing GemRB master.

## Context
- How it is reached (entry "Whole party dead" in [GemRB facts](/engine/gemrb-facts.md)): in protagonist mode 2 (IWD, IWD2) `EveryoneDead()` is true only once every PC has a dead state. `GUIWORLD.DeathWindow` then just `SetTimedEvent(DeathWindowEnd, 10)`, and the game keeps running, with GameControl hotkeys live, for 10 ticks. `keymap.2da` maps `Quick_Save` → `GUISAVE.QuickSavePressed` → `GemRB.SaveGame(slot)` and `Rest` → `MenuWindow.RestPress`. `RestPress`'s own `SetTimedEvent(RealRestPress, 2)` also replaces `DeathWindowEnd` (one timed event slot), so the death screen would never open.
- Crash sites (master `5d6d54150`):
  - `SaveGameIterator::CanSave` ~`:537`: `game->GetPC(0, true)->Pos`. Reached when `CombatCounter` is 0, i.e. a death outside combat (trap, poison, script `Kill`).
  - `Game::CanPartyRest` ~`:1773`: `GetPC(0, true)` with only `assert(leader)`, then `leader->GetCurrentArea()`.
  - `Game::RestPartyInternal` ~`:1856`: same, but only behind `CanPartyRest`, so guarding that one covers it (check that no caller passes `RestChecks::Area` past `CanPartyRest`).
- Repro on 0.9.5 (dsport harness, Dark Sun build with `GameSetProtagonistMode(2)`, Death effect on all four PCs, then the call in the first tick all are `STATE_DEAD`): `GemRB.SaveGame(1)` exits 0xC0000005 right after `savegame.2da` is read; `GemRB.RestParty(15, 2, 1)` exits 0xC0000409 (assert). The same run without either call does not crash. Scenario files: `tests/repro/all_pcs_dead_save.json`, `all_pcs_dead_rest.json`, `all_pcs_dead_control.json` (run with `tools/harness.py <path>`; not in the suite, they crash until the fix lands).
- Likely fix: in `CanSave`, when `GetPC(0, true)` is null return a "can't save" code (`HCStrings::CantSave`, -1); in `CanPartyRest`, when the leader is null refuse with a generic rest error instead of asserting. Check how upstream wants "everyone dead" handled (maybe `EveryoneDead()`-style early returns). Independent of [upstream-getpc-onlyalive](/tasks/upstream-getpc-onlyalive.md) but touches the same callers: base it on master and say so in the PR.
- Upstream status: search open issues/PRs first ([check-gemrb-prs](/tasks/check-gemrb-prs.md)).

## Done when
A signed commit on `pr-upstream-all-pcs-dead-crash` with the fix, a test or written repro (an IWD-style quick save just after the last party death), reviewed at `/code-review medium`, and issue/PR drafts in `D:\Downloads\gemrb\pr-text`.
