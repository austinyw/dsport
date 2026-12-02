---
type: task
title: 'DS2 REQUEST 39 with a computed line'
description: 'Translate the 10 DS2 REQUEST 39 sites whose transition line comes from a local (lnum) instead of a literal.'
status: draft
task_state: open
priority: 5
size: S
depends_on: [/tasks/ds2-region-entry-speech.md]
touches: [tools/translate/actions.py]
tags: [audio, ds2, translation]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-02T12:00:00Z
---

# DS2 REQUEST 39 with a computed line

## Goal
The DS2 exits whose Dregoth line is held in a local also play it: `REQUEST 39, gname[8], lnum[k], lnum[k]` in GPL 15, 137, 163 (5 sites), 218, 269, 310 and 313 now give the TODO "TRANSITION_LINE with a computed line".

## Context
- [Translator internals](/translation/translator-internals.md), "REQUEST codes" row 39; [Area transition screens](/engine/area-transition-screens.md) for what the request does.
- Literal ids already map to `PlaySoundNotRanged("INTRn")` (`actions.map_action`).

## Approach
Look at how each chunk sets that `lnum` (probably a fixed value per branch, or a table/RAND pick). If the value set is small and known, branch on it (one `PlaySoundNotRanged` per value, as other computed values are split); if it comes from an argument or the caller, pass it as a global. Leave a TODO only where it cannot be known.

## Done when
The DS2 translation report shows no "TRANSITION_LINE with a computed line" TODO, or each remaining one is explained in the task result.

## Depends on
- [ds2-region-entry-speech](/tasks/ds2-region-entry-speech.md)
