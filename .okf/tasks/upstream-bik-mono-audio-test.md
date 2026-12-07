---
type: task
title: 'Test the mono Bink audio fix and draft its PR'
description: 'Once the user supplies a mono Bink sample, confirm the failure on upstream master and the fix on pr-bik-mono-audio (both audio backends), then write the issue and PR drafts and a -submit task.'
status: draft
task_state: rejected
parent: upstream-bik-mono-audio
priority: 9
size: S
depends_on: [/tasks/upstream-bik-mono-audio.md]
touches: [gemrb-wt/pr-bik-mono-audio]
tags: [gemrb, upstream, audio, movies, claude-only]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-05T00:00:00Z
---

# Test the mono Bink audio fix and draft its PR

**Dropped (user, 2026-12-06):** no mono Bink sample exists to test with, and the port makes no Bink files; see [upstream-bik-mono-audio](/tasks/upstream-bik-mono-audio.md).

## Goal
The mono Bink fix (`e21ba1342` on `pr-bik-mono-audio`) is shown to work on a real mono file, and its PR texts are ready.

## Context
- Fix and reasoning: [upstream-bik-mono-audio](/tasks/upstream-bik-mono-audio.md). Waits for the user's mono sample (its "Open questions").
- Test method (demo game copy, `movies/<resref>.mve`, hidden desktop, OpenAL wave writer / SDL disk driver, compare with ffmpeg's decode): [upstream-bik-rdft-channels](/tasks/upstream-bik-rdft-channels.md), "Progress".

## Steps
1. On upstream master, play the mono sample: expect a hang or silence on the first audio packet; record what happens.
2. Build `pr-bik-mono-audio` (MSVC needs `-DHAVE_LDEXPF=1`), play it on OpenAL and SDL audio, compare with ffmpeg; also replay a stereo sample to check no regression.
3. Write `D:\Downloads\gemrb\pr-text\issue-bik-mono-audio.md` and `pr-bik-mono-audio.md`, run `/code-review medium` on the branch, and file the `-submit` task.

## Done when
Mono plays correctly with the fix on both backends, drafts written, `-submit` task filed.
