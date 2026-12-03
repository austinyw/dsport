---
type: task
title: 'Upstream PR: SDL audio backend hangs GemRB during IWD intro movies'
description: 'With AudioDriver=SDLAudio on a real sound device, GemRB stops responding during Icewind Dale''s intro movies (MVE) when Esc is pressed, and the movie audio is loud and choppy. Same on upstream master with and without pr-music-channels. Find the deadlock and fix it.'
status: draft
task_state: open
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
A commit on `pr-sdl-movie-hang` is ready to push; `task_state: needs-user`.
