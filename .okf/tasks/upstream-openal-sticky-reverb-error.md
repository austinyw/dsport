---
type: task
title: 'Upstream PR: a failed OpenAL reverb call silences the music stream (demo game)'
description: 'In GemRB''s demo game on OpenAL, setting the area reverb fails ("Reverb decay time out of range") and leaves a sticky AL error; the next music Feed reads it as its own ("Unable to create stream buffer: 0xa003") and music never starts. Clear or check AL errors where they happen.'
status: draft
task_state: open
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
