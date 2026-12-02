---
type: task
title: 'Upstream PR: music streams ignore the file''s channel count (mono plays 2x fast)'
description: 'GemRB MusicLoop::Load hard-codes 2 channels for every music stream, so a mono WAV/OGG music file plays at double speed, an octave high. Use the reader''s channel count (guarding against the "garbage" the comment mentions) and submit it to gemrb/gemrb.'
status: draft
task_state: needs-user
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
A commit on `pr-music-channels` is ready to push; `task_state: needs-user` for the push and PR.

## Depends on
- Nothing.

## Waiting on the user (2026-12-02)
The user set every upstream MR task to needs-user: they take these up themselves. Workers leave it alone; reopen only when the user says so.
