---
type: task
title: 'User answers 2026-12-06 (c): drop the upstream tasks unrelated to the port'
description: 'Apply the new upstream scope rule (port-related or critical only) to the live upstream tasks: 12 dropped plus the port-side task that waited on one of them; the port-related ones and the three text-parser overrun ones kept.'
status: draft
task_state: done
priority: 3
size: XS
depends_on: []
touches: [.okf/tasks/]
tags: [process, upstream]
verify_none: 'board only: task states, no build input, scenario or run tool'
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-06T23:50:00Z
---

# User answers 2026-12-06 (c): drop the upstream tasks unrelated to the port

## Answer (user, 2026-12-06)
"drop all the unrelated ones. keep the unclear ones (and the keep ones obviously)". Rule: "Scope" in [GemRB upstream MR conventions](/reference/gemrb-upstream-mrs.md) ([user-answers-2026-12-06b](/tasks/user-answers-2026-12-06b.md)).

## Rejected (each with `rejected_reason`)
- `upstream-live-tests-windows-submit`, `upstream-savegame-test-portable`: GemRB's own test suite on Windows. With that PR dropped, `gemrb-live-tests-shims-drop` (remove the local shims once it merged) has nothing to wait for: also rejected, the shims in `tools/gemrb_build.py` stay.
- `upstream-mapreverb-profile-gaps-submit`: reverb review finding, same family as the dropped BG:EE table PR.
- `upstream-win32-opendir-long-path-leak-submit`: review finding on a path length the port never reaches.
- `upstream-dualclass-lookup-guards-submit`, `upstream-dualclass-consistency`: the task says they "do not affect Dark Sun or the bundled games' data"; the port's dual-class bug was #2618, merged.
- `upstream-openal-efx-state-reset`: needs an audio driver reload.
- `upstream-colormod-constant-refresh`: unverified review finding.
- `upstream-worn-item-code-shield`: only BG2:EE's DASBOOT has such a code.
- `upstream-savegame-args-fix-submit`: the port calls `GemRB.SaveGame(slot, name[, -1, preview])` only (`DSPauseMenu.py:195-197`, `DSHarness.py:120-122`), the path the fix leaves unchanged; the one it needed (#2634) is merged.
- `upstream-text-merged-hash-strings` and its `-submit`: `#name#` strings are IWD2 dialog syntax the translator never writes.

The local branches (`pr-upstream-savegame-args`, `pr-dualclass-lookup-guards`, `pr-live-tests-windows`, `pr-mapreverb-profile-gaps`, `pr-win32-opendir-long-path-leak`) stay in `D:\Downloads\gemrb\gemrb`, unpushed.

## Kept
- Port-related: `upstream-all-pcs-dead-crash` (+ `-submit`, `-verify-iwd`), `upstream-fadefromcolor-underflow`, `upstream-gear-palette-shift`, `upstream-gear-colormod-index`, `upstream-gear-recolour-refresh`, `upstream-hotkey-unregister-all`.
- Unclear, kept by the user: `upstream-text-action-param-overrun`, `upstream-text-param-blind-skips`, `upstream-text-point-param-overrun` (reads past the end of badly formed script text).
