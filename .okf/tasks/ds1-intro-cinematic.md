---
type: task
title: 'DS1: the intro cinematic from CINE.GFF'
description: 'The port plays none of DS1''s intro (CINE.GFF BMA 2-12 animations, ACF 1-13 sequences, BMP 1-12 stills and text cards, CSEQ 1000 music). Decode the ACF sequences and play the intro on the start menu / a new game, as cinematics.ds2 does for DS2.'
status: draft
task_state: done
depends_on: []
verify_none: Original playback check and format notes only, no game changes.
parent: ds1-decree-scroll
priority: 6
size: L
touches: [.okf/reference/ds1-captures.md]
tags: [ds1, cinematics]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-13T00:00:00Z
---

**Opened (agent, 2026-12-13):** follow-up of [ds1-decree-scroll](/tasks/ds1-decree-scroll.md).

## Original playback check

Original GOG DOSBox recording: `C:\Users\austi\Videos\2026-12-17 00-07-23.mp4` (165.9 s, recorded 2026-12-17). It shows the title card, starfield, and story scroll before the first menu (menu visible at about 1:53); after START GAME, the decree appears (about 1:57) and play reaches the arena (about 2:20). The user confirms they chose START GAME at the menu. The video does not include a full idle cycle, so it does not establish whether credits appear while idle. Frame samples and limits are recorded in [ds1-captures](/reference/ds1-captures.md).

Result — [bank layout, palette proof, wait operands, and observed GOG order](/reference/ds1-captures.md) decoded from CINE.GFF and the recording. The intro scroll precedes the menu; START GAME leads to the decree and then the arena. Idle credits and exact frame/hold timings remain unmeasured. ACF records describe individual clips, CSEQ is music, and the DSUN.EXE string check found resource tags but no playlist. Implementation is scoped in [ds1-intro-playback](/tasks/ds1-intro-playback.md).

## Goal
DS1's intro lives in `E:\games\Dark Sun\CINE.GFF`: BMA 2-12 (animated pages; BMA 8 frame 0 is the "The once lush and beautiful world of Dark Sun ..." text on a red scroll, BMA 9 the decree), ACF 1-13 (sequence scripts; ACF 13 lays the credit BMPs 14-20 over the blank parchment BMP 13), BMP 1-12 (intro stills and text cards), PAL 1-10, CSEQ 1000 and GSEQ/LSEQ/PSEQ 26-29 (music). The port shows only the decree page (ds1-decree-scroll, `cinematics.ds1_decree`) and the title card (BMP 3).

## Do
- Decode the ACF format (frame order, holds, which PAL each page uses: the decree needed PAL 10 plus seal colours no PAL holds, so palettes may be built or cycled at run time, see DSUN.EXE).
- Write the intro as a TextScreen sequence (or MVE) and play it where the original does (before the menu and/or after START GAME), skipped by SkipIntroVideos; fold the decree page into it if the order demands.
- Prove it with a scenario (DSSHOWINTRO, as ds2_intro / ds1_decree).

## Justification
The decree task found the whole intro unported; DS2's intro is already played (ds2-intro-cinematic), DS1's is not. Compare captures in `ref/captures/ds1-gog-2026-12-04` (004 menu, 005 decree, 006 arena).
