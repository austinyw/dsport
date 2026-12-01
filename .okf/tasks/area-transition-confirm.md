---
type: task
title: 'Confirm what DS1/DS2 show and play on a region change'
description: 'Check by ear and eye the static findings: SPCHnn = region nn entry line in DS2, BMP 11004/PAL 1002 as the DS2 picture, and what DS1 shows.'
status: draft
task_state: needs-user
priority: 3
size: S
depends_on: [/tasks/area-transition-screens.md]
touches: [.okf/engine/area-transition-screens.md]
tags: [art, audio, ds1, ds2]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-11-28T20:00:00Z
---

# Confirm what DS1/DS2 show and play on a region change

## Goal
Turn the hypotheses in [Area transition screens](/engine/area-transition-screens.md) into facts before building on them.

## Answers so far (user, 2026-12-01)
- Q2 picture: yes, the clawed hand with the orb. The orb does not move; a progress bar moves left to right along the bottom and fills the orb as it loads.
- Q3 DS1: nothing is shown; DS1 is less featureful than DS2.
- Q4 timing: the original waits until the line ends, which is very tedious going back and forth.
- Q1 speech: open. The user notes that a set of the lines are all spoken by Dregoth; they are listening to the WAVs (`extract\ds2\sound\spchN.wav`) to say which ids are region lines and which are Dregoth's.

## Questions for the user
1. DS2: when you enter a region, is the line you hear the matching `SPCHnn.VOC` (nn = region id in decimal, e.g. RGN032 = 50)? Converted samples SPCH50/52/53/60 (region lines?) and SPCH71/200 (dialog lines?) can be played as WAV.
2. DS2: is the transition picture the clawed hand holding an orb (`BMP` 11004 with `PAL` 1002)? Does the orb glow or move?
3. DS1: what does the screen show during a region change (a picture, the map, or just a blank/frozen view)? A screenshot settles it.
4. Do the lines block play in DS2 (wait until the speech ends) or play over the new region?

## Approach
The user answers from their own play, or a DOSBox run with a screenshot during a TELEPORT. Write the answers into the concept and adjust the follow-up tasks.

## Done when
The concept states each point as confirmed or corrected.

## Depends on
- [area-transition-screens](/tasks/area-transition-screens.md)
