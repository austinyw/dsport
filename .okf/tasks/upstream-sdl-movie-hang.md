---
type: task
title: 'Upstream PR: SDL audio backend hangs GemRB during IWD intro movies'
description: 'With AudioDriver=SDLAudio on a real sound device, GemRB stops responding during Icewind Dale''s intro movies (MVE) when Esc is pressed, and the movie audio is loud and choppy. Same on upstream master with and without pr-music-channels. Find the deadlock and fix it.'
status: draft
task_state: rejected
priority: 7
size: M
depends_on: [/tasks/upstream-music-channels.md]
touches: [gemrb-wt/pr-sdl-movie-hang]
tags: [gemrb, upstream, audio, movies, sdl, claude-only]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-02T23:30:00Z
---

# Upstream PR: SDL audio backend hangs GemRB during IWD intro movies

**Upstream workflow (user decision, 2026-12-01):** as in [GemRB upstream MR conventions](/reference/gemrb-upstream-mrs.md).

## Goal
IWD's intro movies play and can be skipped with Esc under the SDL audio backend, with clean sound.

## Context
- Found 2026-12-02 while the user listened to IWD with [upstream-music-channels](/tasks/upstream-music-channels.md)'s build: the SDL run "crashed"; Windows logged it as Application Hang 1002 (twice, `pr-music-channels-install`).
- Reproduced on a hidden desktop (scratch script, IWD classic GOG, `SkipIntroVideos=0`, Esc posted at 4/8/12/16 s, `SendMessageTimeout` to the window): **hung on both** `pr-music-channels-install` and the baseline `pr-bcs-upstream-patch-install` (upstream a6e366082, no audio changes). Log ends at `Found 'WOTC.mve'` (second movie). Not hung: same runs with SDL's disk audio driver (no Esc), and the menu music without movies on the real device. OpenAL is not affected as far as tested.
- The user heard the baseline's movie audio as "loud and choppy".
- Suspects: `SDLSoundStreamSourceHandle::Feed` spins (`SDL_Delay(5)` loop) while the ring buffer is full and `fillWait` is set, holding up the movie thread; Stop/Esc may clear the consumer without releasing it, or the MVE player waits on the audio while the main thread waits on the player. MVE IWD audio format: check `MVEPlayer.cpp` ~127 (channels, bits, rate) — 8-bit audio would also explain loud noise (SDL Feed assumes 16-bit, see the review notes in upstream-music-channels).

## Approach
1. Reproduce without sound reaching the user: SDL with a real device is needed for the hang (disk driver did not hang) — ask the user before audible runs, or find a silent real device (e.g. `SDL_AUDIODRIVER=directsound` to a muted/virtual output).
2. Attach a debugger / dump the hung process (`.pdb` files are in the install) and read the thread stacks.
3. Fix, test both IWD movies with and without Esc on SDL and OpenAL.

## Done when
A commit on `pr-sdl-movie-hang` is ready to push, reviewed with `/code-review medium`, lint-clean, with the issue and PR texts in `D:\Downloads\gemrb\pr-text\`; the push and opening go to [upstream-sdl-movie-hang-submit](/tasks/upstream-sdl-movie-hang-submit.md) ("Who does what" in [GemRB upstream MR conventions](/reference/gemrb-upstream-mrs.md): the work task ends `done`).

## Outcome (2026-12-04)
- **Cause:** `Interface::PlayMovie` does `moviePlayer = gamedata->GetResourceHolder<MoviePlayer>(...)` while the previous movie's player is still held, so the new `MVEPlayer`'s stream is constructed first and claims the single `Mix_HookMusic` callback (`Reclaim` sets `MixCallbackState::handle`); then the old player is destroyed and its stream's `Stop` set the handle to `nullptr` unconditionally. The new stream is never consumed, its ring buffer fills, and `Feed` spins in its `SDL_Delay(5)` loop on the main thread forever. Not Esc-related: the baseline also hangs at `WOTC.mve` without Esc.
- **Silent repro:** SDL's disk driver does hang here, with and without Esc (the Context's earlier disk run that did not hang was not reproduced; its setup is unknown). Scratch script `build/mvehang.py <install> <tag> [esc secs|none] [driver]` in this task's worktree: hidden desktop, `SDL_AUDIODRIVER=disk`, Esc posts, `SendMessageTimeout` check for 30 s. Baseline `pr-drmtxt2-upstream-mr-install` (master + an unrelated text fix): HUNG with and without Esc, log ends at `WOTC.mve`.
- **Fix:** commit `01faf883d` on `pr-sdl-movie-hang` (upstream/master 722720dd5): `SDLSoundStreamSourceHandle::Stop` clears the handle and calls `Mix_HaltMusic` only if `MixCallbackState::handle == this`.
- **Tests:** fixed build responsive with and without Esc; logs reach `INTRO.mve`, the Esc run reaches the main menu GUI (`GUIERR2B`); capture has audio past the first movie and 0 % full-scale samples. Unit tests: 280 passed, 2 known VFS failures. `upstream_check.py lint`: 0 findings; clang-format 17 clean.
- **`/code-review medium`** (4 findings): no bug in the change; 3 pre-existing (non-atomic `fillWait`, `Stop`/`Reclaim` race, global `Pause`/`Resume`) and 1 nit (no unit test: needs SDL_mixer opened) kept out of this PR to keep it to the hang, recorded in the follow-up below.
- **Loud and choppy:** not explained by this; follow-up [upstream-sdl-movie-audio-quality](/tasks/upstream-sdl-movie-audio-quality.md) (needs an audible check), which also notes the latent `Feed` spin for a stream that lost the hook.

Reopened (user, 2026-12-05): not pushed until the bug and the fix are verified for real, per "Everything verified for real" in [GemRB upstream MR conventions](/reference/gemrb-upstream-mrs.md). Check the evidence above against it: reproduce on a stock setup through the shipped code path with the real trigger, show the fix on that same path (before and after), record both here, rebase onto current upstream/master and rerun `tools/upstream_check.py lint`. If it cannot be verified, set `needs-user` asking for what is missing, or close it. Known gap: Confirm on a real audio device with the user (stock IWD, SDLAudio), not only the hidden-desktop scratch run.

## Re-verification (2026-12-05)
- **Rebased** `pr-sdl-movie-hang` onto upstream/master `e4bb74900`: fix is now `fea6e95da` (signed, `G`). `upstream_check.py lint`: 0 findings.
- **Before/after on the same path:** same build tree, `SDLAudio.cpp` reverted for "before" (kept as `gemrb-build\pr-sdl-movie-hang-before-install`), fixed as `gemrb-build\pr-sdl-movie-hang-install`. Stock IWD (GOG, `D:\GOG Galaxy\Games\Icewind Dale Complete`), `AudioDriver=SDLAudio`, `SkipIntroVideos=0`, SDL's `disk` audio driver, launched from the install dir, `SendMessageTimeout` check for 40 s (scratch script `build/mvehang.py` in this task's worktree, visible desktop):
  - before, no Esc: HUNG at 23 s (twice), movies reached `BISLOGO`, `WOTC`; before, Esc at 4/8/12/16 s: HUNG at 15 s, same movies.
  - after, no Esc (three runs) and with Esc: RESPONSIVE for 40 s, movies `BISLOGO`, `WOTC`, `INTRO`.
- **Still open (the known gap):** the real sound device. The disk driver is a stock SDL driver and goes through the same `Mix_HookMusic` path, but the user asked for the bug and fix on a real device, and those runs are audible, so they wait for the user.

## Questions for the user
1. Run the real-device check (stock IWD, SDLAudio, your speakers), one line each in PowerShell:
   `& D:\Downloads\gemrb\iwd-musictest\sdl-movie-hang.ps1 before` and then `... sdl-movie-hang.ps1 after`.
   Expected: **before** stops responding at the second movie (WOTC logo), with or without Esc; **after** plays on to the intro (or Esc reaches the main menu). Logs go to `iwd-musictest\sdl-movie-hang-<build>.log`.
2. If both match: set this task `done` (evidence above plus your run) and the `-submit` task takes over. If "before" does not hang on the real device, the PR text must drop the real-device claim or the task closes. The "loud and choppy" audio stays in [upstream-sdl-movie-audio-quality](/tasks/upstream-sdl-movie-audio-quality.md).

## Real-device run (user, 2026-12-06)
The user ran `sdl-movie-hang.ps1 before` and `after` on their speakers: both play fine. So "before" does not hang on the real device; only SDL's disk driver reproduces the hang. Per question 2 above, the PR must not claim a real-device hang, or the task closes. The commit message already claims only the disk driver; the issue and PR texts in `D:\Downloads\gemrb\pr-text\` must be checked the same way. Waiting for the user: submit with the disk-driver evidence only, or close.

## Closed (user, 2026-12-06)
Rejected: the user ran `before` and `after` on their speakers a second time, with no hang or blip on either, so the bug is not met on a real device and there is no PR. [upstream-sdl-movie-hang-submit](/tasks/upstream-sdl-movie-hang-submit.md) is closed too; branch `pr-sdl-movie-hang` is left unpushed.
