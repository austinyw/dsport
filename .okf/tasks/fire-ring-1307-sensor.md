---
type: task
title: 'D1RG1A fire ring (object 1307): its sight trigger has no sensor host, so the refugees never appear'
description: 'GPL 28@0x051c arms a CREATE_INLOS_TRIGGER on the fire ring (object 1307) that spawns Ylakez and Ketzia (DS208/DS209, dialog G0330001) or DS212; DS1307.baf is built, but D1RG1A has no sensor actor carrying it, so the spawn never runs.'
status: draft
task_state: done
parent: money-computed-real-paths
priority: 4
size: S
touches: [tools/translate/bafbuild.py, tests/scenarios]
verify: [fire_ring_refugees]
tags: [translation, ds1, triggers]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-11T00:00:00Z
---

# Fire ring 1307: sight trigger without a host

**Found (agent, 2026-12-11)** while looking for a real path to `AWARD(32766, gnum[16])` in [money-computed-real-paths](/tasks/money-computed-real-paths.md).

## What happens
- `work/ds1/src/baf/DS1307.baf` holds the INLOS handler of object 1307 (GPL 28@0x051c, region 1A): with `TL1307 = 1`, Player1 in sight within range 60 and `GF138 = 0` it creates `D1C00208`/`D1C00209` (the refugees, dialogs G0330001/G0330059); with `GF138 != 0` it creates `D1C00212` (G0360001).
- `work/ds1/src/areas/D1RG1A.yaml` has only `Sensor1356` (`D1RG1A04`) as a sensor host; object 1307 is placed only as the rest info point `Obj1307_0` (`bafbuild.rest_ring_block`, script `D1RG1A06`). No actor carries `DS1307`.
- Checked in the game (harness, `D1RG1A` at [3688, 600] with `TL1307 = 1`, `GF138 = 0`): `Exists("DS1307")` is false and `Exists("DS208")` never turns true within 15 s.

## Why it matters
The refugees' whole dialog (G0330001/G0330059, region 1A: begging, giving gold, the xp award) and the DS212 variant (G0360001) are unreachable.

## Approach
Find why `bafbuild.object_points` / `write_sensor_cre` skip 1307 (probably the rest-ring special case replaces the placement), give it a sensor host as for other placed objects, and add a scenario: arm TL1307, stand near the ring, see DS208 spawn and talk.

## Done when
DS208 spawns at the D1RG1A fire ring in a scenario through the real trigger, and `harness.py --all` passes.

**Result (2026-12-12):** done. Object 1307 is a created creature in D1RG09/D1RG0A (`CreateCreature("D1C01307")`), so its region-1A INLOS handler was hosted on a `DS1307` actor that never exists in 1A. New `bafbuild.scenery_sight`: a sight/attack handler of an object that is no ARE actor anywhere but sits in its region's etab gets a sensor host there (and the CLONE redo pass keeps it). Generated output vs main: only D1RG1A06/07.baf, D1RG1A.yaml (Sensor1307 at [3636, 489]) and the gone DS1307.baf change. Scenario `fire_ring_refugees` (proved: main's game FAIL 2/6, this build PASS 6/6): DS208/DS209 spawn, TL1307 -> 0, GF164 = 1, dialog G0330001 opens. Doc: .okf/translation/object-triggers.md (sensor hosts). DS1 TODO sites (`todo_summary.py --main` vs this branch): 1219 → 1219, delta 0.

## Verifier

### Verifier fail 1 (2026-12-12)

Reasons: The task changes `tools/translate/bafbuild.py`, so its Result line must give the DS1 TODO-site totals before and after (`tools/todo_summary.py` with `--main` vs without: 1219 → 1219, delta 0); add that to the Result line of `.okf/tasks/fire-ring-1307-sensor.md`. Nothing else needs to change.

- check-done-when: pass - `harness.py --prove fire_ring_refugees` gave "main's game FAIL 2/6, this build PASS 6/6" (DS208 spawns through Sensor1307's INLOS), and `harness.py --all` ended "249/249 passed in 1313s", with `scroll_spell_summons` flaky (passed on rerun).
- check-scenarios: pass - `fire_ring_refugees` moves the party next to the ring and waits for the translated sensor script (D1RG1A06) to fire by itself, then checks state only that script changes (DS208/DS209 exist, TL1307 goes 1→0, GF164 goes 0→1) and that dialog G0330001 opens.
- check-loosened: pass - `git diff main...HEAD -- tests/` only adds `tests/scenarios/fire_ring_refugees.json`; no existing expect, wait or timeout changed.
- check-todo-delta: fail - the task touches `tools/translate/bafbuild.py`, but its Result line records no TODO-site totals; `todo_summary.py` gives 1219 on this branch and 1219 on main's build, so the delta is 0 but not recorded.
- check-followups: pass - the only `.okf/tasks/` file the branch changes is `fire-ring-1307-sensor.md` itself; it files no new tasks.

### Verifier fail 2 (2026-12-12)

Reasons: The "harness.py --all passes" part of Done when is unproven: my full run ended EXIT 1 with no summary after 219 passes and one failure, `healer_party_hurt` (druid dialog G0120064 did not offer reply L012S00, build/harness/runs/20261212-195334-healer_party_hurt/report.txt), and my rerun was blocked because `work/workers.stop` exists; once workers may run again, rerun `harness.py --prove healer_party_hurt` and `harness.py --all` on this branch: if `healer_party_hurt` also fails on main or passes on rerun, nothing in the task needs to change, but if it fails only on this branch, the `bafbuild.py` change (`scenery_sight` / host selection in `translate_inits`) has to be checked for an effect on DS2 output.

- check-done-when: fail - my build passed and `harness.py --prove fire_ring_refugees` gave "main's game FAIL 2/6, this build PASS 6/6", but my `harness.py --all` (build/v2_all.log) ended `EXIT 1` with no summary after 219 passes and one FAIL (`healer_party_hurt`, step 10 "reply not available", want L012S00), and the `workers.stop` hook blocked my rerun.
- check-scenarios: pass - `fire_ring_refugees` moves the party next to the ring and waits for the translated sensor script D1RG1A06 (built from GPL 28@0x051c, `TL1307` guard) to fire by itself, then checks DS208/DS209, TL1307 1→0 and GF164 0→1, which only that script changes (the scenario sets TL1307 = 1 and GF164 = 0), and opens dialog G0330001.
- check-loosened: pass - `git diff main...HEAD -- tests/` only adds `tests/scenarios/fire_ring_refugees.json`; no existing expect, wait or timeout changed.
- check-todo-delta: pass - `todo_summary.py --main` gives "ds1: 1219 untranslated GPL sites" and so does this branch, delta 0, and the Result line now records "1219 → 1219, delta 0".
- check-followups: pass - the only `.okf/tasks/` file the branch changes is `fire-ring-1307-sensor.md` itself, so it files no new tasks.

**Question (workers.py):** the verifier sent this task back 2 times. Fix it by hand, rewrite its "Done when", or merge it anyway (`session.py finish --force`, yours alone)?

**Resolved (2026-12-17, the user asked for the checks to be rerun):** after merging main, `harness.py --prove fire_ring_refugees` OK (main FAIL, this build PASS 6/6), the DS1 and DS2 gates passed with the finish precheck, `healer_party_hurt` PASS, and `harness.py --all` ended "273/273 passed in 1430s" with `talker_look` flaky (passed on rerun). So verifier fail 2 does not recur. DS1 TODO sites on the merged base: 951 -> 951, delta 0.
