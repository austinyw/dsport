---
type: task
title: 'Music: OPL2 fallback drops duration-0 XMIDI notes'
description: 'parse_xmi skips XMIDI notes with duration 0 (372 drum hits and accents in 19 GSEQ tracks); the General MIDI route keeps them since 2026-12-10. The OPL2 fallback (no FluidSynth, DS_MUSIC=opl) still loses them.'
status: draft
task_state: done
verify: [music_sound]
parent: music-gm-render
priority: 5
size: S
depends_on: []
touches: [tools/music.py]
tags: [audio, music]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-10T00:00:00Z
---

# Music: OPL2 fallback drops duration-0 XMIDI notes

## Goal
The OPL2 render (`render_segment`, fed by `parse_xmi`) plays the duration-0 notes too, as the General MIDI route does.

## Context
- [music-gm-render](/tasks/music-gm-render.md) found that `xmi_events` dropped XMIDI notes with duration 0 (crash cymbals, snares, toms); the user heard the GM build as worse than their pick for it. Fixed there with `ZERO_DUR_HOLD`.
- `parse_xmi` (`tools/music.py`, `if vel > 0 and dur > 0`) has the same filter, so the OPL2 fallback (Linux/macOS without FluidSynth, `install.py --opl-music`) still loses 372 notes.
- An OPL2 voice needs a key-on length: give duration-0 notes a short one (drums are one-shot on OPL2 too), or hold to the key's next event as `xmi_events` does.

## Justification
Only matters for players without FluidSynth; low priority since the GM route is the default on Windows.

## Result
Done 2026-12-11: gate passed after merging main (ds1 15/15, ds2 12/12, finish precheck passed). Code from commit b91b0d77. `parse_xmi` now keeps duration-0 notes and keys each on until its key's next strike or off on the channel, at most `ZERO_DUR_HOLD` (2 s), the same rule as `xmi_events`; `ZERO_DUR_HOLD` moved above `parse_xmi`.
- Checked against main's `parse_xmi`: 372 notes added in 19 tracks (channels 1, 2, 6, 7, 9), hold median 8 ticks (67 ms), min 4, max 240 (16 capped at 2 s). No zero-length notes remain.
- For all 23 GSEQs the multisets of (channel, key, note-on tick) and (channel, key, note-off tick) from `parse_xmi` equal those from `xmi_events`: both routes now play the same notes.
- OPL2 render of GSEQ 2, old vs new: 1274 -> 1286 notes, same length (1,822,800 samples), RMS 1395 -> 1400, difference RMS 133, peak 15500 (no clipping).
- The default build (FluidSynth found) does not use this path; the gate covers the music scenario.

## Open question (user)
The change is finished and checked offline, but `session.py gate music-opl-zero-dur-notes --build` cannot pass on this machine right now:
- **DS2**: the Stage A rebuild (needed because `tools/music.py` changed) failed 4 times with `MemoryError` in the `dlgbuild` dialog workers: twice through the gate at the default job count, once with `DS_JOBS=4`, and once with `DS_JOBS=2`. Commit memory had about 19 GB free, and other workers' `python` processes held 26 GB. The translator code is the same as main's (`git diff 2bb8e60c` touches only `tools/music.py`). The same error shows in 4 other worktrees' logs, and the user already has it in [baseline-regression-2026-12-11-1](/tasks/baseline-regression-2026-12-11-1.md), along with D: being nearly full (11 GB free at 07:50). I removed this worktree's failed `work/ds2/src.next` (1.4 GB).
- **DS1**: 15/16 passed. `count_creatures_cap` failed twice, and main's baseline already lists it as failing (BASELINE line at start). Since the gate stopped at DS2, the precheck never said whether finish accepts that failure.

To do: once fewer workers are running (or more memory is free), run `session.py gate music-opl-zero-dur-notes --build` again in this worktree. If it prints "finish precheck passed", set `task_state: done`.
- Later (08:05): `session.py finish` refused (ds1 receipt failing `count_creatures_cap`, no ds2 receipt). I merged main (e194a745, its `bafbuild.py` change) and ran the gate a fifth time, with commit memory at 11 GB free. This time the DS1 rebuild failed with `MemoryError` as well. The branch is committed but not merged; main's board still shows this task as in-progress until finish passes.

Reopened by the user (2026-12-11 09:10): the MemoryError and full-disk causes are gone (workers stopped, D: has 117 GB free). Merge main, then rerun `session.py gate music-opl-zero-dur-notes --build` here and set `task_state: done` once it prints "finish precheck passed".
