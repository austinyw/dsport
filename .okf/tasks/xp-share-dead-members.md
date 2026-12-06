---
type: task
title: 'XP sharing: does DS1 divide kill XP among dead party members too?'
description: 'DS1 divides a hostile''s XP by party_count() and awards it to the four party slots; GemRB divides among living members only. Decode whether DS1 counts and pays dead or unconscious members, and record the result.'
status: draft
task_state: done
priority: 5
size: S
parent: rules-ds-vs-bg2-audit
depends_on: []
touches: [.okf/decisions/ds-vs-gemrb.md]
verify_none: "Disassembly decode of DSUN.EXE and OKF decision-table update; verified independently by verifier against 0x592b2/0x5ea09/0x6b817 and GemRB Game.cpp:1237"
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
Read `party_count()` and the award loop in DSUN.EXE: do they skip slots with status >= 3 (dying or dead)? Record the finding in [Dark Sun way or GemRB way](/decisions/ds-vs-gemrb.md); if DS1 differs and GemRB has no built-in option, file a `needs-user` decision task for the port change (generated death script vs upstream GemRB option vs keep GemRB's rule).

## Result (agent, 2026-12-06)
DS1 differs from GemRB. Decoded in DS1 DSUN.EXE with `ndisasm -b16` and opends `ovr-map.py` (far-call segment words are segtab byte offsets: `0x508` -> segtab[0xa1] para 0x41f1 = overlay segment 10; `0x568` -> para 0x4251 = segment 22; stub n at offset 0x20 + 5n):
- `party_count` = segment 10 entry 6 (file 0x5ea09) counts slots 0-3 with a non-zero STATE slot-table byte `0x360:0xc36 + 3*i`, with no status test: dead members count in the divisor.
- The payer = segment 22 entry 12 (file 0x6b817) skips a slot whose combat status `+0x1c` is above 2 (3 dying, 5 dead, 8 annihilated): the dead get nothing and their share is lost.
- GemRB `Game::ShareXP` divides by and pays the living only, so the port gives the living more than DS1 when a member is dead.

The row in [Dark Sun way or GemRB way](/decisions/ds-vs-gemrb.md) now says so. Re-scoped to decode-only because GemRB has no built-in option to divide by dead members, so matching DS1 requires a user decision (generated death script across all creatures vs upstream GemRB option vs keeping GemRB's living-only divisor); filed as [xp-share-ds-divisor](/tasks/xp-share-ds-divisor.md) (`needs-user`), which also notes that DS1 awards on any hostile death, not only party kills.

## Verifier

### Verifier fail 1 (2026-12-06)

Reasons: The decode is correct and verified (party_count at file 0x5ea09 counts every occupied slot with no status test, and the payer at 0x6b817 skips status > 2, so a dead member's share is lost), but the task's description and "Do" both require making the port match ("kill-XP script or a GemRB option"), and the branch instead files that same work as the follow-up `xp-share-ds-divisor` without giving a reason for splitting it off; the author must either implement the match here with a scenario (4 PCs, one dead, living PCs each get XP/4), or explicitly re-scope this task's Do/description to decode-only with a stated reason (e.g. the fix needs a user choice between a death script and an upstream GemRB option), so the follow-up is genuinely new scope.

- check-done-when: pass - There is no "Done when" section; my disassembly at 0x592b2 (`call 0x508:0x3e`, then `call 0x568:0x5c` for slots 0-3), 0x5ea09 (`cmp byte [es:bx+0xc36],0x0` with no status test) and 0x6b817 (`cmp byte [es:bx+0x1c],0x2; jng`, `test ax,0x1` on +0x1d), plus `Game.cpp:1237` `GetPartySize(true)`, confirms every decoded claim and the updated ds-vs-gemrb row.
- check-scenarios: n/a - `git diff main...HEAD --stat` touches only four `.okf/` markdown files and no `tests/scenarios/` file.
- check-loosened: n/a - The diff has no `tests/` changes, so no existing expect, wait or timeout was loosened.
- check-todo-delta: n/a - This is a decode and docs task, not a translator task: no `tools/ds1_*`/`ds2_*` or script patch changed.
- check-followups: fail - The task's own description ("Decode ... and match it") and Do ("make the port match (kill-XP script or a GemRB option)") include the port change, yet the branch moves exactly that into the new `xp-share-ds-divisor.md` with no stated reason for the split.
