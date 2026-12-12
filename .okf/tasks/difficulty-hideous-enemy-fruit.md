---
type: task
title: 'Difficulty: some enemies carry healing fruit on Hideous'
description: 'On Hideous, give some enemies healing fruit (the DS potions) so tactic 9 of difficulty-smarter-enemies-more-build (eat or drink a heal item when hurt) has items to use. DS1 and DS2; other levels unchanged.'
status: draft
task_state: open
parent: difficulty-smarter-enemies-more
priority: 5
size: M
depends_on: [/tasks/difficulty-smarter-enemies-more-build.md]
touches: [tools/dscombat.py, tests/scenarios/]
tags: [difficulty, ai, items, ds1, ds2]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-12T12:00:00Z
---

# Difficulty: some enemies carry healing fruit on Hideous

## Why
User (2026-12-12), choosing tactic 9 (use a heal item when hurt) in
[difficulty-smarter-enemies-more](/tasks/difficulty-smarter-enemies-more.md): "for 9, a future task should be to give
some enemies fruit (potions) for hideous difficulty." Without items in their inventory, the tactic built by
[difficulty-smarter-enemies-more-build](/tasks/difficulty-smarter-enemies-more-build.md) never fires.

## Do
- Find the healing fruit items of DS1 and DS2 (the games' potions) and their port item resrefs.
- Choose which enemies get one: a rule (for example, humanoid enemies of some level or type, one fruit each) rather than a
  hand list, and say why in this file. Fruit should be something these enemies would plausibly carry.
- Give it on Hideous only (`Difficulty(5)`), for example a once-per-creature `GiveItemCreate`/`CreateItem` block in
  `DSCOMBAT` or the creature's spawn script. Check the action's 0.9.5 behaviour in the ship tree first and record it in
  `gemrb-facts.md`. Easy, Balanced and Hard inventories stay unchanged.
- Decide whether the fruit drops as loot when the enemy dies without eating it, since that gives Hideous players extra
  healing. Ask the user if the answer is not obvious.
- Scenario per game: at Hideous a chosen enemy has the fruit and eats it below 35 % (tactic 9); at Balanced it has none.

## Done when
On Hideous the chosen enemies carry fruit and tactic 9 uses it in DS1 and DS2; no inventory changes below Hideous; the
suite gate passes.
