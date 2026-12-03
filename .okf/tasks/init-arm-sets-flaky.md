---
type: task
title: 'Scenario init_arm_sets is flaky under parallel runs'
description: 'init_arm_sets fails "arm bits consumed after the init" in harness --all -j4 (twice on 2026-12-01/02) and passes alone: its fixed 500 ms wait is likely too short under load.'
status: draft
task_state: done
priority: 5
size: S
depends_on: []
touches: [tests/scenarios/init_arm_sets.json]
tags: [testing, harness, flaky]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-02T00:00:00Z
sources:
  - id: init-shared-tail
    resource: /tasks/init-shared-tail.md
    title: 'Init shared tail'
---

# Scenario init_arm_sets is flaky under parallel runs

## Goal
`harness.py --all` (-j4) failed `init_arm_sets` at "arm bits consumed after the init" (`Global("PD1RG28_ARM","GLOBAL",0)`) in two runs during task store-window-ds-slots (once it passed on the automatic rerun, once the rerun failed too); run alone it passes 3/3. The scenario waits a fixed 500 ms before the expect, and the `BitCheck` blocks clear the arm bits a script tick later ([Init shared tail](/tasks/init-shared-tail.md)), so a slow, loaded GemRB can miss it.

## Approach
Replace the fixed wait with a polling expect (if the harness has one; see [Scenario format](/testing/scenario-format.md)) or a longer wait, then run `--all` a few times to confirm.

## Done when
`init_arm_sets` passes in three `harness.py --all` runs in a row without reruns.

## Seen again (task range-party-distance-port, 2026-12-02)
Failed in two `--all` runs (rerun failed too) and 1 of 2 runs alone (`harness.py init_arm_sets`), same expect. That branch adds two `GlobalGT("DSRG...")` reads to handler blocks of D1RG28.baf and nothing to its init or arm blocks, so the fixed 500 ms wait remains the likely cause.

- 2026-12-02 (well-click-dead-zone, build of main a780ad5): failed in `--all -j4`, failed its rerun, and failed run alone (`expects 2/3`, `PD1RG28_ARM` not 0 after the wait). No longer only a parallel-load flake; check whether a recent merge (e.g. dialog-self-move-stalls-actions) changed D1RG28's init.
- 2026-12-02 (harness-record-play): in a fresh worktree build (main at b4c2242) it failed alone too, twice, also with main's unchanged DSHarness.py: not only parallel load.

## Outcome (2026-12-02)
The fixed 500 ms wait is gone: the scenario now polls (`until`, 5 s each) for TK2266 = 1 and TL10 = 1, then for PD1RG28_ARM = 0, before its expects. Waiting on the arms first matters because the earlier `until PD1RG28 = 0` can pass before the init runs, when PD1RG28_ARM is still 0. `init_arm_sets` passed in three `harness.py --all` runs in a row without reruns (7-8 s each). Other scenarios flaked in those runs and passed on rerun: bout_pacing ([bout-pacing-flaky](/tasks/bout-pacing-flaky.md)), arena_opening ([arena-opening-flaky](/tasks/arena-opening-flaky.md)), party_member_vanishes (already [party-member-vanishes-flaky](/tasks/party-member-vanishes-flaky.md)).
After merging main at 0b9407f (which includes dialog-self-move-stalls-actions and harness-record-play, the builds where it failed alone), a fresh build passed `harness.py init_arm_sets` alone 3/3, so those failures were the same short wait.
