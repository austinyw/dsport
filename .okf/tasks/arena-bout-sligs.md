---
type: task
title: 'Sligs attack Celgor during the first arena bout'
description: 'In scenario bout_pacing, creatures named Slig make about 40 attacks on Celgor ("Defiler") during his bout with the rampager. Find out whether DS1 puts sligs in that fight or whether bystanders turn hostile by mistake.'
status: draft
task_state: done
priority: 2
size: S
depends_on: []
touches: [tools/translate/, tests/scenarios/bout_pacing.json]
tags: [combat, arena, bug]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-02T00:40:00Z
---

# Sligs attack Celgor during the first arena bout

## Goal
The first arena bout (REQUEST 14) has the fighters DS1 gives it, and nobody else joins in unless DS1 says they do.

Result (2026-12-02): not a bug. The sligs are object 269 (monsters.json: "Slig", 18 HP, 2 attacks of 1d4 a round), and REQUEST 14 in DSUN.EXE creates the rampager 171 and two of 269 as Celgor's foes ([arena bout task](/tasks/arena-bout-request.md), `actions.BOUT_FOES`). Two sligs at 2 attacks a round against the rampager's 2 explain the 41 : 20 split; Celgor fights the rampager first because it is the nearest foe. bout_pacing now expects Slig -> Defiler attacks (min_count 1) instead of forbidding them; the code comment and [translator internals](/translation/translator-internals.md) name 269 as the Slig.

## Context
- Found by [combat-pacing](/tasks/combat-pacing.md) (2026-12-02). The bout_pacing run `build/harness/runs/20261202-002149-bout_pacing` (in that worktree) logged, among 72 attacks: Slig -> Defiler 41 (1 critical hit), Rampager -> Defiler 20, Defiler -> Rampager 11. To recount, run `harness.parse_combat(run.log)` and group by (attacker, target, result).
- Check: which objects are the sligs (area D1RG2A, the pen and the arena), what makes them hostile to Celgor (EA, a script's Enemy()/Attack, the bout's REQUEST code in `actions.arena_bout`), and what DS1's GPL does at that point.
- If the sligs are an error, add an expect to `bout_pacing` that no slig attacks Celgor (a `combat` expect with `attacker: "Slig"`, `max_count: 0`).

## Done when
The cause is known; if the sligs should not fight, they don't, and bout_pacing asserts it.
