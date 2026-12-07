---
type: task
title: 'DS2 REQUEST 38/49 facing: scenario check of translated VIEW_CELL and Face'
description: 'ds2_request_codes covers FADE, SPEECH and SET_ALLEGIANCE through translated scripts; VIEW_CELL (MoveViewPoint) and SET_FIELD 32 (Face) still have no scenario that reads their effect.'
status: draft
task_state: done
forced: 'session.py finish --force by the user, 2026-12-07: verifier passed twice; refused only for the known DS2 D2RG44 load timeouts and a docs merge conflict (resolved: kept both sides of ds2-request-codes.md Scenario)'
priority: 4
size: S
depends_on: []
parent: ds2-request-codes-real-scenario
touches: [tests/scenarios/ds2_request_codes.json, gemrb/GUIScripts/darksun/DSHarness.py]
tags: [testing, ds2, translation]
verify: [ds2_request_codes, ds2_request_facing]
---

# DS2 REQUEST 38/49 facing: scenario check of translated VIEW_CELL and Face

## Goal
Show in a scenario that a translated DS2 script's `MoveViewPoint` (REQUEST 38) moves the view and its `Face(n)` (REQUEST 49 field 32, `actions.ds_facing_ie`) turns the actor.

**Result (2026-12-06):** `ds2_request_codes` checks D2RG3304's translated `MoveViewObject("DS172",0)` (the VIEW_CELL-at-an-object form; D2RG33 has no reachable `MoveViewPoint` without a TODO loop) with a new DSHarness `view` step: off Matthias before (view [3176.2502]), on him after the dialog (read [648.2229] = estimate; the same run without `DSRG172_147` fails it). New `ds2_request_facing` reads D2RG3908's `Face(4)` on DS264 with GemRB's `IsRotation`, added to trigger.ids as 0x40E8.

## Context
- [ds2-request-codes-real-scenario](/tasks/ds2-request-codes-real-scenario.md) moved `ds2_request_codes` to D2RG33's init and the D2RG3304 move trigger (FADE, SPEECH, allegiance). No IE trigger reads the view position or an actor's orientation.
- The harness keeps the view on the party (`SF_CENTERONACTOR`, `recenter`), which may undo a script's `MoveViewPoint` before a probe reads it. `GemRB.GetAreaInfo()` PositionX/Y is the area point under the mouse (the window centre), see `DSHarness.Aim`.
- Candidates: D2RG3C's init ends with `MoveViewPoint([552.744],0)` on some GF187/GF279 paths; `Face(n)` appears in D2RG39, D2RG3908, D2RG3A, DS374/375/475-478 and dialog S2185ED6.

## Approach
- Add a `py` probe for the view centre (GetAreaInfo with the mouse at the centre, recentring off) and, if GUIScript exposes none, a way to read an actor's orientation (or decide one is not worth adding).
- Trigger one translated script that runs each action and assert the effect.

## Done when
- A scenario asserts a translated MoveViewPoint's view move and a translated Face's orientation, or the task records why one cannot be observed.

## Depends on
- None

## Verifier

### Verifier fail 1 (2026-12-06)

Reasons: the verifier passed it, but session.py finish refused: 2_death_give, ds2_journal_end ds2-view-facing-probe: merge refused (nothing merged), the suite gate (finish-suite-gate): new scenario ds2_request_facing has no prove entry (D:\Downloads\gemrb\dsport\.claude\worktrees\ds2-view-facing-probe\build\prove.json): run `tools/harness.py --prove ds2_request_facing` in the worktree (after its build), or, for a scenario of behaviour that already worked, add `"covers_existing": "<reason>"` to it task ds2-view-facing-probe has no `verify: [scenario, ...]` (the scenarios that prove it) and no `verify_none: <reason>` line: add one to its task file and commit

- check-done-when: pass - I ran `harness.py ds2_request_codes`: "PASS expects 15/15", including "expect ok VIEW_CELL: D2RG3304's MoveViewObject("DS172") put the view on Matthias". I ran `harness.py ds2_request_facing`: "PASS expects 6/6", including "expect ok FACING: D2RG3908's Face(4) turned DS264 west (IE orientation 4)". The task allows `MoveViewObject` as the VIEW_CELL-at-an-object form of MoveViewPoint.
- check-scenarios: pass - Player1 walks onto Move9 and Move20, so the translated move triggers fire: `D2RG3304.baf:33` has `MoveViewObject("DS172",0)` and `D2RG3908.baf:29` has `ActionOverride("DS264",Face(4))`. The scenarios never set the view or the facing; `DSRG172_147` only picks the handler's branch. My copy without that setup (`build/v_neg_codes.json`) ended "FAIL expects 14/15" on the final VIEW_CELL check.
- check-loosened: pass - `git diff main...HEAD -- tests/` only adds steps to `ds2_request_codes.json` and adds `ds2_request_facing.json`; no existing expect, wait or timeout was changed or removed.
- check-todo-delta: n/a - This is not a translator change: the branch adds a harness view step, a trigger id (`IsRotation` 0x40E8) in `trigger.ids`/`gen_ids.py`, and scenarios, and touches no `ds1_*`/`ds2_*` translation or script patches.
- check-followups: pass - `git diff main...HEAD --name-status -- .okf/tasks/` lists only the task's own file and `index.md` as changed (M), so the branch files no new tasks.

### Verifier fail 2 (2026-12-06)

Reasons: the verifier passed it, but session.py finish refused:  flaky (passed only on rerun): ds2_death_give ds2-view-facing-probe: merge conflict in .okf/reference/ds2-request-codes.md, .okf/tasks/index.md: aborted. In the worktree run `git merge main`, resolve, retest, commit, then finish again. Auto-merging .okf/engine/gemrb-facts.md Auto-merging .okf/reference/ds2-request-codes.md CONFLICT (content): Merge conflict in .okf/reference/ds2-request-codes.md Auto-merging .okf/tasks/index.md CONFLICT (content): Merge conflict in .okf/tasks/index.md Auto-merging .okf/testing/scenario-format.md Automatic merge failed; fix conflicts and then commit the result.

- check-done-when: pass - I ran `harness.py ds2_request_codes` and it ended "PASS expects 15/15", including "expect ok VIEW_CELL: D2RG3304's MoveViewObject("DS172") put the view on Matthias"; `harness.py ds2_request_facing` ended "PASS expects 6/6", including "expect ok FACING: D2RG3908's Face(4) turned DS264 west (IE orientation 4)"; the task now has `verify: [ds2_request_codes, ds2_request_facing]`, `build/prove.json` has a `ds2_request_facing` entry (base FAIL, head PASS, blob 0caaaf5f, which matches the committed file), and my rerun of `ds2_death_give`, the suite receipt's one FAIL, passed 6/6.
- check-scenarios: pass - Both scenarios trigger the translated move handlers by walking Player1 there with MoveToPoint onto Move9 and Move20 (`work/ds2/merged/baf/D2RG3304.baf:33` `MoveViewObject("DS172",0)` and `D2RG3908.baf:29` `ActionOverride("DS264",Face(4))`); the scenarios never set the view or DS264's facing, and only `DSRG172_147` is set, which picks the handler's branch.
- check-loosened: pass - `git diff main...HEAD -- tests/` only adds steps to `ds2_request_codes.json` and adds the new file `ds2_request_facing.json`; no existing expect, wait or timeout was changed or removed.
- check-todo-delta: n/a - The branch adds a harness view step, the `IsRotation` trigger id 0x40E8 (`trigger.ids` and `gen_ids.py`) and scenarios, and changes no ds1_*/ds2_* translator or script patch.
- check-followups: pass - `git diff main...HEAD --name-status -- .okf/tasks/` lists only `ds2-view-facing-probe.md` and `index.md` as modified, so the branch files no new tasks.

**Question (workers.py):** the verifier sent this task back 2 times. Fix it by hand, rewrite its "Done when", or merge it anyway (`session.py finish --force`, yours alone)?
