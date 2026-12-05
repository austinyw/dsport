---
type: task
title: 'Offer a fix for Game::GetPC(slot, onlyAlive) to GemRB upstream'
description: 'GetPC(slot, true) also counts dead PCs down, so with a dead PC before a living one it returns the wrong PC or nullptr; PartyHasItem and other callers then crash (0xC0000005). Same code on master and 0.9.5.'
status: draft
task_state: open
priority: 4
size: S
depends_on: []
touches: [.okf/tasks/upstream-getpc-onlyalive.md, .okf/tasks/upstream-getpc-onlyalive-submit.md, .okf/tasks/gemrb-live-tests-msvc.md, .okf/reference/gemrb-source-build.md]
tags: [gemrb, upstream, crash, claude-only]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-03T14:00:00Z
---

# Offer a fix for Game::GetPC(slot, onlyAlive) to GemRB upstream

**Opened (agent, 2026-12-03):** found in [ds2-pc-death-crash](/tasks/ds2-pc-death-crash.md).

**Upstream workflow (user decision, 2026-12-01):** do the change, test it, and commit it on `pr-<slug>` ready to push to `origin` (`austinyw/gemrb`), with the adversarial self-review in [GemRB upstream MR conventions](/reference/gemrb-upstream-mrs.md) ("Perfect commits"), and one `/code-review medium <target>`. The task ends `done`; [upstream-getpc-onlyalive-submit](/tasks/upstream-getpc-onlyalive-submit.md) is the user's push.

## Goal
A party with a dead PC ahead of a living one no longer crashes GemRB master.

**Result (2026-12-03):** fix + unit test committed as `198c68707` on `pr-upstream-getpc-onlyalive`, reviewed at medium, texts in `pr-text`; the push is [upstream-getpc-onlyalive-submit](/tasks/upstream-getpc-onlyalive-submit.md).

## Context
- `gemrb/core/Game.cpp` `Game::GetPC(size_t slot, bool onlyAlive)` (master and 0.9.5 alike):
  ```cpp
  for (const auto& pc : PCs) {
      if (IsAlive(pc) && !slot) return pc;
      --slot;          // also for dead PCs
  }
  ```
  The callers loop `i < GetPartySize(true)` (living PCs only). With PCs [alive, dead, alive, alive]: `GetPC(2, true)` returns the 3rd PC, not the 4th, and `GetPC(1, true)` reaches the dead PC at `slot == 0`, wraps `slot` to `SIZE_MAX` and returns `nullptr`.
- Crash seen (ds2-pc-death-crash, cdb on the 0.9.5 `ship` build): `Inventory::HasItem` <- `HasItemCore` <- `GameScript::PartyHasItem` (Triggers.cpp) <- `GameScript::Update`, about a second after Player2 died.
- Callers that dereference without a null check (0.9.5 line numbers): Triggers.cpp `NumItemsParty`/`GT`/`LT`, `PartyHasItem`, `PartyHasItemIdentified`, `HaveSpellParty`, `EntirePartyOnMap`, `AnyPCOnMap`; Actions.cpp `DisplayStringHeadOwner`; Objects.cpp `NearestPC`; Game.cpp rest (`tar->ClearPath()`); Map.cpp (item lookup); MapControl.cpp (party dots on the map); SaveGameIterator.cpp (can-save check). GameControl.cpp and two Game.cpp callers check `nullptr` but still get the wrong PC.
- Tested fix (2026-12-03, `D:\Downloads\gemrb\gemrb-wt\test-getpc-onlyalive`, a copy of `ship` without `.git`, built as `gemrb-build\test-getpc-onlyalive-install`): skip dead PCs before testing `slot`:
  ```cpp
  if (!IsAlive(pc)) continue;
  if (!slot) return pc;
  --slot;
  ```
  With it `ds2_pc_death` and `ds2_allegiance` pass (two PC deaths).
- Upstream status: check open PRs/issues first ([check-gemrb-prs](/tasks/check-gemrb-prs.md)); find the commit that introduced the loop (`git log -L` on `Game::GetPC`).

## Status (2026-12-03, unattended worker)
- **Cause:** regression from upstream `bc7723a87` (2025-05-03, "fixed several sonar warnings", first in v0.9.5): it turned `IsAlive(pc) && !slot--` into `IsAlive(pc) && !slot` plus an unconditional `--slot`. Before, only living PCs were counted.
- **Commit** `198c68707` (SSH-signed, `G`) on `pr-upstream-getpc-onlyalive` (worktree `D:\Downloads\gemrb\gemrb-wt\pr-upstream-getpc-onlyalive`, on upstream/master `5d6d54150`): the fix in `Game.cpp`, plus a new `gemrb/tests/core/Test_Game.cpp` (`GameTest.GetPCOnlyAliveSkipsDeadPCs` on `LiveGameTest`: joins three `protagon`s to the demo game's empty party, kills the middle one, checks every living slot and `nullptr` past the end) and its line in `gemrb/CMakeLists.txt`. No caller changes: all 20+ `GetPC(i, true)` callers already expect living-PC indices (GameControl's `GetPartySize(false)` loop checks `nullptr`).
- **Tests:** `tools/gemrb_build.py ... -DUSE_TESTS=ON` builds; `--only test`: 252 passed, only the 2 known VFS failures. The live-game tests (`MapTest`, `MovementTest`, and the new one) are compiled out of our MSVC build by their `USE_OPENGL_BACKEND || linux` guard even with `OPENGL_BACKEND=OpenGL` (the define does not reach the test target), and the build tree's `tester.cfg` has a single-config `PluginsPath`. To run it anyway: guard removed locally, a scratch `D:\Downloads\gemrb\gemrb-build\gtest-getpc\tester.cfg` pointing at the install's plugins, `Test_gemrb_core.exe --gtest_filter=GameTest.*` from `gtest-getpc\a\b`. Without the fix it fails (nullptr for slot 0, then each slot one PC early, non-null past the end); with it, it passes. This also caught a missing `ie_stats.h` include that the guard had hidden.
- clang-format 17 clean on the changed lines and the new file; `tools/upstream_check.py lint`: 0 findings.
- **In game:** the same change on 0.9.5 passed `ds2_pc_death` and `ds2_allegiance` (see Context); not rerun on master (Dark Sun does not run on master).
- **Texts:** `D:\Downloads\gemrb\pr-text\issue-getpc-onlyalive.md`, `pr-getpc-onlyalive.md`.
- Not done here: `gh` was not permitted in the worker, so open upstream issues/PRs were not searched for a duplicate; that is a step in [upstream-getpc-onlyalive-submit](/tasks/upstream-getpc-onlyalive-submit.md).

## Approach
- Make the same change on master in `pr-upstream-getpc-onlyalive`; consider a unit test in `gemrb/tests` if Game can be built there, else describe the repro (kill Player2 in any game with a script polling `PartyHasItem`).

## Done when
The fix is staged on `pr-upstream-getpc-onlyalive` in `D:\Downloads\gemrb\gemrb` with issue/PR texts in `D:\Downloads\gemrb\pr-text`, reviewed at `medium`.

## Depends on
- None
- **`/code-review medium`** on the PR commit (2026-12-03): no bug in the fix. Two test nits fixed (the test now kills the middle PC, the issue's own layout, and uses a `size_t` index; it still fails without the fix and passes with it), commit amended to `198c68707`. Two pre-existing crashes when every PC is dead (`SaveGameIterator.cpp` `GetPC(0, true)->Pos`; `Game::CanPartyRest` leader with only `assert`) are outside this PR: [upstream-all-pcs-dead-null](/tasks/upstream-all-pcs-dead-null.md).

Reopened (user, 2026-12-05): not pushed until the bug and the fix are verified for real, per "Everything verified for real" in [GemRB upstream MR conventions](/reference/gemrb-upstream-mrs.md). Check the evidence above against it: reproduce on a stock setup through the shipped code path with the real trigger, show the fix on that same path (before and after), record both here, rebase onto current upstream/master and rerun `tools/upstream_check.py lint`. If it cannot be verified, set `needs-user` asking for what is missing, or close it. Known gap: The DS2 runs were on a 0.9.5 backport; the master test was a scratch gtest. Reproduce on master with a stock game (or the demo) through the shipped path.
