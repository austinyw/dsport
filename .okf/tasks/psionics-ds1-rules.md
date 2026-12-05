---
type: task
title: 'Psionics: how DS1 psionics work (PSP pool, costs, regain, wild talents)'
description: 'Research and write down the DS1 psionic rules the port needs: PSP pool per PC and monster, cost per power, how PSPs come back, wild talent versus psionicist, saves. A concept page all psionic tasks build on.'
status: draft
task_state: done
priority: 4
size: M
depends_on: []
touches: [.okf/gameplay]
tags: [ds1, rules, psionics]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-05T13:00:00Z
---

# Psionics: how DS1 psionics work (PSP pool, costs, regain, wild talents)

**Opened (user, 2026-12-05):** split from the epic [phase-4-rules-ui](/tasks/phase-4-rules-ui.md) when the user asked to break every epic into real tasks; priority set by the agent.

## Goal
One concept page, `.okf/gameplay/psionics.md`, that states each DS1 psionic rule with its source (DSUN.EXE address, catalogue row or capture), so the effect, PSP and UI tasks need no guesswork.

**Result (2026-12-05):** [DS1 psionics](/gameplay/psionics.md) states the PSP formula (our exe's tables at `38D4:012B`, 0x0F after yuan-ti's address), cost/maintenance/score/discipline of all 34 powers read from DSUN.EXE `3FB9:0000`, the power check, regain on rest, the psionic defence and the starting powers (`38D4:0006`/`001C`, dumped from our exe; the loader at file 0x66CF1 skips 0xFF slots and reads all 11, so level 2 is level 1 plus 170 and 142); per-level range/area and the save-after-defence question went to [psionics-ds1-record-fields](/tasks/psionics-ds1-record-fields.md).

## Context
Sources: `ref/opends/docs/catalogues/spell-catalogue-ds1.md` (SPIN 139-172, type P: range, duration, area, damage word, effect code), [Creature spell and psionic sets](/gameplay/creature-spell-sets.md), [Character rules](/gameplay/character-rules.md) (the `DSPS139-172.SPL` stubs and `DSPSION.2DA`, chargen psionics). Port decision: psionics are faked with innate SPLs and variables ([Port decisions](/decisions/port-decisions.md)).
- Monster PSPs: `extract/ds1/records/monsters.json` `psp`. Power 249 "RESTORE PSIONIC STRENGTH POINTS" (2d6) is a stat power.
- Unknown today: the PC PSP formula, the cost of each power, whether PSPs regain on rest or over time, and how DS1 resolves a power (attack/defence modes or a plain save).

## Do
- Read the catalogue rows and DSUN.EXE (yuan-ti `dsun-exe-reference.md`) for the PSP formula, per-power cost and the regain rule; check against a capture or a DOSBox run where the EXE is unclear.
- Write the concept page, one section per rule, and list for each of the 34 powers: discipline, cost, range, duration, area and what it does.

## Done when
The page exists with a source for every number, and `okf:validate` passes.

## Verifier

### Verifier fail 1 (2026-12-05)

Reasons: The "Who knows which powers" section (`.okf/gameplay/psionics.md:73`) says the level-2 psionicist starting list is level 1 "with 170 for 169", and marks it "checked", but our exe's row at `38D4:001C + 11×2` reads 139, 147, 162, 144, 170, 142, then an empty slot (0xFF) and 169 in slot 11, which is yuan-ti's list and not our exe's. The author must re-read that row and trace whether `6ECD:1871` stops at the first 0xFF or reads all 11 slots. Then correct the level-2 list: add 142, and say whether 169 is kept. Finally, re-check that every other "checked" number was read from our exe and not copied from yuan-ti.

- check-done-when: fail - Dumping DSUN.EXE `38D4:001C + 11×2` gives [0,8,23,5,31,3,255,…,30] → 139,147,162,144,170,142,…,169, which contradicts the page's "checked" level-2 psionicist list (missing 142, and 169 is not replaced); the page's other dumped numbers match, and okf_validate's only error is in a file identical on main.
- check-scenarios: n/a - The branch changes only .okf docs and adds no scenarios.
- check-loosened: n/a - `git diff main...HEAD --stat` shows no changes under tests/.
- check-todo-delta: n/a - This is a documentation/research task, not a translator task.
- check-followups: pass - psionics-ds1-record-fields covers the page's two "Open points" (per-level range/area, save after defence), which this task's Result explicitly hands off; neither is part of this task's "Done when".

**Fixed (2026-12-05, attempt 2):** re-dumped `38D4:001C + 11 × level` from our exe (level 2 = 0,8,23,5,31,3,FF×4,30) and disassembled the loader (our file 0x66CF1; the slot loop at 0x66DAF does `cbw`, skips −1 and runs to slot 11). The page now lists level 2 as 139, 147, 162, 144, 170, 142, 169, notes that the level is not clamped, and fixes "starting XP never passes 3" (3000 XP is psionicist level 2). Re-checked every other dumped number against our exe: the four PSP tables at `38D4:012B`, the three wild-talent rows, psionicist levels 1 and 3, and the ability, modifier, cost, maintenance, discipline, science/defence flags and attack mode of all 34 power records at `3FB9:0000`. All of them match the page.
