---
type: task
title: 'A human dual-classed from gladiator keeps the gladiator (Cermak shows Preserver/Gladiator)'
description: 'DS1''s Cermak is a gladiator 3 dual-classed to preserver 1; the port writes him as a fighter -> preserver dual without the gladiator kit, so his old class reads Fighter and he lacks the gladiator abilities once it is active.'
status: draft
task_state: open
parent: ds1-starting-party-vs-captures
priority: 7
size: S
depends_on: []
touches: [tools/pregens.py, tests/scenarios/ds1_default_party.json, gemrb/GUIScripts/darksun/DSRecord.py]
verify: [ds1_default_party, pregen_gladiator, ui_record_window, pregen_party]
tags: [ds1, chargen, fidelity]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-06T00:00:00Z
---

# Dual-class from gladiator

**Opened (agent, 2026-12-06):** follow-up of [ds1-starting-party-vs-captures](/tasks/ds1-starting-party-vs-captures.md). Capture 016: "Preserver/Gladiator 1/3". `pregens.py` sets the gladiator kit (0x40000) only when `gladiator` is in `class`, not for `dual: ["gladiator", n]`, so party 6's Cermak is a FIGHTER_MAGE dual with kit 0 and MC_WAS_FIGHTER. Check what GemRB does with a kitted dual's old class (BG2 allows kitted fighters to dual: the kit stays and its abilities return when the old class is reactivated), then set the kit and teach CLABGLAD for a gladiator dual; check the kit and the class name the record screen shows.

## Done when
Cermak carries the gladiator kit and his record screen names the old class Gladiator.

**Result (agent, 2026-12-10):** `pregens.py` sets kit 0x40000 for a dual from gladiator too (stat minimums: the gladiator row for the fighter member plus the new class's row; picker line 'fighter' -> 'gladiator'). No CLABGLAD call needed: `CreatePlayer`/join runs `Actor::ApplyKit` -> `ApplyClab2MC`, which skips the kit's clab while `IsKitInactive` (preserver 1 below gladiator 3) and applies it when the old class returns, as BG2. `DSRecord.Classes` names the kit's member by kitlist CLASS, so Cermak's record reads Gladiator 3 / Preserver 1. `ds1_default_party` checks IE_KIT and the record's classes (PASS 14/14; pregen_gladiator, ui_record_window, pregen_party PASS). The capture's new-class-first order is follow-up ds1-dual-class-name-order.

## Finish

### Finish refusal 1 (2026-12-10)

Reason: REFUSED conflict .okf/gameplay/character-rules.md ds1-dual-from-gladiator: merge conflict in .okf/gameplay/character-rules.md: aborted. In the worktree run `git merge main`, resolve, retest, commit, then finish again. Auto-merging .okf/gameplay/character-rules.md CONFLICT (content): Merge conflict in .okf/gameplay/character-rules.md Auto-merging tests/scenarios/ds1_default_party.json Automatic merge failed; fix conflicts and then commit the result.
