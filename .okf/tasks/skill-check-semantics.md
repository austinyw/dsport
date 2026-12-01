---
type: task
title: 'Skill checks: source the REQUEST 3 DC and fix class-bit equality'
description: 'The REQUEST 3 DC formula (35 - 2 * situation) and the STAT_ROLL/BITSNOOP register-keeping claims in core.py have no cited source, and `.71.17 == mask` (pure single class) is translated as "any member has that class".'
status: draft
task_state: done
priority: 3
size: M
depends_on: []
touches: [tools/translate/core.py, .okf/decisions/skill-checks.md, tests/scenarios/skill_dialog_pickpocket.json, tests/scenarios/skill_dialog_trap.json, tests/scenarios/skill_lockpick.json]
tags: [translator, rules, skills, audit]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-11-30T12:00:00Z
---

# Skill checks: source the REQUEST 3 DC and fix class-bit equality

## Goal
Make the skill-checks translation (commit 5d65dee) match what DSUN.EXE does, or record exactly where and why it deviates.

**Result (2026-12-01):** REQUEST 3 now passes at `skill >= 51 - situation` (the >50% point of DSUN.EXE's `rand() % 100 < chance + situation`, yuan-ti `87B3:0488`), all eight skills need thief levels; STAT_ROLL left the register-keeping list (BITSNOOP stays: VM-only, opends `0xa5a3`); `obj.71.17 == c` is `Class(PlayerK, cid)`; sources and deviations are in [the decision](/decisions/skill-checks.md).

## Context
Found by [review-gemini-work-claude](/tasks/review-gemini-work-claude.md). Read [Skill, ability, class and lock checks](/decisions/skill-checks.md) first.

1. **DC formula has no source.** `tools/translate/core.py` `SKILL_BASE_DC = 35` and `skill_check_formula` (`dc = clamp(35 - 2 * situation, 15, 95)`). Neither the decision concept nor `ref/` cites DSUN.EXE or yuan-ti for it. The 27 REQUEST 3 sites (DS1 `gpl028/038/069/071/120/137/138/146/154/164/193`, DS2 `gpl009/047/092/185/220/228/234/245/268/269/277/292`) use situations from -20 to +10, so the formula decides every outcome. Find REQUEST 3 in the DSUN.EXE disassembly (as `dsun-exe-reference` did for other requests) and derive the real threshold, e.g. `skill + k * situation` against a d100.
2. **Register-keeping claims.** `REG_KEEPING_CALLS` gained `STAT_ROLL` and `BITSNOOP` with no evidence that either leaves gname[8] alone. The other entries cite a GPL site. Verify each one or remove it.
3. **Class-bit equality is too broad.** `field_formula` maps `obj_special(0x25).71.17 == c` to `party_class_formula(c)`, meaning "a party member has a level in that class". DS1 `gpl142@0x14b0` / `@0x14c3` test `== 128` / `== 256`: the active member is exactly a single-class preserver or psionicist. A fighter/mage/thief now passes the `== 128` test. Translate `==` as "a party member whose class is exactly that single class" (a `Class(PlayerK, MAGE)` OR), and keep the overlap form for `&` / BITSNOOP.
4. **Doc/code mismatch.** The decision concept says a rolled ability check is evaluated at `b + m // 2`, but `_ability_roll_cmp` uses `base + (n - 1) // 2`. Fix the concept.

## Approach
Disassemble the REQUEST dispatcher's case 3 and STAT_ROLL/BITSNOOP. Change `SKILL_BASE_DC`/`skill_check_formula` only if the engine differs. Add the source to the decision table.

## Done when
- The decision concept cites a source (address or reference) for the REQUEST 3 threshold and the register behaviour, or marks each as a deliberate deviation with a reason.
- The `== 128` site in G142 dialogs is gated on a single-class preserver. Check it with `try_dialog.py` or a scenario.
- Skill scenarios still pass.

## Depends on
- None
