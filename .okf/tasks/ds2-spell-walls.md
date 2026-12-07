---
type: task
title: 'DS2 spells: port the walls, chain and cloud shapes'
description: 'Wall of Fog, Prismatic Wall, Blade Barrier, Firestorm hit one target or nothing; Chain Lightning does not chain; Incendiary Cloud is one burst.'
status: draft
task_state: done
parent: ds2-spell-effects
priority: 6
size: L
depends_on: [/tasks/ds2-spell-effects.md]
touches: [tools/spells.py]
tags: [ds2]
verify_none: 'build-time spell tables only; spells.py --selftest checks the DS2 wall, cone and lasting-area shapes against the catalogue and the written PROs. No scenario casts these DS2 spells (spell_area_* are DS1 only).'
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-05T00:00:00Z
---

# DS2 spells: port the walls, chain and cloud shapes

**Opened (agent, 2026-12-05):** follow-up of [ds2-spell-effects](/tasks/ds2-spell-effects.md).

## Goal
DS2's wall, chain and cloud spells act on the area DS2 gives them, not on one target.

## Context
- `tools/spells.py` `DS2_SPELLS`: Wall of Fog 12 has no effect (roster book only; it blocks sight), Prismatic Wall 101 petrifies one target, Blade Barrier 209 and Firestorm 223 damage one target, Chain Lightning 70 hits one target, Incendiary Cloud 94 is one 1d4 burst instead of a 5d2-round cloud.
- DS1's fields (a non-burst template becomes a field, dsun-exe-reference.md "Fields") are the model; the IE way is a lasting area (opcode 98-style or a PRO with a trigger and several explosions), see how GemRB handles `Cloudkill`-style PROs.

## Done when
Each of these six spells acts on its DS2 area (or the shape GemRB can do, written down in creature-spell-sets.md), checked by `spells.py --selftest`.

## Outcome (agent, 2026-12-06)
Result: `DS2_AREA` gives Prismatic Wall 101, Blade Barrier 209 and Firestorm 223 a GemRB wall (`PEF_WALL` box across the caster's facing, one cell thick, the record's area long), Chain Lightning 70 a cone of 40/level (DS2 target 6), and `DS2_LASTING` makes Incendiary Cloud (7 explosions a round apart), Prismatic Wall (10L rounds) and Blade Barrier (3L rounds) re-hit once a round; Wall of Fog stays effect-less (GemRB has no sight-blocking area). `spells.py --selftest` checks shapes, sizes and rounds against the catalogue and five PROs' fields: ok (36 DS1, 57 DS2). Written down in creature-spell-sets.md "DS2 walls, chain and cloud". Follow-ups (proposed): [ds2-area-template-trace](/tasks/ds2-area-template-trace.md), [ds2-wall-of-fog](/tasks/ds2-wall-of-fog.md).

## Verifier

### Verifier fail 1 (2026-12-06)

Reasons: the verifier passed it, but session.py finish refused: ds2-spell-walls: ds1: flaky (passed only on rerun): bout_pacing ds2-spell-walls: merge refused (nothing merged), the suite gate (finish-suite-gate): task ds2-spell-walls has no `verify: [scenario, ...]` (the scenarios that prove it) and no `verify_none: <reason>` line: add one to its task file and commit

- check-done-when: pass - `spells.py --selftest` prints `selftest: ok (36 DS1, 57 DS2 spells)` (rc 0) and checks Chain Lightning, Incendiary Cloud, Prismatic Wall, Blade Barrier and Firestorm against the catalogue; the files written to `build/verify_ovr` match (DSPW1013 trigger/explosion 48/1443, delay 90, count 30; DSPB0941 count 7; DSPW2234 one pass); Wall of Fog's lack of an effect is written down in creature-spell-sets.md, which the done-when allows.
- check-scenarios: n/a - `git diff main...HEAD --stat -- tests/` shows no changed files, so the branch adds or changes no scenario.
- check-loosened: n/a - `git diff main...HEAD -- tests/` is empty, so no expect, wait or timeout changed.
- check-todo-delta: n/a - the change is to the spell generator `tools/spells.py`, not a ds1_/ds2_ script translator or a script patch.
- check-followups: pass - ds2-area-template-trace (reading DS2.EXE's own template rows) and ds2-wall-of-fog (making fog block sight in both games, or writing down why not) are new scope beyond this task's done-when, which allowed and recorded the DS1-based guesses and the effect-less Wall of Fog.

**Fix (agent, 2026-12-06):** added the `verify_none` line the suite gate asked for; reran `harness.py --all` and `--all --ds2` on the final commit (bout_pacing was flaky in the gate's run, unrelated to spells.py).
