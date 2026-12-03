---
type: task
title: 'DS2 build: GemRB crashes when a party member dies'
description: 'In the DS2 game a party member''s death crashes GemRB (exit 0xC0000005) about a second later; ds2_allegiance fails on it whenever the drakes kill a PC before Player1 is hurt.'
status: draft
task_state: open
priority: 4
size: M
depends_on: []
touches: [tools/sprites.py, tools/actors.py]
tags: [ds2, crash]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-03T00:00:00Z
---

# DS2 build: GemRB crashes when a party member dies

**Opened (agent, 2026-12-03):** found in [ds2-creature-animation](/tasks/ds2-creature-animation.md).

A probe scenario on a fresh DS2 new game (D2RG32) ran `Kill(Player2)` as Player1: the harness logged `death Terrannus`, `[Movable/WARN]: Stance overridden by death`, then GemRB exited with 3221225477 (access violation) within a second; no done event. `ds2_allegiance` fails the same way (twice in a row, 2026-12-03): the Fire Drake 547 kills Zontorra and Terrannus while its `until HPPercentLT(Player1,100)` waits, and GemRB crashes after the second death. The drake and the PCs are not animated by ds2-creature-animation's change (the drake's BMP has no walking SCMD; the PCs' DPCnn files come from `pc_figures`, unchanged), so this predates it; it may date from [ds2-party-figures](/tasks/ds2-party-figures.md) (DS2 PCs on DS2's own TYPE 21 figures) or from DS2's death handling (log: missing `death.2da`, `BLOODM.bam`).

Probe scenario (put it in `tests/scenarios/` to reuse):
```json
{"name": "ds2_pc_death", "game": "ds2", "timeout": 40, "steps": [
  {"wait": 500}, {"do": "Kill(Player2)", "who": 1}, {"wait": 4000},
  {"expect": "Dead(Player2)", "label": "Player2 died"}, {"wait": 2000}]}
```

## Do
- Find the crash: run the probe under a debugger build of GemRB, or swap Player2's animation for a DS1 DPC figure / a static one to see whether the DS2 DPC BAMs (die cycles 36+ and get-up 63+, `sprites.creature_bam`) cause it.
- Check whether a DS1 PC death crashes too (DS1 combat scenarios).
- Make `ds2_allegiance` independent of who the drake hits first.

## Done when
The probe scenario passes (Player2 dead, GemRB still running) and `harness.py --all --ds2` passes.
