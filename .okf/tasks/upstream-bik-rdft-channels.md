---
type: task
title: 'Upstream PR: stereo RDFT Bink audio is queued as one channel'
description: 'BIKPlayer decodes RDFT-variant Bink audio as interleaved stereo but queues it with channels = 1 at the base sample rate, so such movies would play at half speed on OpenAL (and on SDL since pr-music-channels). Queue header.channels instead; needs a sample movie to test.'
status: draft
task_state: open
priority: 9
size: S
depends_on: [/tasks/upstream-music-channels.md]
touches: [gemrb-wt/pr-bik-rdft-channels]
tags: [gemrb, upstream, audio, movies, claude-only]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-02T22:30:00Z
---

# Upstream PR: stereo RDFT Bink audio is queued as one channel

**Upstream workflow (user decision, 2026-12-01):** as in [GemRB upstream MR conventions](/reference/gemrb-upstream-mrs.md).

## Goal
Stereo Bink movies without the DCT flag play their sound at the right speed on both audio backends.

## Context
- Raised by the `/code-review medium` of [upstream-music-channels](/tasks/upstream-music-channels.md) (2026-12-02). `BIKPlayer::sound_init` (upstream a6e366082, ~line 319): for the RDFT variant (`BINK_AUD_USEDCT` clear) it sets `s_channels = 1` and multiplies its internal rate by the channel count, because the decoded audio is already interleaved. `DecodeAudioFrame` then calls `QueueBuffer(16, s_channels, samples, ret, header.samplerate)`: one channel at the base rate, so interleaved stereo plays at half speed. OpenAL has always honoured that; the SDL backend hid it by always converting from stereo 22050 Hz until pr-music-channels made it honour the format too.
- Probably rare: none of the installed reference games ([reference games](/reference/reference-games.md)) ships `.bik` files (IWD: MVE; EE games: WBM). IWD2 (original CD release) and some mods may.

## Approach
1. Find a stereo RDFT Bink file (an IE game's movie or a sample made with RAD's tools); confirm the half speed under OpenAL.
2. Queue `header.channels` (the data is interleaved in both variants: DCT output goes through `ff_float_to_int16_interleave_c`).
3. Test DCT and RDFT, mono and stereo, on both backends.

## Done when
A commit on `pr-bik-rdft-channels` is ready to push; `task_state: needs-user`. If no RDFT test file can be found, set `needs-user` asking for one.
