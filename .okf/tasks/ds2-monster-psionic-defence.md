---
type: task
title: 'DS2 monster psionic powers: the psionic defence'
description: 'The DS2 monster powers with a psionic secondary type (spells.MONS_PSI, e.g. 300 Psionic Blast) skip the psionic defence the party powers now meet; trace whether DS2.EXE rolls it for them and port it if so.'
status: draft
task_state: proposed
parent: psionics-psionic-defence
priority: 6
size: S
depends_on: [/tasks/psionics-psionic-defence.md]
touches: [tools/spells.py, tests/scenarios]
tags: [ds2, rules, psionics]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-12T12:00:00Z
---

# DS2 monster psionic powers: the psionic defence

**Opened (agent, 2026-12-12):** found by [psionics-psionic-defence](/tasks/psionics-psionic-defence.md).

## Finding
[psionics-psionic-defence](/tasks/psionics-psionic-defence.md) ported DS1's psionic defence for the six psionic-element powers (`DSPS159`..`DSPS170`, `spells.psi_defence_fx`, [DS1 psionics](/gameplay/psionics.md) "Port psionic defence"). DS2's own monster powers (`spells.MONS`, game `'mons'`; those in `MONS_PSI`, such as 300 Psionic Blast, carry the psionic secondary type) are separate SPLs and keep their save only. Whether DS2's special-attack code (ovr4, [monster defences](/reference/2e-dark-sun/monster-defenses.md)) runs the defence (DS1 `6698:0E68`) for them is not traced.

## Why
If DS2 rolls the defence for them, a party member's defence mode does nothing against a DS2 monster's psionic attack in the port.

## Do
- Trace in DS2.EXE whether a mode-0 or on-hit psionic power goes through the defence routine (DS1's `80F5:28F2` element-0x400 path), and with which kept roll (a monster's check).
- If it does: give those SPLs `psi_defence_fx`'s chain (a monster's roll in SCRIPTINGSTATE8 like DS1's `dscombat.psi_check_blocks`), and a scenario.

## Done when
The trace answer is in the concept page, and a ported defence (if any) has a scenario.
