---
type: task
title: 'obj_special(0x20+k).72 = name(-N) sets register k; lever 2268 guard fight'
description: 'GPL 17@0x0350 assigns OTHER''s id (obj_special(0x28).72 = name(-160)) to point gname[8] at object 160; the translator says "assignment not expressible". Model it as a register set and prove lever 2268''s guard fight.'
status: draft
task_state: done
priority: 3
size: S
depends_on: []
touches: [tools/translate/core.py, tools/translate/actions.py, tests/scenarios/lever_guards.json]
tags: [registers, combat, doors, levers]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-01T03:30:00Z
---

# obj_special(0x20+k).72 = name(-N) sets register k; lever 2268 guard fight

## Goal
Writing the id field of a register object (`obj_special(0x20+k).72 = name(-N)`, also `SETRECORD (special 40).72 = name(-N)`) sets `gname[k]` to object N, so the code after it (RANGE/REQUEST 18/HUNT on `gname[8]`) translates.

**Result (2026-12-02):** the VM says field 72 is the object's id (combat record +6), so the write renames the object in OTHER rather than retargeting the register. `actions.rename_actions` emits a `// ALIAS` marker and `core.resolve_aliases` repeats later actions on `"DS160"` for the renamed guard 260; lever 2268 now makes 108, 160 and 260 hostile. Scenario `lever_guards` passes; the creature-pair `RANGE(name(-260), name(-55))` at 0x036b stays TODO ([range-creature-pair](/tasks/range-creature-pair.md)). See [Translator internals](/translation/translator-internals.md) "Writing an object's id renames it".

## Context
- Since [range-placed-object](/tasks/range-placed-object.md), pulling lever 2268 (door 2181, GPL 17@0x030e) with guards 260/108 in D1RG1D runs the guard branch: 108 turns hostile and attacks, and CALL_LOCAL 0x03fb makes 160 hostile and hunt. The step `obj_special(0x28).72 = name(-160)` at 0x0350, and the following `RANGE(gname[8], name(-55)) < 10` → `REQUEST(18, gname[8], 2, 0)` + `HUNT(gname[8])`, are skipped. `set_door` removes the guards to avoid this branch.
- Is writing field 72 really a register retarget, or does DS overwrite the id of the object in OTHER (renaming that object)? Check the VM (ref/opends gpl-vm.md, yuan-ti `GplFieldMap`/SET handling) before modelling it; record the answer in [Translator internals](/translation/translator-internals.md) "Engine-set OTHER".
- Registers: `core.set_register`, `env['_reg8']`.
- The `RANGE(gname[8], name(-55)) < 10` test is a distance between two non-owner objects: it needs [range-party-distance](/tasks/range-party-distance.md)'s mechanism or stays TODO.

## Done when
A scenario `lever_guards` pulls lever 2268 with the guards present and sees 108 (and 160 if in the region) turn hostile, and the 0x0350 TODO is gone.
