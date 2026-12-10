---
type: task
title: 'DS1: why the default party''s PSP maxima differ from the formula'
description: 'Trace in DSUN.EXE why K''Ratchek, Cermak and Cilla start at 52 31 37 PSP when the PC formula gives 47 43 43, and replace the stored offsets with the rule if one exists.'
status: draft
task_state: proposed
parent: ds1-default-party-psp
priority: 7
size: M
touches: [gemrb/GUIScripts/darksun/DSPsionics.py, gemrb/pregens/parties.txt]
tags: [ds1, psionics, research]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-10T00:00:00Z
---

# DS1: default party PSP maxima vs the formula

**Opened (agent, 2026-12-10):** follow-up of [ds1-default-party-psp](/tasks/ds1-default-party-psp.md), which stores the captured maxima 39 52 31 37 as offsets (0 +5 -12 -6) from the port's formula (39 47 43 43). The records hold 27 52 20 30; the stat-only part of the formula gives 27 33 31 31. So K'Ratchek keeps her record (above the formula: the recompute only raises), Cermak's 31 is the stat part with no level part (a dual's first-class level?), and Cilla's 37 fits neither.

**Justification:** a custom or later-levelled party gets the formula, so if DS1's rule differs for duals or multis (the `6868:013F` level pick, the "only at the end of a fight" timing), every such PC's maximum is off, not just the default party's.

## Do
- Read `6868:013F` and `8E77:0162` for a dual-class and a three-class multi; compare with Cermak and Cilla.
- If a rule explains them, put it in `MaxPSP` and drop the offsets that become 0.

## Done when
The rule (or "no rule, the records were edited") is written in psionics.md, and `ds1_default_party` still checks 39 52 31 37.
