---
type: task
title: 'Ultrawide resolutions (21:9 and wider)'
description: 'The game works on an ultrawide monitor (e.g. 2560x1080, 3440x1440); the user plays on one.'
status: draft
task_state: done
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

## Outcome (2026-11-28)
- No code change needed: `widescreen` passes at 2560x1080, 3440x1440 and 5120x1440 (`harness.py widescreen --res WxH`; its aspect check is now "16:9 or wider"). The store, inventory and Esc menu are centred, and the area beyond the map or its explored part is black (no garbage).
- The dialog panel stays capped at 2560 wide, centred (user's choice, 2026-11-28): a full-width 5120 panel was tried, and it made text lines about 5000 px long.
- The user's desktop is 5120x1440 (32:9). In windowed mode at 5120x1440 the window is clamped to 5120x1416 (the desktop has no room for the title bar); fullscreen does not have this.
- At 1:1 everything is small at 1440 px high; making the GUI bigger is [installer-resolution-default](/tasks/installer-resolution-default.md) (a lower logical resolution that SDL stretches).
- Left for the user: check it on their monitor (`needs-user`).
- **Done (2026-12-01):** after the fix the user opened the store at 5120x1440: "the shop works!", "looks good". Buying was not tried (no gold); the leftover marks they saw on a second visit are [store-selection-reset](/tasks/store-selection-reset.md).
- User's recheck (2026-12-01, fullscreen 5120x1440, fresh build, D1RG1A 6144 wide): horizontal scrolling works; the dialog with Jark works. The store did not open: the End dialog button was hidden under the panel at every screen size, fixed in [ultrawide-store-missing](/tasks/ultrawide-store-missing.md). Still open for the user: look at the store window at 5120x1440 once main has that fix.
- User's check (2026-12-01, fullscreen 5120x1440, on a stale build without the `DSP<w>` panels): everything centred, small but playable; vertical scrolling works, horizontal does not. Expected: the start area D1RG2A is 3008x2240, narrower than 5120 (most areas are 6144 wide). Store panels not checked. Still to recheck on a fresh build: the dialog panel (2560 wide, centred) and horizontal scrolling in a 6144-wide area.
