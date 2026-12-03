---
type: task
title: 'Translate RANGE(gname[5|6], gname[7]) in actor handlers and USEWITH handlers'
description: 'RANGE(gname[6], gname[7]) is left in door-actor ATTACK handlers (DS2141..DS2158, GPL 138@0x0175 "> 1": missile vs melee) and in dialogs started by actor handlers (S1082643 announcer "> 12", S1380EF9/S138456A), where gname[6] (attacker/user) and gname[7] (Myself) both map to Myself.'
status: draft
task_state: open
priority: 6
size: M
depends_on: []
touches: [tools/translate/core.py, tools/translate/bafbuild.py]
tags: [conditions, translator, range]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-03T00:00:00Z
---

# Translate RANGE(gname[5|6], gname[7]) in actor handlers and USEWITH handlers

## Goal
Give `core.range_formula` a translation for RANGE(gname[6], gname[7]) when the handler's host is an actor, where `bafbuild.gname_maps` maps both registers to `Myself` (so `a == b` raises), or record why none exists.

## Context
- Left over from [range-gname7-area-handlers](/tasks/range-gname7-area-handlers.md) (count of `RANGE between` lines with these pairs in `work/ds1/src` after its build: GPL138@0x0175 24, GPL149@0x03b1 14, GPL124@0x0e2b 6, plus the dialogs below).
- Door-actor ATTACK handlers (`CREATE_ATTACK_TRIGGER`, GPL 138@0x0001 / 0x00c6, DS2141 ... DS2158): `RANGE(gname[6], gname[7]) > 1` -> "Your missile weapons hit the door, but do not damage it." gname[6] is the attacker here, so IE `Range(LastAttackerOf(Myself), 3)` (or the attack trigger's own object) may express it; check what the ATTACK dispatch guard (`dispatch_guard`) leaves in `LastAttacker`.
- Dialogs started by actor handlers, still "assumed true" (so the "too far" branch is taken): S1082643 (DS91, GPL 108@0x0171 "> 12": "You are too far away to talk to the Announcer"), S1380EF9 / S138456A (DS2152 / DS2151 USEWITH, GPL 138@0x0175). For a talk/use the PC walked up first, as in the info-point click case (`_click_owner`); `gname_maps` per host does not know the trigger kind, so it needs a per-kind map (gname[6] = the user/attacker, gname[7] = Myself).
- USEWITH handlers of info points (not folded by the LOOK/USE click arrival): GPL 149@0x03b1 (D1RG2304/2305 dig spot, item 1380; 14 lines) prints "You are too far away" when `RANGE(gname[5], gname[7]) < 4`, which reads inverted if gname[7] were the target, so find what gname[7] holds in a USEWITH (the item? the target?) before translating it; GPL 124@0x0e2b (D1RG2815..., item 2250; 6 lines, `< 11` sets lflag[3]). Before range-gname7-area-handlers these bodies were skipped (taken as false); folding GPL 149 as "adjacent" removed 8 dig dialogs, so it was reverted.

## Done when
`grep -rh "RANGE between" work/ds1/src | grep -c "RANGE(gname\[[56]\], gname\[7\])"` is 0 after a build (or each remaining kind is documented as untranslatable), and all scenarios pass.
