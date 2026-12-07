---
type: task
title: 'Long Bink movies capture 2-3 % too much sound'
description: 'IWD2 Middle.mve (62 s, stereo DCT 44.1 kHz) captured as ~64 s of sound on both OpenAL and SDLAudio. Find out whether GemRB stretches or gaps movie audio (A/V drift) or whether it is a capture artefact of the hidden-desktop test.'
status: draft
task_state: rejected
parent: upstream-bik-rdft-channels
priority: 9
size: S
touches: []
tags: [gemrb, upstream, audio, movies, claude-only]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-05T16:00:00Z
---

# Long Bink movies capture 2-3 % too much sound

**Dropped (user, 2026-12-06):** the port makes no Bink files (DS1 cinematics are PNG stills; Bink can only be encoded with RAD's tools), so this cannot affect it. Not investigated: the drift may still be real for IWD2, whose `.mve` movies are Bink (`BIKi`, all stereo DCT).

## Context
Seen while verifying [upstream-bik-rdft-channels](/tasks/upstream-bik-rdft-channels.md) (method there: demo game `PlayMovie`, OpenAL Soft wave writer / SDL disk driver, envelope time-stretch against ffmpeg's decode). IWD2's `CD2/Data/Middle.mve` (62.38 s, `BIKi`, DCT stereo 44.1 kHz) captured as 0.970x speed on SDLAudio and 0.980x on OpenAL (about 64 s of sound) on upstream master + the ldexpf fix; short movies (5-12 s) are within 0.5-1.5 %. The RDFT fix does not touch this path.

## Approach
1. Check whether the extra time is silence gaps (buffer underruns while the movie loop falls behind) or a uniform stretch: look at the capture for zero runs.
2. If gaps, check whether it happens on a visible desktop / normal run too (the hidden desktop may throttle the movie loop); if only under the test setup, close as a capture artefact.
3. If real, find the cause in `MoviePlayer` / `BIKPlayer` frame pacing and audio queueing, and file an upstream PR task per [GemRB upstream MR conventions](/reference/gemrb-upstream-mrs.md).

## Done when
The cause is known: either closed as a test artefact with the evidence, or an upstream PR task filed.
