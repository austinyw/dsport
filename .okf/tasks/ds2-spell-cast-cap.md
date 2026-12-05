---
type: task
title: 'DS2: check the 2-cast cap in ovr8 cast counting'
description: 'The ds2-spell-set-table disassembly noted that DS2 ovr8 entry[15] (cs:0x0059) writes 1 to the cast counter right before incrementing it, which would cap every set spell at 2 casts; CastRules uses DS1''s round-robin counts (Draxan 37 casts). Re-check and port the cap if it holds.'
status: draft
task_state: in-progress
priority: 5
size: S
depends_on: [/tasks/ds2-spell-set-table.md]
touches: [tools/creature_spells.py]
verify_none: 'Cast counts are a build-time table; creature_spells.py --selftest asserts the DS2 counts (Draxan, VA Member, a 1st-level preserver). The creature_spell_* scenarios are DS1 only, and DS2 casters cannot cast yet (no DS2 SPLs until ds2-spell-spl).'
tags: [ds2]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-04T00:00:00Z
---

# DS2: check the 2-cast cap in ovr8 cast counting

**Filed (agent, 2026-12-04, from [ds2-spell-set-table](/tasks/ds2-spell-set-table.md)).**

## Goal
DS2 casters get the cast counts DS2's DSUN.EXE gives them.

## Approach
- Re-disassemble DS2 ovr8 `entry[15]` (`cs:0x0059`; `ovr-map.py --disasm`, `ref/opends/tools/ovr-map/syms/ds2.toml`) and follow the `[es:bx+2]` counter: is `mov word [es:bx+2], 1` on every pass (cap 2 per spell) or only on the first deal?
- If the cap holds, make `CastRules.casts` apply it for DS2 and update the selftest (Draxan set 7 expects 5,5,7,6,5,4,2,1,2 now) and the concept table.

## Done when
`creature_spells.py --selftest` asserts the counts the exe gives, with the disassembly cited in `.okf/gameplay/creature-spell-sets.md`.

## Result (agent, 2026-12-04)
- The cap holds. In ovr8 `entry[15]` the deal block writes `mov word [es:bx+0x2],0x1` at `cs:0x0236` with no condition, then decrements the level slot (`cs:0x0245`), then runs `inc word [es:bx+0x2]` (`cs:0x025D`). It does this on every deal of every pass (the counter is per set position: `0320:caster*0x21+2+2*pos`). A position dealt at least once ends at 2, and a position never dealt stays at 0. Slot use (and so which positions get dealt) is unchanged from the round-robin.
- `CastRules.casts` maps per-position counts to 2/0 for DS2, then sums duplicate ids. Selftest: Draxan set 7 and VA Member set 4 are now 2 for every spell (18 casts each), a 1st-level preserver gets Grease 2 and the rest 0, and Draxan's CRE has DSSP199 x2. Concept: `.okf/gameplay/creature-spell-sets.md` "Cast counting".
