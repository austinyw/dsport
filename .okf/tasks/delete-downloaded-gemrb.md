---
type: task
title: 'Delete the downloaded GemRB binary from the workspace root (user confirms)'
description: 'dsport now runs gemrb-build\ship-install by default; the downloaded win32 GemRB in D:\Downloads\gemrb\ can go once the user confirms the delete.'
status: draft
task_state: needs-user
priority: 3
size: S
depends_on: [/tasks/ship-own-gemrb-build.md]
touches: [.okf/reference/repository-layout.md]
tags: [gemrb, build, claude-only]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-01T23:30:00Z
---

# Delete the downloaded GemRB binary

## Goal
One GemRB on disk: the downloaded win32 binary's files leave `D:\Downloads\gemrb\`; dsport runs `gemrb-build\ship-install` ([ship-own-gemrb-build](/tasks/ship-own-gemrb-build.md)).

## Question for the user
The user's decision (2026-12-01) says: confirm the delete first. Please confirm, and say whether to keep anything of these (they sit next to the repo folders in the root):
- GemRB files: `gemrb.exe`, `gemrb_core.dll`, the other `*.dll` (SDL2, OpenAL32, python310, ...), `plugins\`, `GUIScripts\`, `Lib\`, `Shaders\`, `demo\`, `minimal\`, `override\`, `unhardcoded\`, `doc\`, `man\`, `GemRB.cfg*`, `org.gemrb.gemrb.*`, `gtest*.dll`.
- Unclear, look before deleting: `Cache2\`, `rbtest\`, `extend2da.py`, `bg1_dialogue.jpg`, `dsun_dialogue.png`, `GemRB.cfg` (your own settings?).
- Never: `dsport\`, `dsport_snapshots\`, `games\`, `gemrb\`, `gemrb-wt\`, `gemrb-build\`, `profiles\`.

Also: launch the game from now on with `D:\Downloads\gemrb\gemrb-build\ship-install\gemrb.exe -c D:\Downloads\gemrb\dsport\build\darksun-ds1.cfg` (run it from `ship-install`), not the root's `gemrb.exe`.

## Approach (after the answer)
1. `gemrb-build\runtime\SDL2.dll` exists already (`gemrb_build.py` now exits with a message instead of copying it from the root).
2. Delete the confirmed files; `rg` the repo for `ROOT, 'gemrb.exe'` / root GemRB paths (none known).
3. Rebuild and run `tools/harness.py --all` to show nothing read the root's GemRB.
4. Update [Repository layout](/reference/repository-layout.md) (root line).

## Done when
The root holds no GemRB files, the suite passes, and the layout concept says so.
