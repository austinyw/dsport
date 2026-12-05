---
type: task
title: 'XP sharing: does DS1 divide kill XP among dead party members too?'
description: 'DS1 divides a hostile''s XP by party_count() and awards it to the four party slots; GemRB divides among living members only. Decode whether DS1 counts and pays dead or unconscious members, and match it.'
status: draft
task_state: proposed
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
