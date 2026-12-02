---
type: task
title: 'Delete the downloaded GemRB binary from the workspace root (user confirmed)'
description: 'dsport now runs gemrb-build\ship-install by default; the downloaded win32 GemRB in D:\Downloads\gemrb\ goes once no worktree still runs it (the user confirmed the delete, 2026-12-02).'
status: draft
task_state: done
priority: 3
size: S
depends_on: [/tasks/ship-own-gemrb-build.md, /tasks/combat-pacing.md, /tasks/dialog-switch-print-merge.md, /tasks/range-party-distance-port.md, /tasks/start-menu-load-game.md, /tasks/store-window-ds-slots.md]
touches: [.okf/reference/repository-layout.md]
tags: [gemrb, build, claude-only]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-01T23:30:00Z
---

# Delete the downloaded GemRB binary

## Goal
One GemRB on disk: the downloaded win32 binary's files leave `D:\Downloads\gemrb\`; dsport runs `gemrb-build\ship-install` ([ship-own-gemrb-build](/tasks/ship-own-gemrb-build.md)).

Result (2026-12-02): deleted; the root keeps only the user's files and the repo folders, suite 92/92.

## User's answer (2026-12-02)
"Go ahead and delete the gemrb binary." Confirmed for the **GemRB files** list below. The user said nothing about the "unclear" items: keep them (`Cache2\`, `rbtest\`, `extend2da.py`, `bg1_dialogue.jpg`, `dsun_dialogue.png`, `GemRB.cfg`) and list them in the summary. `tools-cf17\` is not GemRB's either: keep it.

## Not deleted on 2026-12-02: worktrees still run the root binary
Eight claimed worktrees were branched before [ship-own-gemrb-build](/tasks/ship-own-gemrb-build.md) merged (`dc4690e`), so their harness still starts `D:\Downloads\gemrb\gemrb.exe` (one was running it at the time; `tools/workers.py -n 4` was active): `bcs-upstream-patch`, `combat-pacing`, `dialog-switch-print-merge`, `harness-window-flash`, `range-party-distance-port`, `start-menu-load-game`, `store-window-ds-slots`, `upstream-fullscreen-cursor`. Deleting it under them fails their scenario runs. `depends_on` lists the five that have a task file and do not end `needs-user` by design; the check in step 0 is what counts.

## Done (2026-12-02)
Step 0 passed: 5 claims, every worktree has `dc4690e`, no `gemrb.exe` process running. `gemrb-build\runtime\SDL2.dll` exists. Deleted every file and folder in the confirmed list (including `GemRB.cfg.sample` / `.noinstall.sample`). Kept: `GemRB.cfg`, `Cache2\`, `rbtest\`, `tools-cf17\`, `2e pdfs\` (not on any list), `extend2da.py`, `bg1_dialogue.jpg`, `dsun_dialogue.png`. No tool reads root GemRB paths (`paths.GEMRB` defaults to `gemrb-build\ship-install`). After the delete: `build_game.py` built, `harness.py --all` 92/92 passed.

## Old question (answered above)
The user's decision (2026-12-01) says: confirm the delete first. Please confirm, and say whether to keep anything of these (they sit next to the repo folders in the root):
- GemRB files: `gemrb.exe`, `gemrb_core.dll`, the other `*.dll` (SDL2, OpenAL32, python310, ...), `plugins\`, `GUIScripts\`, `Lib\`, `Shaders\`, `demo\`, `minimal\`, `override\`, `unhardcoded\`, `doc\`, `man\`, `GemRB.cfg*`, `org.gemrb.gemrb.*`, `gtest*.dll`.
- Unclear, look before deleting: `Cache2\`, `rbtest\`, `extend2da.py`, `bg1_dialogue.jpg`, `dsun_dialogue.png`, `GemRB.cfg` (your own settings?).
- Never: `dsport\`, `dsport_snapshots\`, `games\`, `gemrb\`, `gemrb-wt\`, `gemrb-build\`, `profiles\`.

Also: launch the game from now on with `D:\Downloads\gemrb\gemrb-build\ship-install\gemrb.exe -c D:\Downloads\gemrb\dsport\build\darksun-ds1.cfg` (run it from `ship-install`), not the root's `gemrb.exe`.

## Approach
0. Check first (from main): `session.py status` lists the claims; for each claimed worktree `git -C <worktree> merge-base --is-ancestor dc4690e HEAD` must exit 0, and no running process may be `D:\Downloads\gemrb\gemrb.exe` (`Get-CimInstance Win32_Process -Filter "Name='gemrb.exe'"`, look at `ExecutablePath`). If either fails, change nothing, `session.py drop delete-downloaded-gemrb` and stop.
1. `gemrb-build\runtime\SDL2.dll` exists already (`gemrb_build.py` now exits with a message instead of copying it from the root).
2. Delete the confirmed files; `rg` the repo for `ROOT, 'gemrb.exe'` / root GemRB paths (none known).
3. Rebuild and run `tools/harness.py --all` to show nothing read the root's GemRB.
4. Update [Repository layout](/reference/repository-layout.md) (root line).

## Done when
The root holds no GemRB files, the suite passes, and the layout concept says so.
