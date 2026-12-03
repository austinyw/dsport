---
type: task
title: 'Move boxes retrigger for every party member'
description: 'A move box handler guarded by Entered([ANYONE]) runs again for each member that walks in, so a trailing member restarts its dialog and cancels the Yes teleport of D1RG26''s hole.'
status: draft
task_state: done
priority: 3
size: M
depends_on: []
touches: [tools/translate/bafbuild.py, tests/scenarios/yes_no_exit.json]
tags: [translator, triggers, party]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-03T03:30:00Z
---

# Move boxes retrigger for every party member

## Goal
With a party of four, walking into a move box runs its handler once per member. Region 26's hole (D1RG2601, `Entered([ANYONE])` → `ActionOverride(Player1,StartDialogOverride("S0601469",...))`) opens "A hole in the ground... Do you wish to enter?" again as each trailing member enters; the restart clears Player1's queue, so after 'Yes' the party stays in D1RG26 (S0601469 loaded three times in one run). DS moves the party as one figure, so its box fires once for the party.

## Context
- Found in [Scenarios on a pregen party](/tasks/scenarios-on-pregens.md): `yes_no_exit` fails on pregen party 1 and now runs with `"party": 0`.
- [Translator internals](/translation/translator-internals.md), "Move triggers".

## Approach
- Fire a box once per party entry: e.g. guard the handler with a per-box global that is set on entry and cleared when no PC is in the box any more (`!Exists([PC][box])`-style rect test, as arena stage 1 does), or test `Entered(Player1)` only (the leader) if DS's trigger is the party's position.
- Check other move boxes with dialogs or teleports (D1RG1E gate, castle_gate) for the same effect.

## Done when
`yes_no_exit` passes without `"party": 0` (pregen party 1), and a box's handler runs once per party entry.

## Outcome (2026-12-03)
Proximity-region move-box handlers are now guarded by `Entered(Player1)` (travel regions keep `[ANYONE]`), matching DS, which moves the party as one figure. A "no PC left in the box" flag was tried and dropped: formation stragglers often still stand in the box's edge strips after the party walks out. `yes_no_exit` passes on pregen party 1 (no `"party": 0`); castle_gate, exit_side_effects and the full suite (112/112) pass. Side effect: NPCs no longer set boxes off (DS boxes are party triggers).
