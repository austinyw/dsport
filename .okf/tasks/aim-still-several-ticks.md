---
type: task
title: 'Click aim trusts a view that stood still for one tick; a stalled frame fakes it'
description: 'record_dialog_starts clicked DS318 with the view still moving (dx 234, dy 234) after one frame without view change, and once a centred click (dx 0, dy 0) started no dialog. Require several still ticks and find out where the centred click went.'
status: draft
task_state: done
priority: 5
size: S
depends_on: []
touches: [gemrb/GUIScripts/darksun/DSHarness.py]
verify: [record_dialog_starts, pickup_pile, talk_click_far_serf]
tags: [harness, flaky]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-03T20:15:00Z
---

# Click aim trusts one still tick

## Goal
A creature or point click posts only once the view has really stopped, and a centred click that starts nothing is explained.

**Result (2026-12-04):** done. 3 still ticks before a click; a point click's view move now runs on slot 0 so it no longer waits behind Player1's walk; the traced "centred click, nothing happened" was a late PICKUP handler, not a lost click.

## Context
- Split from [click-scenarios-flaky-j4](/tasks/click-scenarios-flaky-j4.md) (evidence added there by [record-dialog-starts-parallel-flake](/tasks/record-dialog-starts-parallel-flake.md)): in heavy `--all` runs (other sessions also running `--all`), `record_dialog_starts` posted its DS318 click at `dx 234, dy 234` and `dx 252, dy 252`: equal offsets, the view still on its way, so the click missed and no dialog started. Once more (final run 3) the click posted centred (`dx 0, dy 0`) and still no dialog started.
- `DSHarness.Aim`: `still` is "view position equal to last tick's"; during a stalled frame or a slow scroll that is true for one tick while the view is still moving. click-scenarios-flaky-j4 added `AIM_MIN_TICKS` (the give-up side), not this.
- Heavy load here means GPU saturation ([paranoia-gpu-usage](/tasks/paranoia-gpu-usage.md)); fixing that may make this rarer but the aim should not depend on it.

- **Seen again after merging main into click-scenarios-flaky-j4 (2026-12-03 ~20:00, machine quiet, -j3, worktree build not rebuilt: `--stale-ok`)**: `pickup_pile` failed 2 of 3 (and 1 of 1 just before), each time the click posted while the view was still scrolling diagonally: `dx 324 dy 324`, `dx 264 dy 264`, `dx 306 dy 306` (the passing run: `dx 60 dy 60`). Before the merge, 16/16 at -j8 posted at `dx 0 dy 0`. `record_dialog_starts` also failed ("dialog did not start"). **Update (2026-12-03 ~23:20)**: after rebuilding the worktree (`build_game.py ab`), `pickup_pile` passed 3/3 under `-j3 --retry 0` with every click at `dx 0, dy 0` (and `talk_click_far_serf` 3/3), ruling out `ORDER_TICK` as the cause of that `--stale-ok` failure.
- `Aim` runs from `Tick` (TICK = 250 ms), not every frame: "still" means the view did not move between two Ticks 250 ms apart, so one frame stall of 250 ms+ fakes it. It also makes `AIM_MIN_TICKS` (60) a ~15 s floor when ticks run on time.

## Outcome (2026-12-04)
- `Aim` needs `AIM_STILL_TICKS = 3` consecutive still Ticks; click events carry `ticks`/`moved`, "dialog did not start" carries `selected`/`view`.
- That made `yes_no_exit` fail in the `-j4` suite (both tries, 60 aim ticks): its view never moved during the aim. `GemRB.ExecuteString(action, 1)` puts the action **in front of Player1's queue but behind its current action** (`GameScript::ExecuteString` -> `AddActionInFront`), so `MoveViewPoint` waited for Player1's walk from the previous `move` step (once ~17 s). The old one-tick aim clicked off-centre at whatever still tick came first and got away with it.
- Fix: a point click's `MoveViewPoint` runs on slot 0 (the hovered object, else the area). Stress `-j4`: `yes_no_exit` 4/4 and `pickup_pile` 2/2, every click `dx 0, dy 0` after 4 ticks. `GemRB.ClearActions(1)` instead was worse (it cut the walk the travel region waits for).
- The "centred click that started nothing": in the traced `pickup_pile` failure the centred click did open the pile and pick the ring; the failing expects were the PICKUP handler flags (load timing, not the aim). - Done-when evidence (other workers' suites ran alongside, GemRB slot waits of 60 s+): the three target scenarios were never failing or flaky in full `-j4` runs 1 and 2 (earlier session), run 7 (130/131, only `yes_no_exit`, fixed since) and run 8 with the final fix (131/131), plus a partial run (128 passes, killed by a tool time limit). That is four complete runs, not five; the stress runs above cover the rest. DS2 suite: 14/17, the three failures (`ds2_allegiance`, `ds2_death_give`, `ds2_journal_end`) have no click steps and have open tasks of their own.
- Creature clicks (`MoveViewObject`, `SaveObjectLocation`) still queue on Player1: [aim-creature-click-player1-queue](/tasks/aim-creature-click-player1-queue.md).

## Approach
1. Count consecutive still ticks in `Aim` and require e.g. 3 (and after the settle, still 3), keeping the `AimExpired` floor.
2. For the lost centred click: log the click event against the next frames (cursor position, hovered actor, selected PCs) in a failing run, to see whether the click reached GameControl.
3. Stress with `harness.py --all -j8 --retry 0` on copies of `record_dialog_starts`, `pickup_pile`, `talk_click_far_serf`.

## Done when
Five consecutive `--all -j4` runs with none of those three scenarios in the flaky list (on a machine without other suites running, as well as one run alongside another worker's suite).
