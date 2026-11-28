---
type: task
title: 'Dark Sun fonts'
description: 'Use the Dark Sun fonts in GemRB: convert the original FONT resources to a format GemRB reads (BAM fonts or TTF), or find existing ones (https://gemrb.org/Fonts.html).'
status: draft
task_state: done
priority: 2
size: M
depends_on: []
touches: [tools/fonts.py, gemrb/GUIScripts/darksun/]
tags: [gui, fonts, conversion]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-11-27T16:30:00Z
---

# Dark Sun fonts

## Goal
The game's text (dialog, menus, floating text, journal) uses fonts that look like Dark Sun's, made from the game's own font data where possible.

Result (2026-11-27): the games' only font (RESOURCE.GFF FONT 100) becomes DSFONT.bam at 2x in Stage A (`tools/fonts.py`); `gemrb/override/fonts.2da` maps NORMAL, FLOATTXT, NUMBER, INFOFONT and TOOLFONT to it (INITIALS stays Eadui). The pause menu's labels were shortened to fit. 42/42 scenarios pass.

## Context
- GemRB font support: https://gemrb.org/Fonts.html (BAM bitmap fonts, TTF through the TTF importer, `fonts.2da`).
- Dark Sun stores its fonts as `FONT` resources in the RES archives ([Dark Sun data formats](/reference/dark-sun-data-formats.md)); their exact layout (glyph widths, height, palette) is still to be worked out.
- Related: [dialog-window-look](/tasks/dialog-window-look.md), which compares the dialog window with the original.

## Approach
1. Dump the FONT resources and decode one (render all glyphs to a PNG to check).
2. Convert each to a BAM font (one frame per glyph, as GemRB expects) in a new `tools/fonts.py`, called by the build.
3. Map them in the darksun `fonts.2da` and the GUIScripts.

## Done when
Screenshots of a dialog and a menu show the Dark Sun fonts, and the full suite passes.

## Depends on
- Nothing.
