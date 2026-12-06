---
type: task
title: 'XP sharing: does DS1 divide kill XP among dead party members too?'
description: 'DS1 divides a hostile''s XP by party_count() and awards it to the four party slots; GemRB divides among living members only. Decode whether DS1 counts and pays dead or unconscious members, and match it.'
status: draft
task_state: done
priority: 5
size: S
parent: rules-ds-vs-bg2-audit
depends_on: []
touches: [.okf/decisions/ds-vs-gemrb.md]
tags: [rules, xp, ds1]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-05T18:00:00Z
---

# XP sharing: does DS1 divide kill XP among dead party members too?

**Opened (agent, 2026-12-05):** found by [rules-ds-vs-bg2-audit](/tasks/rules-ds-vs-bg2-audit.md); see the row in [Dark Sun way or GemRB way](/decisions/ds-vs-gemrb.md).

## Sources
- opends `combat-flow.md` section 8: `award_monster_xp` (DS1 ovr5 local 0x25f2, file 0x592b2): `each = charrec[ci+4] / party_count()`, awarded to the four fixed party slots.
- GemRB `Game::ShareXP`: divides by `GetPartySize(true)` (alive only); the dead get nothing.

## Do
Read `party_count()` and the award loop in DSUN.EXE: do they skip slots with status >= 3 (dying or dead)? If DS1 differs, make the port match (kill-XP script or a GemRB option); else mark the row "same".

## Result (agent, 2026-12-06)
DS1 differs from GemRB. Decoded in DS1 DSUN.EXE with `ndisasm -b16` and opends `ovr-map.py` (far-call segment words are segtab byte offsets: `0x508` -> segtab[0xa1] para 0x41f1 = overlay segment 10; `0x568` -> para 0x4251 = segment 22; stub n at offset 0x20 + 5n):
- `party_count` = segment 10 entry 6 (file 0x5ea09) counts slots 0-3 with a non-zero STATE slot-table byte `0x360:0xc36 + 3*i`, with no status test: dead members count in the divisor.
- The payer = segment 22 entry 12 (file 0x6b817) skips a slot whose combat status `+0x1c` is above 2 (3 dying, 5 dead, 8 annihilated): the dead get nothing and their share is lost.
- GemRB `Game::ShareXP` divides by and pays the living only, so the port gives the living more than DS1 when a member is dead.

The row in [Dark Sun way or GemRB way](/decisions/ds-vs-gemrb.md) now says so. Matching needs a port change (no GemRB option exists), filed as [xp-share-ds-divisor](/tasks/xp-share-ds-divisor.md) (proposed), which also notes that DS1 awards on any hostile death, not only party kills.
