---
type: task
title: 'Ultrawide resolutions (21:9 and wider)'
description: 'The game works on an ultrawide monitor (e.g. 2560x1080, 3440x1440); the user plays on one.'
status: draft
task_state: open
priority: 2
size: S
depends_on: [/tasks/widescreen.md]
touches: [gemrb/GUIScripts/darksun/, tools/build_game.py]
tags: [display, gui]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-11-27T16:30:00Z
---

# Ultrawide resolutions (21:9 and wider)

## Goal
As widescreen, at 21:9 (and 32:9 if cheap): area view, scrolling at map edges and GUI placement all correct. Areas narrower than the screen must not show garbage beyond the map.

## Context
- Follows [widescreen](/tasks/widescreen.md), which adds the resolution option and fixes window placement.
- The user's own monitor is ultrawide: ask for its exact resolution and have them check the result.

## Approach
1. Run the widescreen screenshot set at 2560x1080 and 3440x1440.
2. Check areas smaller than the view (the viewport clamps to the map) and edge scrolling.

## Done when
Screenshots at 21:9 look right and the user has confirmed on their monitor (`needs-user` for that check).

## Depends on
- [widescreen](/tasks/widescreen.md)
