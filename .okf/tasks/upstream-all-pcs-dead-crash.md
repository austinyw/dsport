---
type: task
title: 'Offer GemRB upstream a fix for the quicksave/rest crash with every PC dead'
description: 'In protagonist mode 2 (IWD) the death screen opens 10 ticks after the last PC is STATE_DEAD; a quicksave or rest key in those ticks reaches GetPC(0, true) == nullptr in CanSave / CanPartyRest and crashes. Reproduced on 0.9.5; same code on master.'
status: draft
task_state: done
priority: 6
size: S
verify_none: 'upstream GemRB fix; its proof is tests/repro/all_pcs_dead_{save,rest,control}.json, outside the suite, run with DS_GEMRB on the patched install (results in the task)'
depends_on: [/tasks/upstream-getpc-onlyalive.md]
touches: [.okf/tasks/upstream-all-pcs-dead-crash.md, .okf/tasks/upstream-all-pcs-dead-crash-submit.md, tests/repro/all_pcs_dead_save.json, tests/repro/all_pcs_dead_rest.json]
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
## Result (2026-12-04)
- Commit `9fc5971ec` on `pr-upstream-all-pcs-dead-crash` (GemRB worktree `D:\Downloads\gemrb\gemrb-wt\pr-upstream-all-pcs-dead-crash`, base `upstream/master` `722720dd5`), signed: `Game: refuse saving and resting without a living leader`. `CanSave` shows `HCStrings::CantSave` and returns -1 when `GetPC(0, true)` is null; `CanPartyRest` returns false instead of `assert(leader)` (`GemRB.RestParty` then falls back to its generic message). `RestPartyInternal` needs no change: its `RestChecks::Area` path runs only after `CanPartyRest` with the same checks.
- Tests on master (DS game built against the install, `DS_GEMRB` = `pr-upstream-all-pcs-dead-crash-install`): before (parent `722720dd5`) save 0xC0000005, rest 0xC0000409, control PASS; after: all three PASS, no save written. Unit tests: 280 passed, only the 2 known VFS failures. `upstream_check.py lint`: 0 findings; clang-format 17 clean on the changed lines.
- Repro fixes: on master `GemRB.SaveGame(slot)` without a preview crashes in `SpriteFromPy` (the separate [upstream-savegame-preview-null](/tasks/upstream-savegame-preview-null.md) bug), so `all_pcs_dead_save.json` now calls it like `GUISAVE.QuickSavePressed` (`SaveGame(1, -1, GemRB.GetGamePreview())`). Both repros now expect `True()` like the control: `Dead("Player1")` evaluated false once the death screen ran.
- Drafts: `D:\Downloads\gemrb\pr-text\issue-upstream-all-pcs-dead-crash.md`, `pr-upstream-all-pcs-dead-crash.md`. No duplicate upstream issue or open PR found.
- `/code-review medium` (2026-12-04): on current master `GetPC(0, true)` is null whenever the PC in slot 0 is dead (the bug [upstream-getpc-onlyalive](/tasks/upstream-getpc-onlyalive.md) fixes), so "whole party is dead" comments were wrong there. Fixed by dropping the comments, naming the commit after a missing living leader, and a PR paragraph on how it relates to the GetPC fix (the branches merge cleanly, `git merge-tree`). The other findings were already there before this change: the `CanSave` loop missing living PCs in higher slots (same GetPC bug), and `RestPartyInternal`'s unchecked leader, which is safe because every caller with `RestChecks::Area` passes `CanPartyRest` first. Re-tested after the amend: save, rest and control PASS, lint 0 findings.
## Open question for the user (2026-12-04, merge blocked by the suite gate)
The upstream work is done (above); only the dsport merge is stuck. `session.py finish` refuses: `ds2: no suite receipt`. `receipt.touched_games` treats `tests/repro/all_pcs_dead_*.json` (out-of-suite DS1 repros, not run by `--all`) as touching every game, so the branch needs a DS2 receipt too. In this worktree `build_ds2.py ab` + `harness.py --all --ds2` fail ds2_allegiance, ds2_death_give, ds2_journal_end, ds2_intr_speech (all four have open tasks on main: ds2-allegiance-full-build, ds2-death-give-handler-id, ds2-journal-end-trace-mismatch, ds2-intr-speech-parallel-flake), and main has no DS2 baseline for its commit, so no receipt and no accepted failures. DS1: 131/131 receipt (flaky arena_opening, place_effect).
- Choose: (a) `session.py finish upstream-all-pcs-dead-crash --force "docs and out-of-suite repro json only"`, (b) wait until main has a DS2 baseline (or those four are fixed), then rerun `harness.py --all --ds2` here and finish, or (c) promote [receipt-repro-scope](/tasks/receipt-repro-scope.md) so `tests/repro/` stops asking for suite receipts.

**Answer (user, 2026-12-05):** (c). [receipt-repro-scope](/tasks/receipt-repro-scope.md) now lives on main (open, P2; this branch's copy was removed so the merge does not conflict). When it is merged, rebase or merge main here, keep the DS1 receipt current, and run `session.py finish upstream-all-pcs-dead-crash`. The upstream PR is then re-verified under "Everything verified for real" ([GemRB upstream MR conventions](/reference/gemrb-upstream-mrs.md)) before upstream-all-pcs-dead-crash-submit.

**Resumed (agent, 2026-12-05):** main (with receipt-repro-scope) merged into this branch; `tests/repro/all_pcs_dead_*.json` now scope the gate to DS1 only. No game input touched since the 131/131 DS1 run, so `session.py start` printed BUILD not needed. Task back to done for the verifier.
