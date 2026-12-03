---
type: task
title: 'Upstream PR: a failed OpenAL reverb call silences the music stream (demo game)'
description: 'In GemRB''s demo game on OpenAL, setting the area reverb fails ("Reverb decay time out of range") and leaves a sticky AL error; the next music Feed reads it as its own ("Unable to create stream buffer: 0xa003") and music never starts. Clear or check AL errors where they happen.'
status: draft
task_state: done
priority: 7
size: S
depends_on: []
touches: [gemrb-wt/pr-openal-sticky-reverb-error]
tags: [gemrb, upstream, audio, openal, claude-only]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-02T21:30:00Z
---

# Upstream PR: a failed OpenAL reverb call silences the music stream

**Upstream workflow (user decision, 2026-12-01):** as in [GemRB upstream MR conventions](/reference/gemrb-upstream-mrs.md): change, test, commit on `pr-<slug>` ready to push to `origin`, adversarial self-review (`/code-review medium`), `tools/upstream_check.py lint` exit 0, then `needs-user`.

## Goal
A failed EFX reverb call cannot make a later, unrelated OpenAL call report failure.

## Context
- Found by [upstream-music-channels](/tasks/upstream-music-channels.md) (2026-12-02) while capturing GemRB's demo game music with OpenAL Soft 1.22.2's wave writer (upstream master a6e366082). OpenAL Soft logs `Error generated on context ..., code 0xa003, "Reverb decay time out of range"`; GemRB then logs `[OpenAL/ERROR]: Unable to create stream buffer: 0xa003 - Invalid Value` from `OpenALSoundStreamHandle::Feed` (`CheckALError` after `alGenBuffers`). The music stream never starts: the whole capture is silent.
- `OpenALBackend` reverb update (`OpenALAudio.cpp` ~663-683) sets every `AL_REVERB_*` property without checking errors; the demo has no reverb data, so the values are probably defaults out of range. With `excludefx=eaxreverb,reverb` in `alsoft.ini` the same run plays the music.
- Unknown: whether real IE games hit it (their areas have reverb data). Check with BG2EE / IWD (paths in [reference games](/reference/reference-games.md)) before calling it more than a demo bug.

## Approach
1. Find which reverb value is out of range in the demo and why (defaults when no `reverb.2da` / area reverb).
2. Fix at the source: check `alGetError()` after the reverb setup (log it, disable reverb for that area) so no error is left pending; or clamp the values.
3. Test: demo game music under OpenAL Soft wave writer (`ALSOFT_CONF` with `drivers=wave`), plus an IE game area with reverb.

## Done when
A commit on `pr-openal-sticky-reverb-error` is ready to push; `task_state: needs-user` for the push and PR.

## Result (2026-12-02)
- **Branch** `pr-openal-sticky-reverb-error` in `D:\Downloads\gemrb\gemrb-wt\pr-openal-sticky-reverb-error`, on upstream master a6e366082, two signed commits ready to push to `origin`:
  - `9f75fdc64 OpenALBackend::SetReverbProperties: check for errors` (one `CheckALError(..., WARNING)` after the effect setup: reports a failed reverb call there and clears it).
  - `0987b8b10 Map::MapReverb: ignore decay times EFX does not accept` (accept 0.1-20 s instead of 0-20; 0.0 keeps the preset's decay, which OpenAL already kept when it rejected the value, so no audible change).
- **Cause:** `unhardcoded/shared/reverb.2da` rows NO_REVERB, OUTSIDE, Outdoors, Outdoors_Slap have DECAY 0.0; EFX's `AL_REVERB_MIN_DECAY_TIME` is 0.1. OUTSIDE is the fallback for outdoor areas without a `reverbs.2da` entry (the demo's AR0100) and is mapped to 70 BG1 and 44 BG2/BG2EE/BGEE areas (profile 4); 6 more use Outdoors_Slap (18), e.g. BG2 AR0020, AR0300. So not demo-only; real games were checked from the tables, not played.
- **Tested** (demo, OpenAL Soft 1.22.2 wave writer, 440 Hz WAV as `demo/music/MX0100/MX0100A.wav`, 15 s): master: `Reverb decay time out of range` + `Unable to create stream buffer: 0xa003`, capture silent; first commit only: `[OpenAL/WARN]: Unable to set reverb properties`, music plays; both: no AL error, music plays. `upstream_check.py lint` 0 findings, clang-format 17 clean on the changed lines.
- **Review** (`/code-review medium`): nothing against the change. Pre-existing bugs filed: [upstream-openal-efx-init-checks](/tasks/upstream-openal-efx-init-checks.md), [upstream-mapreverb-profile-gaps](/tasks/upstream-mapreverb-profile-gaps.md). Noted, not filed: OpenAL Soft keeps errors per context, so the music thread's `Feed` and the main thread's reverb check could still read each other's error in a narrow race (pre-existing, same for every `CheckALError`).
- **Texts:** `D:\Downloads\gemrb\pr-text\issue-openal-sticky-reverb-error.md` (open first), `pr-openal-sticky-reverb-error.md` (`Fixes #<issue>`).
- **Pitfall:** a fresh `tools/gemrb_build.py` build has **no EFX** (`EFX not available.` in the log) until the build is configured a second time; check `config.h` for `HAVE_OPENAL_EFX_H` before any reverb test. Filed upstream: [upstream-efx-configure-order](/tasks/upstream-efx-configure-order.md).

## Submitted (2026-12-02)
The user opened issue https://github.com/gemrb/gemrb/issues/2591 and, from the pushed branch, PR https://github.com/gemrb/gemrb/pull/2592 (`Fixes #2591`; the issue ends "A fix is ready: #2592"), texts from `D:\Downloads\gemrb\pr-text\`. Checked after opening: both commits as above, SonarCloud gate passed (`upstream_check.py sonar 2592` exit 0), GitHub Actions `action_required` (first-time contributor approval), AppVeyor pending, no reviews yet. Links in [GemRB reference](/reference/gemrb-reference.md). Review comments on the PR become a new task.
