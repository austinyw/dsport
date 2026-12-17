---
type: task
title: 'DS2: ActionOverride on the second and third copy of a created creature (DS428_2) finds nobody'
description: 'D2RG43''s init creates three D1C00428 and orders DS428 and DS428_2 to attack Player1; GemRB names every copy DS428, so the DS428_2 order fails ("ActionOverride failed ... Object: DS428_2") and only one copy attacks.'
status: draft
task_state: open
parent: ds2-d2rg43-init-freeze
priority: 5
size: S
depends_on: []
touches: [tools/translate/instances.py, tools/translate/actions.py, tests/scenarios]
tags: [ds2, translation]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-07T00:00:00Z
---

# DS2: ActionOverride on the second and third copy of a created creature (DS428_2) finds nobody

## Goal
Every copy the original orders gets its order: the three DS428 the D2RG43 init creates all attack, as in DS2.

## Context
- Seen in `ds2_portal_d2rg44` (ds2-d2rg43-init-freeze, 2026-12-07): `[GameScript/ERROR]: ActionOverride failed ... Object: DS428_2` once per run. The init (`work/ds2/merged/baf/D2RG43.baf`, every init block) has 3x `CreateCreature("D1C00428",[1608.4056],0)`, then `ActionOverride("DS428",Attack(Player1))` and `ActionOverride("DS428_2",Attack(Player1))`.
- DS addresses objects by name, so the original's one order reaches every object 428, the three created ones included. `tools/translate/instances.py` repeats a `"DS<oid>"` action once per placement (`DS428_2`, ...; counts from the placed instances, `actors.instance_name`), but the created copies all carry the CRE's script name `DS428`, and GemRB's `ActionOverride` acts on the first match only. So one created copy attacks, and the `DS428_2` copy line names nobody. Related: [ds2-d2rg01-empty-actionoverride](/tasks/ds2-d2rg01-empty-actionoverride.md) (DS136_2).
- Options: give each `CreateCreature` of the same CRE in one response its own script name (a per-copy CRE `D1C00428`/`..._2` with script name `DS428_2`, matching the instance scheme), or count created copies into the instances pass.

## Done when
The init's attack order reaches each created DS428 (no "ActionOverride failed ... DS428_2" in the log), shown by a scenario (e.g. `ds2_portal_d2rg44` expecting each DS428 attacking, or a new one), and the DS2 suite passes.
