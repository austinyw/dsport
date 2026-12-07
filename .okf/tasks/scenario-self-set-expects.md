---
type: task
title: 'Scenarios whose expect reads back a value the scenario set'
description: 'A scan found 24 scenarios with an expect on a global the scenario itself set to that value; check each and make it test the translated behaviour.'
status: draft
task_state: done
priority: 2
size: M
depends_on: []
touches: [tests/scenarios/skill_dialog_trap.json, tests/scenarios/talker_look.json, tests/scenarios/usewith_creature.json]
tags: [testing, audit]
verify: [skill_dialog_trap, talker_look, usewith_creature]
generated:
  by: claude-code/claude-fable-5-2
  at: 2026-12-04T05:50:00Z
---

# Scenarios whose expect reads back a value the scenario set

**Opened (agent, 2026-12-04):** from [audit-2026-12-04](/tasks/audit-2026-12-04.md).

## Context
Confirmed by reading: `ds2_request_codes` runs raw `do` actions and then expects `Global("DSTREQ","GLOBAL",1)` right after its own `SetGlobal` (its fix is [ds2-request-codes-real-scenario](/tasks/ds2-request-codes-real-scenario.md)). Candidates from the same scan (count of such expects), unchecked: area_init 1, cinematic_screen 1, ds2_fight_over 1, ds2_intr_speech 1, ds2_intro 1, exit_side_effects 2, follow_clone 3, move_trigger 1, pickup_given 1, pickup_pile 1, place_effect 1, set_door 1, skill_dialog_pickpocket 2, skill_dialog_trap 2, skill_lockpick 1, stat_roll_dagger 1, stat_roll_lie 1, talker_look 2, toggle_scenery 1, use_toggle 1, usewith_creature 1, usewith_object 1, zombie_follow 1. Some will be fine (a precondition check, or a value a script must leave alone): say so per scenario.

## Approach
- Per scenario: is the expect a precondition, a "must not change" check, or the only proof? For the last kind, replace it with a check of what the translated script or dialog does (a different variable, an actor state, a journal entry, a log line).
- Also list scenarios where a raw `do` performs the action the translated handler should perform. Split into further tasks if more than about 8 need real rework.

## Done when
Every listed scenario has a one-line verdict in this task, the weak ones are fixed and pass, and each fixed one fails when its handler is removed from the built script (try one by hand per fix and note it).

## Result (agent, 2026-12-06)
**Done:** audited all 24 candidate scenarios: 1 already fixed (`ds2_request_codes`), 20 OK (preconditions, must-not-change checks, round-trip transitions, or engine-unpause/liveness probes), and 3 weak expects fixed (`skill_dialog_trap`, `talker_look`, `usewith_creature`). All 3 pass and each fails when its built handler is removed.

### Per-scenario verdicts (24)
- `ds2_request_codes`: **OK (already fixed)** — fixed by `ds2-request-codes-real-scenario`; drives D2RG33 init + Move9 -> `D2RG3304`, no self-set expects remain.
- `area_init`: **OK (must-not-change)** — `GN013=7` checks init does not repeat while staying; re-entry then proves init resets `GN013=0` and sets `GF005=1`.
- `cinematic_screen`: **OK (engine-unpause probe)** — `do SetGlobal("DSCINE_OK",1)` + `until`/`expect` proves GemRB unpaused and ran queued actions after `Esc` closed `DSCIN300`; steps 0-7 drive D1RG0B's translated `DSCIN200` block.
- `ds2_fight_over`: **OK (round-trip)** — `GN149` starts at 9, rises to 12 when `D2RG4502` clones 3 hulks, then decrements back to 9 via death handler 11.
- `ds2_intr_speech`: **OK (engine-liveness probe)** — `do SetGlobal("DSTINTR",1)` on `Player1` proves `PlaySound(intr35/39)` did not freeze Player1's action queue in `D2RG33`; steps 7-10 prove the translated exit and speech.
- `ds2_intro`: **OK (engine-unpause probe)** — `do SetGlobal("DSINTRO_OK",1)` proves GemRB unpaused after `Esc` closed `D2INTRO`; steps 1-14 prove the translated intro block and stills.
- `exit_side_effects`: **OK (must-not-change)** — `GN012=0` and `GF021=1` verify gated/declined exits leave state alone; accepting then proves `GF021=0`, `GN012=1`, and area change to `D1RG29`.
- `follow_clone`: **OK (transition + must-not-change)** — `FTNEAR` transitions `0 -> 1 -> 0 -> 1 -> 0 -> 1` across 3 jumps via helper `FCLN`, and `OR232=11` verifies the follow block preserves the order.
- `move_trigger`: **OK (precondition)** — `GF391=0` is a before-step precondition; stepping on the bridge proves `GF391=1` twice (trigger + re-arm).
- `pickup_given`: **OK (precondition)** — `GF200=0` is a before-item precondition; giving `DI30113` proves `GF200=1`, `PH30113=1`, `PK30113=0`.
- `pickup_pile`: **OK (precondition)** — `GF490=0` is a before-pickup precondition; looting `DI30012` proves `GF490=1`, `GF488=1`, `PK30012_1=1`, `PK30012=0`.
- `place_effect`: **OK (precondition)** — `TL32=0` is a before-walk precondition; walking into range proves `TL32=1` and `L073F07=1`.
- `set_door`: **OK (round-trip toggle)** — `GF095` flips `0 -> 1` on first lever click and back `1 -> 0` on second click alongside `OpenState("DR2181")` `FALSE -> TRUE -> FALSE`.
- `skill_dialog_pickpocket`: **OK (must-not-change)** — both `GF055=0` checks verify failed/no-thief attempts leave `GF055` unset, paired with `GF055=1` + `DI30032` on success.
- `skill_dialog_trap`: **FIXED** — disarm-success branch previously checked only `L164F02=0` and `AL215=0` (both just reset to 0 in steps 10-11, so both passed even with `G16404F7.dlg` deleted). Added positive expects `TK2028=2`, `TU2028=1`, and `DTG16404F7=5001` (disarm-success XP state `s4`).
- `skill_lockpick`: **OK (must-not-change)** — `GF053=0` verifies failed `G1380362` lockpick leaves the door locked, paired with `GF053=1` + `OpenState("DR2151",TRUE)` on success.
- `stat_roll_dagger`: **OK (round-trip reset + trace)** — `L135F11` transitions `0 -> 1 -> 0` via the dialog itself (not reset by scenario), paired with `DTG1350001=14001`.
- `stat_roll_lie`: **OK (must-not-change)** — `OR197=0` verifies the believed branch did not start combat (while `DTG1510199=5002` and `GF568=1` prove it ran), paired with `OR197=1` on failure.
- `talker_look`: **FIXED** — step 1 expected `TK193=1` that `start.globals` had set while `pre_globals: {"DS_AREA": 1034}` skipped `D1RG22` init. Dropped `TK193: 1` and `DS_AREA: 1034` so `D1RG22` init genuinely registers `TK193=1` (`until TK193=1`, then clear `TL193=0` so Toonuu's in-sight greeting does not preempt `[Look]`).
- `toggle_scenery`: **OK (transition)** — `TQ1635` goes `0 -> 1 -> 0` as `S165249B` requests the toggle and `D1RG06` consumes it (proved by `OpenState("DR1635",FALSE)`).
- `use_toggle`: **OK (transition)** — clicking lever `[3981, 588]` sets `TQ2254=1` and `D1RG1D` consumes it (`TQ2254=0`, `DR2254` toggled, `DR2177` opened).
- `usewith_creature`: **FIXED** — step 1 expected `TW318=1` that `start.globals` had set while `DS_AREA: 1042` skipped `D1RG2A` init (to avoid the arena bout). Removed the bogus self-set `expect TW318=1`; the remaining 5 expects prove the `usewith318` root, `[Talk]` -> `G00503A3`, and `[Use Pot of Water]` -> `S005DEDC` (`GF026=1`, `UW318=0`, pot consumed, empty jug given).
- `usewith_object`: **OK (must-not-change)** — `GF053=0` verifies declining `[Talk]` leaves `DR2151` locked, paired with `GF053=1` + `OpenState("DR2151",TRUE)` on `[Use Slavepen key]`.
- `zombie_follow`: **OK (precondition)** — `FTNEAR=0` is a before-order precondition; `OR266=11` then proves `DS266.baf`'s follow block brings a zombie into range (`FTNEAR=1`).

### Raw `do` audit (scenarios where a `do` drives a step instead of a translated trigger)
- `cinematic_screen`: step 8 uses `do: TextScreen("DSCIN300")` to check the second cinematic still (`DSCIN200` in steps 0-7 is driven by D1RG0B's translated script).
- `toggle_scenery`: step 3 uses `do: StartDialogOverride("S165249B",Player1)` and step 11 uses `do: SetGlobal("TQ1635","GLOBAL",1)` to test the second toggle.
- `zombie_follow`: step 7 uses `do: SetGlobal("OR266","GLOBAL",11)` to issue the FOLLOW order directly.

### Handler-removal negative checks (hand-verified on built game, files restored afterward)
- `talker_look` without `D1RG22.bcs`: **FAIL** (expects 1/3, `UNTIL timeout: Global("TK193","GLOBAL",1)`, `expect FAIL D1RG22 init registered LOOK handler of 193`, `[Look]` reply unavailable).
- `usewith_creature` without `DS318.bcs`: **FAIL** (expects 1/5, `S005DEDC` dialog never started, `GF026=1` / `UW318=0` / item swap all failed).
- `skill_dialog_trap` without `G16404F7.dlg`: **FAIL** (expects 2/7, dialog never started, and all 3 new positive disarm-success expects `TK2028=2`, `TU2028=1`, `DTG16404F7=5001` failed; the old `L164F02=0` / `AL215=0` expects were the 2 that still passed without the dialog).
