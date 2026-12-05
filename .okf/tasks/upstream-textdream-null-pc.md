---
type: task
title: 'Consider a null check for the protagonist in Game::TextDream upstream'
description: 'Game::TextDream calls GetPC(0, false)->LearnSpell without a null check (PlayerDream checks its actor); found by the /code-review medium of drmtxt2-upstream-mr. Likely unreachable in normal play.'
status: draft
task_state: done
priority: 8
size: S
parent: drmtxt2-upstream-mr
depends_on: []
touches: [.okf/tasks/upstream-textdream-null-pc.md, .okf/engine/gemrb-facts.md]
tags: [gemrb, upstream, rest, claude-only]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-04T00:00:00Z
---

# Consider a null check for the protagonist in Game::TextDream upstream

## Goal
Decide whether `Game::TextDream` (upstream `gemrb/core/Game.cpp`, around line 1734) needs `if (!actor) return;` after `GetPC(0, false)`, and offer it upstream only if a real way to reach it exists.

Result (2026-12-05): unreachable, no upstream PR. `GetPC(0, false)` returns null only with an empty party, and on master 5cc50149b the party cannot become empty while scripts still run: `Game::LeaveParty` on the last PC indexes `PCs[0]` of the empty vector before returning, and `EveryoneDead` ends the game on an empty party (fact in [GemRB facts](/engine/gemrb-facts.md), "Party, travel, areas"). Closed without a reproduction.

## Context
- Pre-existing finding from the `/code-review medium` of [drmtxt2-upstream-mr](/tasks/drmtxt2-upstream-mr.md): with a non-empty `drmtxt2.2da`, no `player1d.bcs`, chapter > dream and a GOOD_POWER/BAD_POWER row, `actor->LearnSpell` runs on whatever `GetPC(0, false)` returns. `PlayerDream` next to it returns early on a null actor.
- Resting needs a party, so slot 0 is probably never empty; a PR needs a stock-setup reproduction (see "3a"/"3c" in [GemRB upstream MR conventions](/reference/gemrb-upstream-mrs.md)).

## Done when
A reproduction exists and the fix is staged as an upstream work task, or the path is shown unreachable and this task is closed.

## Depends on
- None
