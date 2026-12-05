---
type: task
title: 'Upstream PR: mono Bink audio gets zero channels'
description: 'BIKPlayer never reads the track''s channel count: header.channels is only set to 2 by the stereo flag and stays 0 for mono tracks, so mono DCT audio decodes no channels and mono RDFT audio gets a zero sample rate and frame length. Default it to 1 as ffmpeg does; needs a mono Bink sample to test.'
status: draft
task_state: proposed
parent: upstream-bik-rdft-channels
priority: 9
size: S
touches: [gemrb-wt/pr-bik-mono-audio]
tags: [gemrb, upstream, audio, movies, claude-only]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-05T00:00:00Z
---

# Upstream PR: mono Bink audio gets zero channels

**Upstream workflow (user decision, 2026-12-01):** as in [GemRB upstream MR conventions](/reference/gemrb-upstream-mrs.md).

## Goal
Bink movies with a mono audio track play their sound.

## Context
- Found while working [upstream-bik-rdft-channels](/tasks/upstream-bik-rdft-channels.md) (2026-12-05). `BIKPlayer::ReadHeader` (upstream 722720dd5, ~line 130) skips the per-track `unknown2`/`channels` words, and `sound_init` only does `header.channels = 2` under `BINK_AUD_STEREO`. `header` is value-initialised (`binkheader header {}`), so a mono track has `header.channels == 0`:
  - DCT: `s_channels = 0`, `s_block_size = 0`; nothing is decoded per block.
  - RDFT: `sample_rate *= 0`, `s_frame_len *= 0`; band and window setup divides by or sizes from zero.
  - Either way `s_block_size` is 0, so the `DecodeAudioFrame` loop (`get_bits_count() < bits && outbuf + s_block_size <= samples_end`) never advances: per the `/code-review medium` of upstream-bik-rdft-channels, the player likely hangs on the first audio packet (not run; no mono sample).
- ffmpeg's `binkaudio.c` uses `channels = (flags & BINK_AUD_STEREO) ? 2 : 1`.
- None of the 76 `.bik` files on this PC (NWN2, Pool of Radiance: Ruins of Myth Drannor, Counter-Strike: Source) has a mono track; all are stereo.

## Approach
1. Find a mono Bink file (DCT and RDFT if possible) and confirm the failure.
2. Set `header.channels = 1` unless the stereo flag is set.
3. Test mono and stereo on both audio backends with the capture method in [upstream-bik-rdft-channels](/tasks/upstream-bik-rdft-channels.md).

## Done when
A commit on `pr-bik-mono-audio` is ready to push; `task_state: needs-user`. Without a mono sample, set `needs-user` asking for one.
