---
type: task
title: 'DS1 gap: GPL 210 ranger-level experience roll (class-slot BITSNOOPs)'
description: 'GPL 210@0x05fd-0x0742 tests obj_special(0x26).17 and the class slots .71.35-37 with mask 512 (ranger), then awards (level bonus + Wis) x 75 XP on a d20; 4 BITSNOOP sites still assumed true.'
status: draft
task_state: proposed
parent: gap-bitsnoop-object-flags
priority: 6
size: S
depends_on: []
touches: [tools/translate/core.py]
tags: [translation, ds1, todo-gap]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-11T00:00:00Z
---

# DS1 gap: GPL 210 ranger-level experience roll

**Opened (agent, 2026-12-11)** from [gap-bitsnoop-object-flags](/tasks/gap-bitsnoop-object-flags.md).

**Justification:** 4 sites (S210917C, S210A976 @0x0609/0x0619/0x062f/0x0645) stay "assumed true", so the translated dialog always takes the class-slot-3 branch. The intent is clear (512 = the ranger class bit; `.71.38-40` are the slot levels; `lnum[4]` = Wis + 1 per 3 ranger levels, +2 on `lflag[0]`, + half `lnum[2]`; success when `lnum[4] >= RAND(20)` -> `AWARD(gname[6], lnum[4] * 75)`), but as written it cannot pass in DSUN.EXE: `.71.35-37` are byte class codes (yuan-ti `dsun-exe-reference.md` field table: character +0x21-0x23), so `& 512` is always 0; and `.17` is read off the combat record, not the class bits `.71.17` (like the race `.20` bug in [skill-checks](/decisions/skill-checks.md)).

## Approach
1. Decide with the skill-checks precedent ("the port follows the scripts' intent"): outer test -> `party_class_formula(512)` (a ranger in the party); the level bonus -> `LevelInClassGT(PlayerN, 2|5|8, 12)` per member; the roll at its median like `_ability_roll_cmp`.
2. Or record the branch as dead in DS (never passes) and fold it to false.

## Done when
The four GPL 210 sites leave `tools/todo_summary.py ds1`, or each has a recorded decision in `skill-checks.md`.
