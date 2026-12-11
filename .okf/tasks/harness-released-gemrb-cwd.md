---
type: task
title: 'Harness: start GemRB in the build folder so a released GemRB on another drive runs'
description: 'harness.py starts GemRB with cwd = the GemRB folder; released 0.9.5 then aborts ("Unable to create cache directory") when DS_OUT is on another drive. Start it in a folder on the cache drive instead.'
status: draft
task_state: in-progress
priority: 6
size: S
parent: installer-player-defaults
depends_on: []
touches: [tools/harness.py]
tags: [harness, installer]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-10T20:00:00Z
---

# Harness: start GemRB in the build folder

**Why**: in [installer-player-defaults](/tasks/installer-player-defaults.md) a `start_menu` run on a release install (`DS_OUT` on D:, `DS_GEMRB` = per-user 0.9.5 on C:) failed at once: `[Main/FATAL]: ... Unable to create cache directory`. `harness.py` runs `Popen(argv, cwd=GEMRB)` (and `cwd=nogl`); released 0.9.5 `MakeDirectories` calls `_wmkdir("D:")`, EEXIST only when the cwd is on that drive (upstream gemrb#2625/#2626 fixes it; our ship build has the fix, so dev runs pass). The installer's launcher got the same fix (start in the cfg's folder). Needed only to run the suite against a released GemRB (we never ship our own GemRB: players run a released build).

## Do
- Start GemRB with cwd = the run folder or `LAY` output folder (on the CachePath drive); check nothing reads relative paths from GemRB's folder (DLLs load from the exe's folder).
- Prove: `start_menu` with `DS_GEMRB` = a released 0.9.5 on C: and `DS_OUT` on D: passes; the ship-build suite still passes.

## Done when
A scenario runs on a released GemRB whose drive differs from `DS_OUT`.
