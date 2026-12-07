---
type: task
title: 'Upstream PR: mono Bink audio gets zero channels'
description: 'BIKPlayer never reads the track''s channel count: header.channels is only set to 2 by the stereo flag and stays 0 for mono tracks, so mono DCT audio decodes no channels and mono RDFT audio gets a zero sample rate and frame length. Default it to 1 as ffmpeg does; needs a mono Bink sample to test.'
status: draft
task_state: rejected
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

## Progress (2026-12-05)
- **Commit** `e21ba1342` on `pr-bik-mono-audio` (worktree `D:\Downloads\gemrb\gemrb-wt\pr-bik-mono-audio`, base upstream/master e4bb74900): `BIKPlayer: default the audio track to one channel` (`header.channels = (audioflag & BINK_AUD_STEREO) ? 2 : 1;` in `sound_init`, `plugins/BIKPlayer/BIKPlayer.cpp:299`). Signed (`G`). Not built, not run, not pushed.
- Confirmed by reading: `header.channels` is written only at that line (`ReadHeader` never reads the track's channel word), and `header` is value-initialised (`BIKPlayer.h:183`), so mono gives 0.
- Not tested: no mono Bink sample (see Context). Testing and the issue/PR texts wait in [upstream-bik-mono-audio-test](/tasks/upstream-bik-mono-audio-test.md).

## Dropped (user, 2026-12-06)
Won't fix. No mono Bink file was found anywhere: of 175 local `.bik` files (Project Zomboid, Half-Life 2, NWN2, Skyrim, Tomb Raider, Temple of Osiris, Renegade, Assassin's Creed III, Pool of Radiance) and the 43 on samples.ffmpeg.org/game-formats/bink and fate-suite.ffmpeg.org/bink, every Bink 1 file with audio is stereo. No installed IE game ships a loose `.bik` (the four EE games use `.wbm`, IWD2 `.mve`). The port makes no Bink files (DS1 cinematics are PNG stills; Bink can only be encoded with RAD's tools). Untestable and with no user-visible effect, so it would not meet [upstream-verify-for-real]. The commit `e21ba1342` stays on the `pr-bik-mono-audio` branch in the GemRB repo (its worktree is removed) in case a mono sample turns up.

## Open questions for the user (closed)
1. Can you supply a Bink (v1, `BIK`) file with a **mono** audio track, ideally one DCT and one RDFT? Any game whose `.bik` movies or sounds are mono works; RAD's Bink tools can also make one. Drop it anywhere under `D:\Downloads\gemrb\` and note the path in [upstream-bik-mono-audio-test](/tasks/upstream-bik-mono-audio-test.md), then promote that task.
2. Or decide to submit the PR untested (reasoning-only fix matching ffmpeg); the GemRB conventions want a real test, so the default is to wait.

## Samples checked (2026-12-06)
The user pointed at Pool of Radiance's Bink folder. Header check (audio track flags, as ffmpeg's `BINK_AUD_STEREO` 0x2000 / `BINK_AUD_USEDCT` 0x1000): every `.bik` under Pool of Radiance (data and de/fr/pl/ru, 44.1 kHz) is **stereo RDFT**, and NWN2's `Movies` are stereo DCT or have no audio. No mono sample on this PC yet; still needs-user.
