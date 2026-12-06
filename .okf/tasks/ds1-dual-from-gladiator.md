---
type: task
title: 'A human dual-classed from gladiator keeps the gladiator (Cermak shows Preserver/Gladiator)'
description: 'DS1''s Cermak is a gladiator 3 dual-classed to preserver 1; the port writes him as a fighter -> preserver dual without the gladiator kit, so his old class reads Fighter and he lacks the gladiator abilities once it is active.'
status: draft
task_state: proposed
parent: ds1-starting-party-vs-captures
priority: 7
size: S
depends_on: []
touches: [tools/pregens.py, tests/scenarios/ds1_default_party.json]
tags: [ds1, chargen, fidelity]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-06T00:00:00Z
---

# Dual-class from gladiator

**Opened (agent, 2026-12-06):** follow-up of [ds1-starting-party-vs-captures](/tasks/ds1-starting-party-vs-captures.md). Capture 016: "Preserver/Gladiator 1/3". `pregens.py` sets the gladiator kit (0x40000) only when `gladiator` is in `class`, not for `dual: ["gladiator", n]`, so party 6's Cermak is a FIGHTER_MAGE dual with kit 0 and MC_WAS_FIGHTER. Check what GemRB does with a kitted dual's old class (BG2 allows kitted fighters to dual: the kit stays and its abilities return when the old class is reactivated), then set the kit and teach CLABGLAD for a gladiator dual; check the kit and the class name the record screen shows.

## Done when
Cermak carries the gladiator kit and his record screen names the old class Gladiator.
