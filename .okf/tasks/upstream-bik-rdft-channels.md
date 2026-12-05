---
type: task
title: 'Upstream PR: stereo RDFT Bink audio is queued as one channel'
description: 'BIKPlayer decodes RDFT-variant Bink audio as interleaved stereo but queues it with channels = 1 at the base sample rate, so such movies would play at half speed on OpenAL (and on SDL since pr-music-channels). Queue header.channels instead; needs a sample movie to test.'
status: draft
task_state: done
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

## Progress (2026-12-05)
- **Commit** `d113c4d37` on `pr-bik-rdft-channels` (worktree `D:\Downloads\gemrb\gemrb-wt\pr-bik-rdft-channels`, base upstream/master 722720dd5): `BIKPlayer: queue RDFT audio with its real channel count` — `DecodeAudioFrame` queues `header.channels` instead of `s_channels`, with a one-line comment. Signed (`G`). Not pushed.
- **Test files** (all `BIKi`, stereo; no mono Bink file on this PC among 76 scanned): RDFT `Pool of Radiance - Ruins of Myth Drannor/data/Bink/death.bik` (12 s) and `logo.bik` (2.4 s), flags 0xe000; DCT `NWN2 Complete/Movies/NvidiaLogo.bik` (44.1 kHz) and `OEIlogo.bik` (48 kHz), flags 0x7000.
- **Method**: demo game copy in `D:\Downloads\gemrb\gemrb-build\bik-test\` with `Start.py` patched to `PlayMovie("TESTMOV")` then quit; the movie copied to `game/movies/TESTMOV.mve` (BIKPlayer registers the `mve` extension; movies are only looked up in the `movies` folder; the folder needs a second file, see [upstream-single-file-dir-empty](/tasks/upstream-single-file-dir-empty.md)); GemRB on a hidden desktop (`harness.HiddenProcess`); output captured as in [upstream-music-channels](/tasks/upstream-music-channels.md) (OpenAL Soft wave writer, SDL disk driver); pitch ratio = best shift of the log-frequency power spectrum against ffmpeg's decode. Scratch script `build/biktest.py` (not kept). Pitfalls: MSVC builds have no BIKPlayer unless configured with `-DHAVE_LDEXPF=1` ([upstream-bik-msvc-ldexpf](/tasks/upstream-bik-msvc-ldexpf.md)); a copied install loads plugins from its original path unless the cfg sets `PluginsPath`.
- **Results** (baseline = the same tree before the fix):
  - RDFT stereo, baseline: pitch ratio 0.501 on OpenAL, 0.499 on SDLAudio (SDL also played 23.9 s of sound for a 11.9 s track).
  - RDFT stereo, fixed: 1.000 on both, durations match (11.94/12.11 s, 2.10 s).
  - DCT stereo 44.1 and 48 kHz: 1.000 on both backends before and after.
- **Mono** untested: `header.channels` is 0 for mono tracks (never read from the file), so mono Bink audio was already broken in both variants; this change does not make it worse. Filed [upstream-bik-mono-audio](/tasks/upstream-bik-mono-audio.md).
- `tools/upstream_check.py lint`: 0 findings.
- **`/code-review medium`** of `d113c4d37`: the change is correct (RDFT `DecodeBlock` output is interleaved; buffer sizes check out). One `pre_existing` finding: mono tracks keep `header.channels == 0` (mono RDFT now queued as 0 channels instead of 1, but it decoded nothing before either: `s_block_size` 0). Left to [upstream-bik-mono-audio](/tasks/upstream-bik-mono-audio.md), which cannot be tested without a mono sample; mention it in the PR text.

## For the user
Issue and PR drafts: `D:\Downloads\gemrb\pr-text\issue-bik-rdft-channels.md` and `pr-bik-rdft-channels.md`; pushing and opening them is [upstream-bik-rdft-channels-submit](/tasks/upstream-bik-rdft-channels-submit.md).

Reopened (user, 2026-12-05): not pushed until the bug and the fix are verified for real, per "Everything verified for real" in [GemRB upstream MR conventions](/reference/gemrb-upstream-mrs.md). Check the evidence above against it: reproduce on a stock setup through the shipped code path with the real trigger, show the fix on that same path (before and after), record both here, rebase onto current upstream/master and rerun `tools/upstream_check.py lint`. If it cannot be verified, set `needs-user` asking for what is missing, or close it. Known gap: Never shown on a real stereo RDFT Bink movie; find one (an IE game movie or one made with RAD tools) and hear it at the wrong speed before and right after.

**Result (2026-12-05):** done; bug reproduced (0.50x speed on OpenAL and SDLAudio) and fixed (1.00x) with real stereo RDFT Bink movies on a stock MSVC build, IWD2 DCT movies unchanged; rebased commit 3a95e01a0 ready for the submit task.

## Verified for real (2026-12-05, second session)
- **Rebased** onto upstream/master `e4bb74900`: commit `3a95e01a0` (signed `G`), same diff, body now says how it was tested. `tools/upstream_check.py lint`: 0 findings; `git diff --check` clean. Not pushed.
- **Stock build, no faked cache value:** the earlier runs used `-DHAVE_LDEXPF=1`. This time the build dir was reconfigured with `-U HAVE_LDEXPF` on a local test branch = upstream/master + the real `ldexpf` check fix `ce119f268` ([upstream-bik-msvc-ldexpf](/tasks/upstream-bik-msvc-ldexpf.md); cmake: "Looking for ldexpf - found"), with and without the fix commit. MSVC RelWithDebInfo, SDL2 + OpenGL. Test branches deleted afterwards.
- **IE games checked for the real trigger:** IWD2 (GOG) ships Bink movies (`Data/*.mve`, `CD2/Data/*.mve`, all `BIKi`), but every one is **DCT** (flags 0x7000, 22.05/44.1/48 kHz stereo), so no installed IE game hits this bug; BG2 and IWD (GOG) have no Bink. The real trigger is Pool of Radiance's stereo RDFT movies (`data/Bink/*.bik`, flags 0xe000, 44.1 kHz), i.e. non-IE or mod content. Stated in the PR text.
- **Path:** shipped demo game, `Start.py` = `GemRB.PlayMovie("TESTMOV", 1)` then `Quit()`, movie copied to `movies/TESTMOV.mve` (+ a second file); the real BIKPlayer -> audio backend path; output captured with OpenAL Soft's wave writer and SDL2's disk driver; speed = best time-stretch of the capture's 10 ms loudness envelope against ffmpeg's decode (correlation 0.86-1.00). The log-spectrum shift used earlier misreads broadband tracks (said 1.000 for `death.bik` at half speed); the envelope stretch does not. Scratch script `build/biktest.py` (worktree, not kept).
- **Before (upstream + ldexpf fix):** `death.bik` 0.500x on OpenAL (sound cut off at the movie's end, 12.5 s) and SDLAudio (23.84 s of sound for an 11.90 s track); `SFSLogo00.bik` 0.500x on both (SDL 23.97 s for 11.88 s). IWD2 DCT `BISlogo.mve`, `WOTC.mve` (22.05 kHz), `Nvidia.mve` (48 kHz): 1.000x OpenAL, 0.995x SDL.
- **After (+ fix):** `death.bik`, `SFSLogo00.bik` 1.000x on OpenAL with exact length (11.90/11.88 s), 0.985x on SDLAudio (12.00 s). IWD2 DCT movies unchanged (1.000 / 0.995-1.000).
- **Residual ~1-3 % stretch is not this bug:** IWD2's 62 s 44.1 kHz DCT `CD2/Data/Middle.mve`, a path the fix does not touch, captures as 0.970x on SDLAudio and 0.980x on OpenAL (64 s of sound). Filed [upstream-bik-long-movie-audio-drift](/tasks/upstream-bik-long-movie-audio-drift.md).
- PR draft `D:\Downloads\gemrb\pr-text\pr-bik-rdft-channels.md` updated (build note, envelope method, IWD2 DCT results, no IE game has RDFT).
