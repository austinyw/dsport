---
type: task
title: 'Rest key in the death-screen window cancels the death screen (IWD)'
description: 'MenuWindow.RestPress replaces GUIWORLD.DeathWindow''s pending DeathWindowEnd timed event, so since the all-PCs-dead crash fix (PR #2655, merged) a rest press in those 10 ticks leaves a dead party in a running game with no death screen; find the upstream-acceptable fix and offer it as its own PR.'
status: draft
task_state: in-progress
priority: 5
size: S
parent: upstream-all-pcs-dead-crash
depends_on: []
touches: [.okf/tasks/upstream-rest-cancels-death-window.md]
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
- Fix chosen: the engine keeps every pending timed event (`Game::timedEvents`, `Game::RunTimedEvents`), the
  third candidate. It covers every pair of `SetTimedEvent` callers (rest, death, CharGenEnd `postSetup`, IWD2
  GUIREC, party formation), all games (BG mode 1 too: Player1 dead, rest press), and handlers that schedule from
  inside the handler. A RestPress guard would cover only one key, and the engine has no clean "death pending" state.
  Branch `pr-rest-cancels-death-window` (`D:\Downloads\gemrb\gemrb-wt\pr-rest-cancels-death-window`), commit
  `89d7fa23c` on upstream/master `56871aa4a`, signed (`G`).
- Checks: build with `-DUSE_TESTS=ON` ok, unit tests 284 passed / 0 failed; `upstream_check.py lint` 0 findings;
  clang-format 17 on changed lines: 0 replacements.
- Stock IWD could not be run (any build, including the 12/7 `pr-upstream-all-pcs-dead-crash-install` that worked
  then): `override\WorldMap.WMP` is now found in Override instead of chitin.key, names the MOS `WMAP1`, which
  does not exist, and GemRB stops with `[WMPImporter/FATAL]: Worldmap image not found.` The game folder's own
  `GemRB.log` (12/10 05:46) shows the same. A GemRB install was copied into that folder on 12/8 (GUIScripts,
  Override subfolders, GemRB.cfg). The game folder was not touched. Logged in pitfalls.md.
- Verified on stock GOG BG2 instead (no WeiDU.log), the shared `GUIWORLD.DeathWindow` / `MenuWindow.RestPress`
  path, with `D:\Downloads\gemrb\pr-text\rest-cancels-death-window\rest_on_death.py` (wraps
  `tools/gemrb_allpcsdead_iwd_test.py`: new game, CHARBASE as Player1, `Kill(Myself)`, RestPress called right after
  the engine runs `GUIWORLD.DeathWindow`):
  - master `56871aa4a`, restondeath: `RESTDUNG.mve` (rest), no `deathand`, `alive 3 s after the death, pause 0`.
  - master, none: `deathand.mve` found (death screen opens).
  - fix `89d7fa23c`, restondeath: `RESTDUNG.mve`, then `deathand.mve` (death screen opens after the rest).
  - fix, none: `deathand.mve`.

## Done when
A signed commit on its own `pr-` branch from current upstream master, verified on stock IWD (rest press, then the
death screen opens; before: it does not), reviewed with `/code-review medium`, and issue and PR drafts in
`D:\Downloads\gemrb\pr-text`. Then a short `-submit` task (needs-user) for the push.
