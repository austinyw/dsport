---
type: task
title: "Combat: GemRB looks up '*.spl' when Navo (DS1 default party) hits"
description: "On a hit by Navo (Player3 of the DS1 default party), GemRB logs \"Couldn't find '*.spl'\" right after two \"Couldn't find 'DPC00.2da'\" lookups. Find what asks for spell '*' and fix the data, or show it is harmless and say why."
status: draft
task_state: open
priority: 8
size: S
parent: combat-flank-backstab
depends_on: []
touches: [gemrb/override]
tags: [combat, ds1, log-noise]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-08T19:10:00Z
---

# Combat: GemRB looks up '*.spl' when Navo hits

**Opened (agent, 2026-12-08)** while testing [combat-flank-backstab](/tasks/combat-flank-backstab.md): its scenario `rear_attack_busy` has the party attack each other in D1RG1D.

## Evidence
- Every run of `rear_attack_busy` logs `[ResourceManager/ERROR]: Couldn't find '*.spl'.` once or twice, each time after `Performattack for Navo, target is: Seline`, two `Couldn't find 'DPC00.2da'` lines, and before the `[Attack/COMBAT]` result line.
- Also on main's game (the prove base, run `build/prove-base/harness/runs/20261208-190028-rear_attack_busy` in that worktree), so it predates the rear-attack change.
- None of the last 200 runs on main logged it: no other scenario has Navo hit someone.
- No ITM in `build/ds1/override` has a feature block whose resource is `*` (scanned 2026-12-08), so it is not an item effect's resref.

## Do
- Find the lookup in GemRB (grep `gemrb-facts.md` first): candidates are Navo's CRE (a spell or effect field holding `*`), his weapon's on-hit or a `DPC00.2da`-driven path (`DPC` tables are per-class/kit data).
- Fix the data that holds `*`, or record why it is harmless.

## Done when
Navo's hit no longer logs `'*.spl'` (a scenario step `no_log` covers it), or the task says why it is harmless and is closed.
