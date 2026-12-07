---
type: task
title: 'DS1: scenarios for the scroll spells (summons, self buffs, Color Spray)'
description: 'The 18 scroll SPLs from ds1-scroll-spells-spl are checked by spells.py --selftest and the copyable-scroll step only; no scenario casts them in GemRB.'
status: draft
task_state: done
parent: ds1-scroll-spells-spl
priority: 5
size: M
touches: [tests/scenarios, tools/spells.py]
verify: [scroll_spell_self, scroll_spell_summons, scroll_spell_color_spray]
tags: [spells, tests]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-06T00:00:00Z
---

# DS1: scenarios for the scroll spells

## Context
[ds1-scroll-spells-spl](/tasks/ds1-scroll-spells-spl.md) converted the 18 DS1 wizard scroll spells without an SPL (see [creature spell sets](/gameplay/creature-spell-sets.md) "DS1 scroll spells"). Their bytes are self-tested, but nothing checks in GemRB that:
- Monster Summoning III (DSSP066) brings exactly one of D1C00053/00156/00160 as an ally and it vanishes after 4+L rounds (opcode 67 probability ranges on the shared roll, `CreateUnsummonEffect`);
- Summon Shadow (DSSP067) brings D1C00153 (its CRE is built only for the summons);
- the self spells (Mirror Image, Spirit Armor, Fire Shield, Minor Globe) land on the caster from both the SPL and the scroll's cast header (target 5);
- Color Spray's fixed 160 cone (DSPC160, shared with Cone of Cold level 4) holds who it should.

## Approach
One scenario per group, like `spell_area_line_cone` / `scroll_learning`: cast with `SpellRES` / use the scroll, then read the targets' state.

## Done when
The scenarios pass and each finding that differs from the expectation is fixed or filed.

## Outcome (2026-12-06)
Three scenarios, all passing:
- `scroll_spell_self`: Mirror Image, Spirit Armor, Fire Shield and Minor Globe from the SPL (`ForceSpellRES` on Myself, a non-preserver) and from the scroll (`UseItem`, header 0 = cast header, by the preserver). Printed: images 3, AC 10 -> 4, save vs spell 11 -> 8, fire and cold resistance 0 -> 50, `IE_MINORGLOBE` 14 (levels 1-3); the four scrolls are consumed.
- `scroll_spell_summons` (on D1RG03: D1RG1D, 1E, 1F and 28 place D1C00053/156/160 themselves): Summon Shadow brings DS153 as an ally, gone after 24 s (caster level 3: (1+3) rounds); Monster Summoning III brings exactly one ally (run: DS53, gone after 40 s).
- `scroll_spell_color_spray`: from [2700.2388] at [2900.2388] it holds (`IE_HELD`) only the PC 160 px in front, not the caster, one 100 px behind or one 300 px out (reach 240 px).

Findings fixed:
- **Monster Summoning III creatures never left, two times in three.** GemRB's `EffectQueue::CreateUnsummonEffect` copies the opcode 67 effect with its probability range and applies the copy with a fresh roll, so the unsummon landed only when the new roll fell in the same third (first run: DS160 still there 90 s after its 42 s). `spells.summon` now gives the multi-creature summons three opcode 146 (mode 1, the cast's caster level) effects carrying the ranges, each casting a sub-spell `D1M<oid>` (one header per caster level, target the caster) whose opcode 67 has the whole range. Selftest checks both. Pitfall added.
- **Missing `SPGFLSH1.bam`**: the unsummon plays it (an SPL feature block has no Resource3). `spells.write` ships a blank 1x1 BAM; the summons scenario checks the log has no "Couldn't find 'SPGFLSH1".

Filed: [fatigmod-2da-missing](/tasks/fatigmod-2da-missing.md) (thousands of `fatigmod.2da` errors per run log).

## Verifier

### Verifier fail 1 (2026-12-06)

Reasons: the verifier passed it, but session.py finish refused: its build), or, for a scenario of behaviour that already worked, add `"covers_existing": "<reason>"` to it new scenario scroll_spell_summons has no prove entry (D:\Downloads\gemrb\dsport\.claude\worktrees\ds1-scroll-spell-scenarios\build\prove.json): run `tools/harness.py --prove scroll_spell_summons` in the worktree (after its build), or, for a scenario of behaviour that already worked, add `"covers_existing": "<reason>"` to it task ds1-scroll-spell-scenarios has no `verify: [scenario, ...]` (the scenarios that prove it) and no `verify_none: <reason>` line: add one to its task file and commit

- check-done-when: pass - My run of the three scenarios gave "3/3 passed in 96s" (exit 0) on a current build; the run log shows "Found 'SPGFLSH1.bam'" with no missing-file error, and `spells.py --selftest` says "selftest: ok".
- check-scenarios: pass - The scenarios cast the SPLs with `ForceSpellRES` and read the scrolls with `UseItem`, as the Approach asks, and every expect reads something the game produced (images, AC and save changes, resistances, IE_MINORGLOBE, IE_HELD, a summon appearing and leaving) rather than a value the scenario set itself.
- check-loosened: pass - `git diff main...HEAD -- tests/` only adds three new scenario files and changes no existing scenario.
- check-todo-delta: n/a - This is not a translator task: the only tool change is `tools/spells.py` (how SPLs are built), with no translation or script-patch changes.
- check-followups: pass - The filed `fatigmod-2da-missing` task is about log noise from a missing `fatigmod.2da` file, which is unrelated to this task's `Done when` (the scenarios pass and each mismatch found is fixed or filed).
