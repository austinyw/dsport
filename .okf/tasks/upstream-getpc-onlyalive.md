---
type: task
title: 'Offer a fix for Game::GetPC(slot, onlyAlive) to GemRB upstream'
description: 'GetPC(slot, true) also counts dead PCs down, so with a dead PC before a living one it returns the wrong PC or nullptr; PartyHasItem and other callers then crash (0xC0000005). Same code on master and 0.9.5.'
status: draft
task_state: open
priority: 4
size: S
depends_on: []
touches: [.okf/tasks/upstream-getpc-onlyalive.md, .okf/reference/gemrb-upstream-mrs.md]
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

## Approach
- Make the same change on master in `pr-upstream-getpc-onlyalive`; consider a unit test in `gemrb/tests` if Game can be built there, else describe the repro (kill Player2 in any game with a script polling `PartyHasItem`).

## Done when
The fix is staged on `pr-upstream-getpc-onlyalive` in `D:\Downloads\gemrb\gemrb` with issue/PR texts in `D:\Downloads\gemrb\pr-text`, reviewed at `medium`.

## Depends on
- None
