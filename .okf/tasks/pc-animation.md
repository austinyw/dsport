---
type: task
title: 'Give the party characters real Dark Sun sprites'
description: 'The PCs still use the GemRB demo animation 0xC800 (CHMB1) with stand-only placeholders for every other stance, so a dead or sleeping PC stands upright; convert the DS1 party sprites into a PC animation.'
status: draft
task_state: done
priority: 3
size: L
depends_on: []
touches: [tools/pregens.py, tools/sprites.py, tools/actors.py, tools/rules.py, tools/build_game.py, gemrb/GUIScripts/darksun/DSCharGenRules.py, tests/scenarios/pc_stances.json]
tags: [animation, creatures, party]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-01T23:00:00Z
---

# Give the party characters real Dark Sun sprites

## Goal
Party members are drawn with Dark Sun sprites for every stance they use (walk, stand, ready, attack, damage, die, sleep), not the demo's BG-style human.

**Result (2026-12-02):** the PCs use DS1's 14 race/sex party figures (`OJFF` 300-313, animations 0x6F00-0x6F0D, `actors.pc_figures`, `rules.pc_figure`), set by the pregens (CRE +0x28) and chargen (`races.2da` `ANIM_M`/`ANIM_F`). DS1 has only stand and walk frames, so die and sleep use a synthesized lying frame (`sprites.creature_bam`, also for every NPC creature sprite); ready/attack/damage show the stand frame ([creature-attack-sequence](/tasks/creature-attack-sequence.md)). These 15-frame sprites decode head-down, so `creature_bam` now flips them: this also turns every animated NPC right side up ([sprite-orientation-audit](/tasks/sprite-orientation-audit.md) for the other sprite kinds). The CHMB1 placeholders are gone; the demo's `protagon.cre` (harness party 0) is overridden with the human-male figure. Scenario `pc_stances` checks every PC's animation ID and shoots die/sleep. Notes: [region conversion results](/conversion/region-conversion-results.md).

## Context
- Every PC CRE (pregens DSPG*, DSBASE, from the demo's `protagon.cre`) uses animation 0xC800 = CHMB1, `IE_ANI_CODE_MIRROR`. The demo ships only CHMB1G11 and CHMB1G17; [missing-animation-chmb1](/tasks/missing-animation-chmb1.md) filled every other stance with copies of the stand cycle (`tools/pregens.py` `pc_anim_placeholders`) to stop the log flood. As a result a dead or sleeping PC stands upright and attacks show no swing.
- NPCs already get DS sprites as `IE_ANI_TWO_FILES` rows from `tools/actors.py` / `tools/sprites.py` (0x7000 + n). Find which DS1 sprite files hold the party figures (per race/sex?) and which stances they have.

## Done when
The PCs show DS sprites in the arena; die/sleep look lying down; no `animationfactory` errors in scenario reports; all scenarios pass. The CHMB1 placeholders are gone if nothing uses 0xC800 any more.
