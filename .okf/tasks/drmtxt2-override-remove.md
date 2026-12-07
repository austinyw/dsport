---
type: task
title: 'Drop the empty drmtxt2.2da once GemRB ships the rest-dream null check'
description: 'The port ships an empty gemrb/override/drmtxt2.2da only so Game::RestParty does not crash; once the upstream fix is in the GemRB the port ships, remove it and rerun rest_clock.'
status: draft
task_state: done
forced: 'session.py finish --force by the user, 2026-12-07: verifier passed; the only suite failures are the known DS2 D2RG44 load timeouts (ds2-temple-creature-script-size, ds2-d2rg44-load-hang)'
priority: 3
size: S
depends_on: [/tasks/ship-merged-upstream-fixes.md]
touches: [gemrb/override/drmtxt2.2da]
tags: [gemrb, upstream, rest]
verify: [rest_clock]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-01T12:00:00Z
---

# Drop the empty drmtxt2.2da once GemRB ships the rest-dream null check

## Goal
The port carries no placeholder table that only works around an engine crash.

## Context
- [drmtxt2-upstream-mr](/tasks/drmtxt2-upstream-mr.md) staged the fix (`Game::RestParty` checks the `drmtxt2` stream for null and frees it) on `pr-drmtxt2-upstream-mr` for the user to submit.
- The workaround came from [rest-advances-ds-clock](/tasks/rest-advances-ds-clock.md).

## Approach
- Wait until the fix is merged upstream and the GemRB build the port ships contains it (or the port backports it into its own build).
- Delete `gemrb/override/drmtxt2.2da`, rebuild the game, rerun the `rest_clock` scenario and the rest button.

## Done when
`drmtxt2.2da` is gone from the override and resting (script `RestParty()` and the rest button) still works.

## Depends on
- [drmtxt2-upstream-mr](/tasks/drmtxt2-upstream-mr.md)
## Status (2026-12-04, blocked)
- Checked: no drmtxt2 PR on gemrb/gemrb (`gh pr list --author austinyw`), `pr-drmtxt2-upstream-mr` is not on `austinyw/gemrb` (`git ls-remote` empty), and [drmtxt2-upstream-mr-submit](/tasks/drmtxt2-upstream-mr-submit.md) is `needs-user`.
- The GemRB the port ships (`D:\Downloads\gemrb\gemrb-wt\ship`, head b774c087d) still has the unchecked `GetResourceStream("drmtxt2", ...)->Size()` at `gemrb/core/Game.cpp:1990`, so deleting the override now brings the rest crash back.
- Nothing changed in the port.

## Open questions (user)
1. Wait for the upstream merge (push `pr-drmtxt2-upstream-mr` and open the PR, see the submit task), or cherry-pick `04fe2d2df` onto `ship` and rebuild the shipped GemRB now?
2. When either is done, set this task `open` again; the work is then: delete `gemrb/override/drmtxt2.2da`, rebuild, run `rest_clock` and the rest button.

Note (2026-12-05): #2612 is merged into GemRB master (`3b01ed660`); still waits for a GemRB release the port ships.

**Reopened (user, 2026-12-05):** no longer waits for a GemRB release. Players will run a release new enough to have the fix (the port may require it), so drop the workaround once [ship-merged-upstream-fixes](/tasks/ship-merged-upstream-fixes.md) has put the fix on `ship-install`, and validate there.

## Outcome (2026-12-06)
- `ship-install` (`ship` = `db591ffa3`, #2612 cherry-picked; `gemrb_core.dll` built 2026-12-05 22:50, after that commit) has the null check at `core/Game.cpp:1759-1762`.
- Deleted `gemrb/override/drmtxt2.2da`; rebuilt DS1 and DS2 (`find build -iname 'drmtxt2*'` empty; the only `drmtxt2.2da` under `ship-install` are in other game types' overrides: how, iwd, iwd2, pst).
- `rest_clock` passes: both `RestParty()` (dream 0) and the rest-button rest (dream 2) run without a crash, all 6 expects ok. Its `about`, the reference's Rest fact and the gemrb-facts entry now say the workaround is gone.
- Suite on the final commit: DS1 136/136 (receipt-ds1). DS2 18/20 three times (-j4, -j2, -j2): `ds2_death_give` and `ds2_journal_end` stall entering D2RG44 past their scenario timeouts. Not this change: the same stall hits main's checkout (which still has drmtxt2.2da) and two other worktrees since about 02:35, while 8-16 `gemrb.exe` from other workers run, and it repeats here with the empty `drmtxt2.2da` put back into `build/ds2/override`. Filed [ds2-d2rg44-load-timeout](/tasks/ds2-d2rg44-load-timeout.md) (suite-fix). Verifier: rerun `harness.py --all --ds2` when the machine is quieter.

## Verifier

### Verifier fail 1 (2026-12-06)

Reasons: the verifier passed it, but session.py finish refused: drmtxt2-override-remove: ds2: accepted failures (they fail in main's baseline too): ds2_death_give, ds2_journal_end drmtxt2-override-remove: ds2: flaky (passed only on rerun): ds2_allegiance drmtxt2-override-remove: merge refused (nothing merged), the suite gate (finish-suite-gate): task drmtxt2-override-remove has no `verify: [scenario, ...]` (the scenarios that prove it) and no `verify_none: <reason>` line: add one to its task file and commit

- check-done-when: pass - `git ls-files gemrb/override | grep -i drm` is empty and `find build -iname 'drmtxt2*'` is empty after fresh `build_game.py` and `build_ds2.py` runs (both exit 0), the ship tree (`db591ffa3`, built after that commit) has the null check at `core/Game.cpp:1760-1762`, and `harness.py rest_clock` gave "PASS expects 6/6", including after `RestParty()` and after "a rest from the rest button (dream 2) does not crash".
- check-scenarios: n/a - the only scenario change is the `about` text of `rest_clock.json` (`git diff main...HEAD -- tests/`), no step or expect was added or changed, and that scenario still runs `RestParty()` plus `GemRB.RestParty(0,2,0)`, the call `GUICommonWindows.py:705` makes for the rest button with the same dream 2.
- check-loosened: pass - `git diff main...HEAD -- tests/` changes only the `about` string of `rest_clock.json`, and no expect, wait or timeout changed.
- check-todo-delta: n/a - this task deletes a data override and is not translator work.
- check-followups: pass - the filed `ds2-d2rg44-load-timeout` covers DS2 timeouts while D2RG44 loads on a busy machine, which is not in this task's "Done when", and my suite (18/20, -j2, 16 `gemrb.exe` running) repeats that stall: `ds2_death_give` ends at 282s after `Found 'DS429.bcs'` with 0 `drmtxt2` lookups in run.log, `ds2_journal_end` passes 8/8 expects and then times out at 402s, and the only reader of `drmtxt2` in the ship source is `HasTextDreams()` inside RestParty's dream branch.

### Verifier fail 2 (2026-12-06)

Reasons: the verifier passed it, but session.py finish refused: s2: failing and not failing in main's baseline: ds2_death_give, ds2_journal_end; this branch has not merged main, which changed 23 build input/test file(s) since it forked (gemrb/GUIScripts/darksun/DSCharGenScreens.py, gemrb/GUIScripts/darksun/DSDialogUI.py, gemrb/GUIScripts/darksun/DSHarness.py, gemrb/GUIScripts/darksun/DSStore.py, gemrb/baf_ds2/DSCOMBAT.baf, ...), so main may have fixed them: run `git merge main` in the worktree, rebuild, then run `& "D:\Downloads\gemrb\dsport\.venv\Scripts\python.exe" tools/harness.py --all --ds2` in the worktree (after its build), commit, then finish again

- check-done-when: pass - `git ls-files gemrb/override | grep -i drm` is empty, fresh `build_game.py` and `build_ds2.py` runs both exited 0 with `find build -iname 'drmtxt2*'` empty, the shipped `gemrb_core.dll` was built at 22:50, after the 22:24 commit `db591ffa3`, which has the null check in `HasTextDreams()` (`core/Game.cpp:1759-1763`), and my `harness.py rest_clock` run gave "PASS expects 6/6" including "a rest from the rest button (dream 2) does not crash" (run log has no crash lines).
- check-scenarios: n/a - `git diff main...HEAD -- tests/` changes only the `about` string of `rest_clock.json`, which still runs the translated `RestParty()` and `GemRB.RestParty(0, 2, 0)`, the same dream 2 the rest button passes at `GUICommonWindows.py:705`.
- check-loosened: pass - the only change under `tests/` is the `about` text of `rest_clock.json`; no expect, wait or timeout changed.
- check-todo-delta: n/a - the task deletes a data override and is not translator work.
- check-followups: pass - the filed `ds2-d2rg44-load-timeout` (suite-fix) covers DS2 scenarios that time out while D2RG44 loads on a busy machine, which is not part of this task's "Done when".

**Question (workers.py):** the verifier sent this task back 2 times. Fix it by hand, rewrite its "Done when", or merge it anyway (`session.py finish --force`, yours alone)?
