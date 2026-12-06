---
type: task
title: 'DS2 D2Pnnn faces: some come out cyan-skinned with RGN001 PAL 1'
description: 'tools/portraits.py draws DS2 PORT faces with RGN001 PAL 1; D2P004 and D2P005 show cyan skin. Find the palette DS2 draws its dialog faces with and use it.'
status: draft
task_state: proposed
parent: ds2-pc-figure-portraits
priority: 5
size: S
depends_on: []
touches: [tools/portraits.py]
tags: [ds2]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-06T00:00:00Z
---

# DS2 D2Pnnn faces: some come out cyan-skinned with RGN001 PAL 1

**Opened (agent, 2026-12-06):** follow-up of [ds2-pc-figure-portraits](/tasks/ds2-pc-figure-portraits.md).

## Why
`tools/portraits.py` writes DS2's 178 PORT faces with `RGN001.GFF` `PAL 1`. D2P004 (Terrannus's current pick) and D2P005 (Ar'Anda's) come out with cyan skin and hair shading (built `build/ds2/override/D2P005L.bmp`, centre pixel (0,228,228)); D2P006 and D2P030 look natural. The faces likely use palette entries a region or the dialog window sets (DS1 region palettes differ at 80-127 and 224-239, [Dark Sun data formats](/reference/dark-sun-data-formats.md)).

## Do
- Count which palette indexes the cyan faces use, and compare them with RESOURCE PAL 1000 and other DS2 PAL chunks (RESOURCE has 20).
- Check a DS2 capture of a dialog with a face, if one exists, for the right colours.
- Write the faces with the palette DS2 uses for them.

## Done when
A contact sheet of all 178 DS2 faces shows natural skin colours, and the palette choice is recorded in the data-formats page.
