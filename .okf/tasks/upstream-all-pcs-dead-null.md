---
type: task
title: 'Check GemRB for crashes when every PC is dead (GetPC(0, true) == nullptr)'
description: 'Found by the medium review of pr-upstream-getpc-onlyalive, unverified: the can-save check and the rest checks dereference GetPC(0, true) without a null check, which is nullptr once the whole party is dead.'
status: draft
task_state: done
priority: 7
size: S
depends_on: [/tasks/upstream-getpc-onlyalive.md]
touches: [.okf/tasks/upstream-all-pcs-dead-null.md, .okf/engine/gemrb-facts.md, tests/repro]
tags: [gemrb, upstream, crash, claude-only]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-03T16:30:00Z
---

# Check GemRB for crashes when every PC is dead (GetPC(0, true) == nullptr)

**Opened (agent, 2026-12-03):** from the `/code-review medium` of [upstream-getpc-onlyalive](/tasks/upstream-getpc-onlyalive.md); pre-existing on master, not verified.

**Result (2026-12-04):** reachable and reproduced on 0.9.5. In protagonist mode 2 (IWD) the death screen pauses the game 10 ticks after every PC is `STATE_DEAD`; until then a quicksave crashes in `CanSave` (0xC0000005, after a death outside combat) and a rest crashes on `assert(leader)` in `CanPartyRest` (0xC0000409). Mode 1 (BG, Dark Sun) opens it on Player1's `IF_JUSTDIED`, usually before everyone is `STATE_DEAD`, and PST respawns its protagonist. The port has no `keymap.ini`, so its players cannot press those keys. Repro: `tests/repro/all_pcs_dead_{save,rest,control}.json`. Fix: [upstream-all-pcs-dead-crash](/tasks/upstream-all-pcs-dead-crash.md) plus [-submit](/tasks/upstream-all-pcs-dead-crash-submit.md). Port side effect seen: [ds-party-death-screen](/tasks/ds-party-death-screen.md) (no death window, soft lock).

## Goal
Know whether a party with every PC dead can reach these lines before the game-over screen; if so, a small upstream PR (two-task shape, [GemRB upstream MR conventions](/reference/gemrb-upstream-mrs.md)).

## Context
- `gemrb/core/SaveGameIterator.cpp` (~line 537, master `5d6d54150`): `Point pc1 = game->GetPC(0, true)->Pos;` after a loop over `GetPartySize(true)` that does nothing with no living PC.
- `gemrb/core/Game.cpp` `CanPartyRest` (~1773, 1856): `const Actor* leader = GetPC(0, true);` guarded only by `assert(leader)` in one place, used as `leader->Pos` / `leader->GetCurrentArea()`.
- Open question: does the engine let anything call the can-save check or a rest between the last PC's death and the death screen (e.g. a script `RestParty`, a quicksave key)? If not, these are not reachable and the task ends with that note.

## Done when
Either a reproduction plus an upstream work task, or a note why these paths are unreachable.
