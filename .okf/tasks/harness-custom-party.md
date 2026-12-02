---
type: task
title: 'Harness: custom parties'
description: 'Scenarios should create specific parties (classes, items) for tests.'
status: draft
task_state: done
priority: 4
size: M
depends_on: [/tasks/ds1-party-chargen.md]
touches: [tools/harness.py, gemrb/GUIScripts/darksun/DSHarness.py]
tags: [harness]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-11-24T07:51:15Z
sources:
  - id: plan-md
    resource: git:77ea09f:PLAN.md
    title: 'PLAN.md (removed; tasks moved here)'
  - id: features-md
    resource: git:77ea09f:FEATURES.md
    title: 'FEATURES.md (removed; ideas moved here)'
---

# Harness: custom parties

## Goal
`start.party` builds the party ([idea](/ideas/debug-scene-jump.md)).

## Done when
A scenario uses a custom party.

## Result
Done: `start.party` accepts a list of member specs (DSHarness.PartyDrafts -> SetupGame.CreateCustomParty -> DSCharGenRules.FinalizePC); per-member `items`. `tests/scenarios/custom_party.json` passes 8/8 (2026-12-02); `stat_roll_halfling` (pregen party) still passes.

## Depends on
- [DS1 party creation](/tasks/ds1-party-chargen.md)
