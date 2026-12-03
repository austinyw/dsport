---
type: task
title: 'DS2 REQUEST 39 with a computed line'
description: 'Translate the 10 DS2 REQUEST 39 sites whose transition line comes from a local (lnum) instead of a literal.'
status: draft
task_state: done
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

**Result (2026-12-02):** done. The 10 sites (GPL 15, 137, 163 ×5, 269, 310, 313; not 218) set `lnum` to a constant per branch or to `RAND(m) + c`. `core.set_alternatives` now splits `RAND(m) ± c` like a bare RAND, and up to 24 ways when a REQUEST 39 reading the variable comes next (GPL 313's `RAND(6) + 29`), so each path plays its own `INTRn`. A scratch DS2 translation (dialogs, then scripts; an untracked script with the item map stubbed, since DS2 has no IT1R) shows no "computed line" TODO and plays INTR8, 26-27, 29-35, 37 and 39-41. The exit handlers (e.g. GPL 15@0x0001) are not covered, because only `build_game` attaches them and DS2 has no build yet, but their shapes are the same as the verified ones. On DS1, small `RAND(m) + c` sets (GPL 98, 176, ...) now split instead of being TODO; this moved the D1RG0B cinematic block from resume point 10 to 13 (`cinematic_screen` updated). `harness.py --all`: 104/106 in the full run; `party_member_vanishes` passed on a serial rerun (flaky), and `cinematic_screen` passed once updated. Still open: the first-visit bit test (`gnum[23] & 256`) is assumed true, so only the fixed line plays ([ds2-intro-bit-flags](/tasks/ds2-intro-bit-flags.md)).

## Context
- [Translator internals](/translation/translator-internals.md), "REQUEST codes" row 39; [Area transition screens](/engine/area-transition-screens.md) for what the request does.
- Literal ids already map to `PlaySoundNotRanged("INTRn")` (`actions.map_action`).

## Approach
Look at how each chunk sets that `lnum` (probably a fixed value per branch, or a table/RAND pick). If the value set is small and known, branch on it (one `PlaySoundNotRanged` per value, as other computed values are split); if it comes from an argument or the caller, pass it as a global. Leave a TODO only where it cannot be known.

## Done when
The DS2 translation report shows no "TRANSITION_LINE with a computed line" TODO, or each remaining one is explained in the task result.

## Depends on
- [ds2-region-entry-speech](/tasks/ds2-region-entry-speech.md)
