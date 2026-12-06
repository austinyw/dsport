---
type: task
title: 'SDL audio: IWD movie sound heard as loud and choppy; Feed can spin forever without the hook'
description: 'The user heard IWD intro movie audio as loud and choppy under AudioDriver=SDLAudio. A silent disk-driver capture shows no clipping. Check on a real device (with the user) after the hang fix, and decide whether Feed should stop waiting when its stream no longer owns the Mix_HookMusic callback.'
status: draft
task_state: rejected
parent: upstream-sdl-movie-hang
priority: 6
size: S
depends_on: [/tasks/upstream-sdl-movie-hang.md]
touches: [gemrb-wt/pr-sdl-movie-hang]
tags: [gemrb, upstream, audio, movies, sdl, claude-only]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-04T23:59:00Z
---

# SDL audio: IWD movie sound heard as loud and choppy; Feed can spin without the hook

## Context
- [upstream-sdl-movie-hang](/tasks/upstream-sdl-movie-hang.md) fixed the hang (`Stop` released another stream's `Mix_HookMusic` handle). The user also heard the baseline's movie audio as "loud and choppy". Part of the choppiness may have been the hang starting (the second movie's audio stops at once), but that is unchecked.
- Disk-driver capture with the fix (`build/mvehang/fix-noesc/audio.raw` of that task's worktree, S16 stereo): 0 % samples at full scale, RMS per second up to ~6500. No sign of 8-bit data read as 16-bit there; `Feed` still ignores `format.bits` (it always converts from `AUDIO_S16SYS`), which would matter for any 8-bit MVE.
- Latent: `SDLSoundStreamSourceHandle::Feed` waits (`SDL_Delay(5)` loop) while `fillWait` is set, even if another stream has taken the hook; only one stream is consumed at a time. A music stream that loses the hook to a movie would spin there while holding `MusicLoop::mutex`. Today `PlayMovie` calls `music->HardEnd()` first, so it was not seen.

## Approach
1. With the user's OK (audible), play the IWD intro on `pr-sdl-movie-hang-install` with a real device under SDLAudio and OpenAL; ask whether it is still loud or choppy.
2. If so, compare captures (disk driver vs OpenAL Soft's wave writer) for gaps (underruns) and level.
3. Consider making `Feed` give up when `MixCallbackState::handle != this`, as a separate upstream PR if it is worth it.
4. Pre-existing findings of the hang PR's `/code-review medium` (2026-12-04), same area, for that PR: `fillWait` is a plain `bool` written by one thread and spun on by another (make it `std::atomic<bool>`); `Stop` (no `mixMutex`) can interleave with `Reclaim` (under `mixMutex`) on the music thread, leaving `fillWait = true` with no hook owner, so `Feed` spins while holding `MusicLoop`'s mutex; `Pause`/`Resume` call the global `Mix_PauseMusic`/`Mix_ResumeMusic` for any stream (check whether they affect a `Mix_HookMusic` hook at all). A unit test for the hook hand-over would need SDL_mixer opened.

## Closed (user, 2026-12-06)
Rejected: on the user's real device the IWD intro movies played with no choppy or loud audio on either the before or the after build (two runs, SDLAudio), so there is nothing to reproduce.
