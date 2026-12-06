---
type: task
title: 'Drop the empty drmtxt2.2da once GemRB ships the rest-dream null check'
description: 'The port ships an empty gemrb/override/drmtxt2.2da only so Game::RestParty does not crash; once the upstream fix is in the GemRB the port ships, remove it and rerun rest_clock.'
status: draft
task_state: done
priority: 3
size: S
depends_on: [/tasks/ship-merged-upstream-fixes.md]
touches: [gemrb/override/drmtxt2.2da]
tags: [gemrb, upstream, rest]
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
