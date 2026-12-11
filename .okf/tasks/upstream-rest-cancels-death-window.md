---
type: task
title: 'Rest key in the death-screen window cancels the death screen (IWD)'
description: 'MenuWindow.RestPress replaces GUIWORLD.DeathWindow''s pending DeathWindowEnd timed event, so since the all-PCs-dead crash fix (PR #2655, merged) a rest press in those 10 ticks leaves a dead party in a running game with no death screen; find the upstream-acceptable fix and offer it as its own PR.'
status: draft
task_state: done
priority: 5
size: S
parent: upstream-all-pcs-dead-crash
depends_on: []
touches: [.okf/tasks/upstream-rest-cancels-death-window.md, .okf/tasks/upstream-rest-cancels-death-window-submit.md, .okf/project/pitfalls.md]
verify_none: 'GemRB upstream branch only (D:\Downloads\gemrb\gemrb-wt\pr-rest-cancels-death-window); no dsport game, tool or scenario changed'
tags: [gemrb, upstream, claude-only]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-07T19:00:00Z
---

# Rest key in the death-screen window cancels the death screen (IWD)

**Decision (user, 2026-12-07):** fix it through this task as its own PR. The first choice, adding it to the crash PR
before submission, was overtaken: PR #2655 (`pr-upstream-all-pcs-dead-crash`, "Game: refuse saving and resting
without a living leader") had already been merged upstream on 2026-12-07.

## Goal
On stock IWD with current GemRB master (which includes #2655), pressing Rest in the 10 ticks after the last PC dies
still shows the death screen.

## Context
- Found by [upstream-all-pcs-dead-crash-verify-iwd](/tasks/upstream-all-pcs-dead-crash-verify-iwd.md) (Result
  section): on the PR build, `MenuWindow.RestPress()` in that window kept the game running, but the death screen
  never opened (pause 0). `GUIWORLD.DeathWindow` does `SetTimedEvent(DeathWindowEnd, 10)`, and
  `MenuWindow.RestPress` then does `SetTimedEvent(RealRestPress, 2)`, which replaces it: there is one slot
  (gemrb-facts "`GemRB.SetTimedEvent` from inside the timed handler?"). `EveryoneDead` does not call `DeathWindow`
  again.
- Test tool on main: `tools/gemrb_allpcsdead_iwd_test.py <install> <name> iwd restcall` (GOG IWD, new game,
  `CHARBASE` as Player1, stock `Kill(Myself)` outside combat, then `MenuWindow.RestPress()`). The control run
  (`none`) opens the death screen.
- Candidate fixes, to weigh as a maintainer would:
  - `RestPress`, or the hotkey dispatch, ignores input once the death window is pending.
  - The engine re-fires `DeathWindow` while everyone stays dead.
  - `SetTimedEvent` keeps more than one event.

  Check the other hotkeys that call `SetTimedEvent` too. Search the open upstream issues and PRs first.
- Follow "Everything verified for real" in [GemRB upstream MR conventions](/reference/gemrb-upstream-mrs.md):
  before and after on stock IWD, with the same trigger both times.

## Work log (2026-12-10)
- Upstream search: no open issue or PR on the death window or `SetTimedEvent` (only #2655).
- How a real press gets there: the Rest *button* can't fire (DeathWindow hides the GUI and `UpdateScripts`
  disables the views in the same tick; `Button::HandleHotKey` needs `IsReceivingEvents`), but the keymap hotkey
  does: `keymap.2da` `Rest -> MenuWindow.RestPress`, resolved by `GameControl::OnKeyPress`. Stock BG2 Keymap.ini
  binds Rest=Z, IWD2 Z, IWD none (so on IWD only a direct call reaches it).
- First fix (dropped): keep a list of timed events. `/code-review medium` found that repeated Rest presses while
  paused would each rest, IWD2's `DeathWindowPlot` + `DeathWindow` would stack two death windows, and a dead party
  would still rest before the window.
- Fix: `Game::keepTimedEvent`, set after `UpdateScripts` runs `GUIWORLD.DeathWindow`; `SetTimedEvent` ignores new
  events while it is set and an event is pending. Branch `pr-rest-cancels-death-window`
  (`D:\Downloads\gemrb\gemrb-wt\pr-rest-cancels-death-window`), commit `e9d3fb03c` on upstream/master `56871aa4a`,
  signed (`G`), +6 lines.
- Checks: build with `-DUSE_TESTS=ON` ok, unit tests 284 passed / 0 failed; `upstream_check.py lint` 0 findings;
  clang-format 17 on changed lines: 0 replacements. Review: the one `/code-review medium` ran on the first fix;
  its findings led to this one. A second review was not allowed; I read the final diff as a maintainer would.
- Stock IWD could not be run (any build, including the 12/7 `pr-upstream-all-pcs-dead-crash-install` that worked
  then): `override\WorldMap.WMP` is now found in Override instead of chitin.key, names the MOS `WMAP1`, which
  does not exist, and GemRB stops with `[WMPImporter/FATAL]: Worldmap image not found.` The game folder's own
  `GemRB.log` (12/10 05:46) shows the same. A GemRB install was copied into that folder on 12/8 (GUIScripts,
  Override subfolders, GemRB.cfg). The game folder was not touched. Logged in pitfalls.md.
- Verified on stock GOG BG2 instead (no WeiDU.log), the shared `GUIWORLD.DeathWindow` / `MenuWindow.RestPress`
  path, with `D:\Downloads\gemrb\pr-text\rest-cancels-death-window\rest_on_death.py` (wraps
  `tools/gemrb_allpcsdead_iwd_test.py`: new game, CHARBASE as Player1, `Kill(Myself)`; mode `rest` posts the real
  Z key at STATE_DEAD, mode `restondeath` calls RestPress on the GUI tick after DeathWindow returned). `deathand`
  is the death movie DeathWindowEnd plays, so its lookup marks the death window opening:
  - master `56871aa4a`, rest (Z): `KeyMap: RunFunction(MenuWindow::RestPress)`, no `deathand`,
    `alive 3 s after the death, pause 0`.
  - master, restondeath: `RESTDUNG.mve` (the party rests), no `deathand`, `pause 0` 3 s later.
  - master, none: `deathand.mve`.
  - fix `e9d3fb03c` (same source as `6a5a2cf83`, message amended), rest (Z): RestPress ran, then `deathand.mve`, no rest.
  - fix, restondeath: RestPress ran, no `RESTDUNG`, `deathand.mve`.
  - fix, none: `deathand.mve`.
- Texts: `D:\Downloads\gemrb\pr-text\upstream-rest-cancels-death-window.md` (issue + PR). Push: the `-submit` task.

## Work log (2026-12-10, after verifier fail 1)
- IWD cause: the GOG folder's `Override\WorldMap.WMP` (17656 bytes) is not stock. It holds 3 maps whose MOS are
  `WMAP1`-`WMAP3`, and no `WMAP*` resource exists in `CHITIN.KEY` (only `WORLDMAP` wmp + mos) or anywhere in the
  folder. `goggame-galaxyFileList.ini` lists 317 Override files and not this one. The 12/7 runs found `WORLDMAP.wmp`
  in chitin.key, so the file was not read then.
- Workaround, game folder untouched: `D:\Downloads\gemrb\gemrb-build\iwd-stock-override` holds hardlinks to the
  other 502 Override files. `rest_on_death.py` adds `GameOverridePath=` pointing there to the `iwd.cfg`. The runs
  find `WORLDMAP.wmp`/`.mos` in chitin.key again.
- IWD before/after (`rest_on_death.py <install> <name> iwd <mode>`; the marker is `PCSDEAD alive 3 s after the
  death, pause N`, where pause 1 = DeathWindowEnd opened the death window, and SOURCE.txt is the install's commit):
  - master `56871aa4a`: none pause 1; restcall (`RestPress` on the tick the death is seen) pause 0; restondeath
    (`RestPress` on the GUI tick after `DeathWindow` returned) pause 0.
  - fix `e9d3fb03c` (install rebuilt from it afterwards): none, restcall, restondeath all pause 1.
- PR text: an IWD paragraph added after the BG2 results.
- `/code-review medium` on `e9d3fb03c` (its diff against `56871aa4a`) found 4 problems, all fixed in `8a9c02796`:
  1. important: RestPress still ran `RunRestScripts` (BG2 dream talks of living companions) in the delay. Now
     `GemRB_RunRestScripts` returns 1 while `Game::TimedEventKept()`, so RestPress runs no dream and schedules no rest.
  2. important: IWD2's `DeathWindowPlot` (called from `Actor::Die` and two FXOpcodes, not from `UpdateScripts`)
     was not covered. Now `GemRB.SetTimedEvent(func, rounds, keep)` takes an optional `keep`, and all three
     `SetTimedEvent(DeathWindowEnd, 10, 1)` calls (GUIWORLD.py, iwd2/GUIWORLD.py x2) pass it. `UpdateScripts`
     no longer sets the flag.
  3. nit: the flag was never cleared. Now it clears when the kept event runs, and a new `SetTimedEvent` sets it to its own `keep`.
  4. nit: the flag could protect an unrelated pending event. Now only the event scheduled with `keep` is kept.
  The task allows one review, so `8a9c02796` had no second one. Its diff is exactly these four changes.
- Fix `8a9c02796` (amended, signed `G`; branch not pushed, `ls-remote origin` empty), +21/-10 in 5 files. Checks:
  `upstream_check.py lint` 0 findings; clang-format 17.0.6 on changed lines 0 replacements;
  `gemrb_build.py ... --only test` 284 passed, 0 known failures, 0 new. The install was built from the working
  tree before the amend (SOURCE.txt `e9d3fb03c...-dirty`). `git diff` was empty after `add`, so it is the same
  tree as `8a9c02796`.
- Runs on that install: IWD none/restcall/restondeath pause 1, 1, 1 (master: 1, 0, 0, above). BG2 none:
  `deathand.mve`. BG2 rest (real Z key, `KeyMap: RunFunction(MenuWindow::RestPress)`): `deathand.mve`, no `RESTDUNG`.
  BG2 restondeath: `deathand.mve`, no `RESTDUNG` (master runs: work log above).
- IWD2 was not run: `gemrb_allpcsdead_iwd_test.py <install> fix2d-iwd2-none iwd2 none` (plain tool, no wrapper)
  never reaches the death (`key none posted: False`; the log ends in `Failed to find CutSceneID target!`), so
  the `DeathWindowPlot` path is covered by design only. Logged in pitfalls.md.
- PR text and commit message updated for the new design.

Result: fix `8a9c02796` on `pr-rest-cancels-death-window` (keep flag on `GemRB.SetTimedEvent`, used by the death
windows; `RunRestScripts` refuses while it is pending). Verified before/after on stock IWD (`RestPress` call; IWD
has no Rest key) and stock BG2 (real Rest key). The review's 4 findings are fixed. Issue and PR texts updated;
[upstream-rest-cancels-death-window-submit](/tasks/upstream-rest-cancels-death-window-submit.md) (needs-user) points at `8a9c02796`.

## Done when
A signed commit on its own `pr-` branch from current upstream master, verified on stock IWD (rest press, then the
death screen opens; before: it does not), reviewed with `/code-review medium`, and issue and PR drafts in
`D:\Downloads\gemrb\pr-text`. Then a short `-submit` task (needs-user) for the push.

## Verifier

### Verifier fail 1 (2026-12-10)

Reasons: The Done-when requires verification on stock IWD (Rest press, then the death screen opens; before the fix it does not) and a `/code-review medium` of the fix, but the author verified on stock BG2 because the IWD install is broken (`override\WorldMap.WMP` names a missing MOS), and the only review ran on the dropped first fix, not on `e9d3fb03c`. The author must either repair the IWD install (or have the user do it) and rerun the before/after with `tools/gemrb_allpcsdead_iwd_test.py ... iwd` on master and on `e9d3fb03c`, or get the user's written approval to accept BG2 instead and amend the Done-when. The author must also run `/code-review medium` on the final commit, or record the user's approval to skip it.

- check-done-when: fail - `git log --show-signature` shows `e9d3fb03c` signed (G) on `upstream/master` `56871aa4a`, and the pr-text file and `-submit` task exist, but the required stock-IWD before/after was not run (the IWD install's `GemRB.log` shows `[WMPImporter/FATAL]: Worldmap image not found.`) and `/code-review medium` was never run on the final commit, only on the dropped first fix.
- check-scenarios: n/a - the diff touches only `.okf` files and adds or changes no scenarios under tests/scenarios/.
- check-loosened: n/a - `git diff main...HEAD --stat` shows no changes under tests/.
- check-todo-delta: n/a - this is an upstream GemRB engine task, not a translator task.
- check-followups: pass - the only task filed is `upstream-rest-cancels-death-window-submit.md`, the needs-user push step the Done-when itself asks for, so it adds no new scope and takes over no work this task should have finished.

## Round 2 (2026-12-10, user: fix the submit; test on every classic game)
- Review: `/code-review medium` on `8a9c02796` found 1 important issue: other timed events set in the 10 ticks were dropped silently. `Game::SetTimedEvent` now logs a warning when it drops one, and the PR says that those events are dropped (on master they replaced `DeathWindowEnd`). The other findings are minor or already on master and are left out: the inn and `RestParty` script actions can still rest during the delay, `RunRestScripts` returns 1 for two reasons, Z still closes the top window, a handler that sets a new timed event loses it, and `eventTimer` ends at -1.
- Amended commit `49a5a7cd8` (signed, +32/-10 in 5 files): 284 unit tests pass, `upstream_check.py lint` 0 findings.
- Tests on every classic game with `pr-text\rest-cancels-death-window\rest_on_death.py`. It now covers BG1, an IWD2 move from AR1000 to AR1001 with `EndCutSceneMode`, and the IWD2 plot-death modes `plotnone`/`plotrest` (`State:Petrification` on the only PC calls `DeathWindowPlot`). master is `pr-hotkey-callback-identity-before-install` (56871aa4a); the fix is `pr-rest-cancels-death-window-install` (49a5a7cd8). Logs: `build/pcsdeadiwd/final-*`.
  - BG1: with no key, `deathand` plays on both builds. `restondeath` (`RestPress` on the tick after `DeathWindow`): master no death window, fix `deathand`. The tool's real Z press arrives after BG1's death window has already opened, so it shows `deathand` on both builds and proves nothing.
  - BG2: no key: `deathand` on both. Real Z key: master no death window, fix `deathand`. `restondeath`: master rests (`RESTDUNG`) with no death window, fix `deathand`.
  - IWD: no key: pause 1 on both. `restcall` and `restondeath`: master pause 0, fix pause 1.
  - IWD2: no key: pause 1 on both. `restcall`, `restondeath` and the real Z key: master pause 0, fix pause 1. `plotnone`: master pause 0 as well. Whole-party petrification never opens the death window on master: with no PC left, `EveryoneDead()` is true on every tick and `DeathWindow` reschedules every tick. Fix pause 1, with 10 "kept timed event" warnings. `plotrest`: master pause 0, fix pause 1.
  - PST: not affected. `pst/Game.py` sets protagonist mode 0, so `EveryoneDead()` never calls `DeathWindow`.
- PR text: adds "Follows up #2655", the dropped-event sentence, the petrification fix and a table of results per game. Commit message updated the same way.
