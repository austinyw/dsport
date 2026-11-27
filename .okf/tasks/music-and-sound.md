---
type: task
title: 'Music and sound'
description: 'Convert DS music (XMI) and sound effects (VOC) and translate MUSIC/SOUND/MUSIC_LEVEL.'
status: draft
task_state: open
priority: 3
size: L
depends_on: []
touches: [tools/voc.py, tools/build_game.py, tools/translate/actions.py]
tags: [audio]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-11-24T07:51:15Z
sources:
  - id: plan-md
    resource: git:77ea09f:PLAN.md
    title: 'PLAN.md (removed; tasks moved here)'
---

# Music and sound

## Goal
Areas play their music; scripted sounds play.

## Context
dsun_music (MIT) for XMI extraction; VOC → WAV already decodes.

## Done when
A scenario hears (logs) a sound action; area songs set in ARE headers.

Note (2026-11-27, [request-codes](/tasks/request-codes.md)): REQUEST 16 (MUSIC_LEVEL, the XMIDI intensity section of the region track, 382 uses) is translated as a no-op in `actions.map_action`; map it here once areas have music (dsun-exe-reference "Music level").

## Depends on
- Nothing: this task can start now.
