---
type: task
title: 'Psionics: Share Strength dropped for want of maintenance ends its target''s half too'
description: 'When the pool cannot pay a kept-up power''s maintenance, DSPsionics removes its effects from the caster only; Share Strength (158, touch) also puts Borrowed Strength on its target, which then lasts until its own duration ends.'
status: draft
task_state: done
verify: [psionics_share_strength_drop, psionics_power_check]
parent: psionics-power-check-maintenance
priority: 7
size: S
depends_on: [/tasks/psionics-power-check-maintenance.md]
touches: [gemrb/GUIScripts/darksun/DSPsionics.py, tests/scenarios/psionics_share_strength_drop.json, .okf/gameplay/psionics.md]
tags: [psionics, rules]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-10T21:30:00Z
---

# Psionics: Share Strength's target half on a drop

**Opened (agent, 2026-12-10):** follow-up of [psionics-power-check-maintenance](/tasks/psionics-power-check-maintenance.md).

## Why
DS1 ends a kept-up power's effects when its maintenance cannot be paid ([psionics](/gameplay/psionics.md) "Using a power" step 5). Every kept-up power is self-target but Share Strength (158), whose target gets Borrowed (+a Str) and caster Lent (−2a). `DSPsionics._maintain` calls `GemRB.RemoveEffects(pc, spl)` on the caster only, so the target keeps its Strength until the SPL's duration (an hour) runs out. The timer does not know the target.

## Do
- Find the target: e.g. walk the area's actors for effects with source DSPS158 whose caster (effect `CasterID`, if GUIScript exposes it) is the PC, or record the target when the cast is seen; then remove its effects there too.

## Done when
A scenario sees the target's Strength return when the caster's pool cannot pay Share Strength's maintenance.

## Result
**Result (agent, 2026-12-12):** done. `DSPsionics._track_shares` records the party member whose Borrowed halves (Str +3, source DSPS158) rose as the target of a kept-up Share Strength (`_given`); `_drop_share` runs `RemoveEffects(target, "DSPS158")` when the caster's maintenance drops it (no target recorded, as after a load: every party member, unless another party member keeps it up). Scenario `psionics_share_strength_drop`: Player2's Str +3 after the cast, back to its old value after the drop. Limits (in psionics.md): a target outside the party, and a target that shares Strength too loses its own Lent half as well.
