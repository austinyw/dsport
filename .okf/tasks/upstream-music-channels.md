---
type: task
title: 'Upstream PR: music streams ignore the file''s channel count (mono plays 2x fast)'
description: 'GemRB MusicLoop::Load hard-codes 2 channels for every music stream, so a mono WAV/OGG music file plays at double speed, an octave high. Use the reader''s channel count (guarding against the "garbage" the comment mentions) and submit it to gemrb/gemrb.'
status: draft
task_state: done
priority: 8
size: S
depends_on: []
touches: [gemrb-wt/pr-music-channels]
tags: [gemrb, upstream, audio, music, claude-only]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-01T12:00:00Z
---

# Upstream PR: music streams ignore the file's channel count

**Upstream workflow (user decision, 2026-12-01):** do the change, test it, and commit it on `pr-<slug>` ready to push to `origin` (`austinyw/gemrb`), with the adversarial self-review in [GemRB upstream MR conventions](/reference/gemrb-upstream-mrs.md) ("Perfect commits"). Then set `needs-user`: the user pushes and opens the PR.

## Goal
GemRB plays mono music files at their real speed.

## Context
- Found by [music-too-fast](/tasks/music-too-fast.md): `gemrb/core/Audio/MusicLoop.cpp` `Load()` sets `currentFormat.channels = 2; // GetChannels may report garbage` and takes only the sample rate from the reader. Same on upstream master (checked 2026-12-01). Our port no longer depends on it: [music conversion](/conversion/music-conversion.md) writes stereo WAVs.
- Low priority: IE games ship stereo ACM music, so only mods/ports with mono music hit it.

## Approach
1. Find which reader returns garbage channel counts (ACM? `ACMReader::GetChannels`), fix it there or trust `GetChannels()` when it is 1 or 2.
2. Test with a mono and a stereo music WAV and with BG2 ACM music.

## Done when
A commit on `pr-music-channels` is ready to push; `task_state: done` for the push and PR.

## Depends on
- Nothing.

## Done (2026-12-02): issue and PR open
The user pushed the branch and opened PR https://github.com/gemrb/gemrb/pull/2589 (`Fixes #2590`) and issue https://github.com/gemrb/gemrb/issues/2590 (bug-report template), texts by Claude in `D:\Downloads\gemrb\pr-text\` and corrected after a check (IWD2's compressed BIFs not scanned; repro on SDL, since the demo's music does not start on OpenAL; video driver from `CMakeCache.txt`: SDL2 with `OPENGL_BACKEND=OpenGL`). The user dropped the paragraph on unrelated bugs from the PR. SonarCloud passed at opening; AppVeyor pending. Links in [GemRB reference](/reference/gemrb-reference.md). Review comments on the PR become a new task.
Checked 2026-12-02 ([upstream-pr-status-sync](/tasks/upstream-pr-status-sync.md)): PR open with commits `5d469c864`, `a3c17a3bb`, `9233ad370` (same as local `pr-music-channels`), no reviews yet; issue open. `task_state` was left at `in-progress`, now `done`.

## Status (2026-12-02): commits ready, needs the user
The user asked for this task directly (it had been parked as needs-user with no work done; no branch existed).
- **Branch:** `pr-music-channels` (worktree `D:\Downloads\gemrb\gemrb-wt\pr-music-channels`, from `upstream/master` a6e366082), three signed commits, ready to push to `origin` (`austinyw/gemrb`):
  1. `ACMReader: treat plain ACM files as stereo`: plain (non-WAVC) ACM headers report 2 channels, WAVC headers are trusted (libacm's quirk mode).
  2. `SDLAudio: convert streams from their channel count and rate`: `SDLSoundStreamSourceHandle::Feed` converted from a hard-coded 2 ch / 22050 Hz, ignoring the fed format; it now also sizes the result by `cvt.len_cvt` (`length * len_ratio` cut 48 kHz chunks to an odd byte count) and refuses formats `SDL_BuildAudioCVT` rejects.
  3. `MusicLoop: use the channel count of the music file`.
- **The "garbage":** plain ACM music headers that say mono over stereo data. Scan of all `.acm` headers in the installed IE games ([reference games](/reference/reference-games.md)): IWD classic 109/204 music files say 1 channel, PST:EE 13/13; IWD2, BG(2)EE, IWDEE all say 2. Plain `.acm` files occur only in music folders. libacm (`src/decode.c`): "there are many plain ACM files in the wild that are really stereo even though the header specifies 1 channel ... still trust the header of WAVC ACM files".
- **Test** (demo game, 440 Hz tones as `MX0100A`; output captured by OpenAL Soft's wave writer `ALSOFT_CONF` `drivers=wave` and SDL2's disk driver `SDL_AUDIODRIVER=disk` + `SDL_DISKAUDIOFILE`; pitch by zero crossings; baseline `pr-bcs-upstream-patch-install`, same base): mono 22.05/44.1 kHz 880 Hz -> 440 Hz on both backends; SDL stereo 44.1 kHz 220 -> 440 Hz; stereo 22.05 unchanged 440; IWD `B1A1.acm` (mono header) ~753 Hz and `B5A1.acm` (stereo header) ~612 Hz on both builds and backends. Scripts were scratch only (not kept).
- **Pitfalls:** GemRB `-q` disables audio; SDL2's variable is `SDL_DISKAUDIOFILE` (else it writes `sdlaudio.raw` into the cwd); the OpenAL capture of the demo is silent unless `excludefx=eaxreverb,reverb`: [upstream-openal-sticky-reverb-error](/tasks/upstream-openal-sticky-reverb-error.md).
- After the review fixes, retest of the final build: all tones (stereo/mono at 22.05, 44.1 and 48 kHz) 440 Hz on both backends. Chunked SDL resampling (review concern): the largest second difference of the captured sine is 1.01-1.09x the ideal at 22/44 kHz and 2.1x at 48 kHz (OpenAL's own resampler: 2.1x at 22 kHz), no clicks.
- `tools/upstream_check.py lint` 0 findings; clang-format 17.0.6 clean on every changed line. Unit tests not run (no test touches these files).
- **`/code-review medium`** (9 findings): fixed the SDL odd-length output, the unchecked `SDL_BuildAudioCVT` and an over-broad commit subject. No change: plain-ACM `.wav` sounds (none in any installed game: BIF WAV entries are WAVC, RIFF or Ogg; IWD2's 77 compressed BIFs not scanned), >2-channel music (broken before too), 8-bit SDL streams and the `uint16_t` sample rate (pre-existing). Filed: [upstream-bik-rdft-channels](/tasks/upstream-bik-rdft-channels.md) (stereo RDFT Bink audio queued as one channel; OpenAL already plays it so).

### PR text (draft)
Title: `Play music in its real channel count`

> Music streams were always played as stereo (`MusicLoop::Load` hard-coded two channels), so mono music, such as WAV/OGG music of mods and other games, plays at double speed, an octave too high. The comment there says readers may report garbage: that is the header of plain ACM files. 109 of Icewind Dale's 204 music ACMs and all 13 of PST:EE's claim one channel but hold stereo data (libacm documents the same quirk).
>
> - `ACMReader`: plain ACM files report two channels; WAVC-wrapped ones keep the header's count (as libacm's quirk mode).
> - `SDLAudio`: the stream handle converted from a fixed stereo 22050 Hz, ignoring the buffer format it was fed, so 44.1 kHz music played at half speed under the SDL backend. It now uses the fed channel count and rate, as OpenAL does, sizes the result by the converted length and refuses formats SDL cannot convert.
> - `MusicLoop`: uses the reader's channel count.
>
> Tested on Windows 10 with the demo game, 440 Hz test tones as music, output captured with OpenAL Soft's wave writer and SDL's disk driver: mono 22.05/44.1 kHz files went from 880 Hz to 440 Hz on both backends, 44.1 kHz stereo under SDL from 220 Hz to 440 Hz; stereo 22.05 kHz unchanged; 48 kHz mono and stereo play at 440 Hz on both. Icewind Dale music with a mono header and with a stereo header keeps its pitch on both backends.
>
> Prepared with the help of an AI assistant (Claude); I reviewed and tested the changes.

### For the user
1. Optional listen: any IWD classic area music (e.g. `B1`) should sound as before with `D:\Downloads\gemrb\gemrb-build\pr-music-channels-install`.
2. Push `pr-music-channels` to `origin` and open the PR with the text above.
