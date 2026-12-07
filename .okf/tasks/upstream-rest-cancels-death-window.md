---
type: task
title: 'Rest key in the death-screen window cancels the death screen (IWD)'
description: 'MenuWindow.RestPress replaces GUIWORLD.DeathWindow''s pending DeathWindowEnd timed event, so since the all-PCs-dead crash fix (PR #2655, merged) a rest press in those 10 ticks leaves a dead party in a running game with no death screen; find the upstream-acceptable fix and offer it as its own PR.'
status: draft
task_state: open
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

## Done when
A signed commit on its own `pr-` branch from current upstream master, verified on stock IWD (rest press, then the
death screen opens; before: it does not), reviewed with `/code-review medium`, and issue and PR drafts in
`D:\Downloads\gemrb\pr-text`. Then a short `-submit` task (needs-user) for the push.
