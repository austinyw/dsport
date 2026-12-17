---
type: task
title: 'Self-TRANSFORM of a multiply placed object still creates behind the response'
description: 'instances.self_create_first leaves a self-TRANSFORM of an object placed more than once as ActionOverride on every instance, so the sender''s new creature appears after the response; DS1 DS67/DS68 -> DS138 then ActionOverride("DS138",Attack(Player1)) finds nothing.'
status: draft
task_state: done
verify: [transform_multi_order, range_other]
parent: transform-queue-order
priority: 6
size: M
touches: [tools/translate/instances.py, tests/scenarios/transform_multi_order.json]
tags: [translator]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-12T00:00:00Z
---

# Self-TRANSFORM of a multiply placed object still creates behind the response

**Opened (agent, 2026-12-12):** found in [transform-queue-order](/tasks/transform-queue-order.md).

## Found
- `instances.self_create_first` makes a self-TRANSFORM's create plain only when the object is placed once. A
  multiply placed object shares one CRE script, and `ActionOverride("DS67",...)` is repeated for `DS67_2`, ...,
  so a plain create for the sender would create twice for whichever instance runs it (its own name is in the list).
- DS1: `DS67.baf` / `DS68.baf` (both multiply placed) TRANSFORM into 138, then `ChangeEnemyAlly("DS138",...)` and
  `ActionOverride("DS138",Attack(Player1))` in the same response; the attack order finds no 138 yet.

## Do
- Find a form that creates the sender's own copy first without a second copy (e.g. plain create plus the other
  instances' overrides guarded per instance, or move the later actions into 138's script), check DS67/68 in game.

## Done when
A harness scenario shows DS138 attacking Player1 from the DS67/68 response.

## Result
**Result (agent, 2026-12-17):** done. `instances.sender_copy_first` (on the expanded BAF) moves a multiply placed
object's self-TRANSFORM creates out of the response into one `Continue()` block per copy above it, with the same
condition + `Name("DS67_<k>",Myself)`: that copy's create is plain, the other copies keep their `ActionOverride`. Only
when the response acts on the new creature afterwards and not before. A scan of both games' Stage A finds exactly two
such scripts, DS1 `DS67.baf` and `DS68.baf`; those are the only two DS1 BAF files that differ from main's, DS2 has none.
Evidence: `transform_multi_order` (Player1 attacks `DS67_3`, not the first copy): `--prove` main FAIL / this build PASS.
run.log: ds67_3 creates first, and ds138's first Attack comes before its own AL138 `ChangeEnemyAlly`, so it is the
response's order, not DSCOMBAT's; exactly 14 creates for the 14 slaves. The order reaches one 138 (all 14 share the name
`DS138`); the others turn hostile through the AL138 mirror and attack through `DSCOMBAT`, as before.
TODO-site totals (`tools/todo_summary.py`): DS1 951 -> 951, DS2 3522 -> 3522, delta 0 (only already translated lines move).
