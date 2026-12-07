---
type: task
title: 'DS2 D2Pnnn faces: some come out cyan-skinned with RGN001 PAL 1'
description: 'tools/portraits.py draws DS2 PORT faces with RGN001 PAL 1; D2P004 and D2P005 show cyan skin. Find the palette DS2 draws its dialog faces with and use it.'
status: draft
task_state: done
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

## Findings (agent, 2026-12-06)
- The palette is not the cause. Each PORT chunk is PLNR with a header listing the indexes it uses (all within 96-255). In the DOSBox captures `dsun_000`, `dsun_021` and `dsun_022` (main checkout `ref/captures/ds2-gog-2026-12-04/`) the speaker/merchant face is on screen index-for-index (PORT 74, 18, 23), and the live palette's 96-255 equals the region PALs (nearest RGN032 PAL 50, total RGB distance 583 over 160 entries, all from DOSBox's 6-to-8-bit rounding: 2ce7e7 vs 2ce4e4). That palette has a cyan ramp at 136-143 (2ce7e7..004141), purple at 144-151, teal at 152-159; every DS2 region PAL and RESOURCE PAL 1000/11155-11164 have the same ramp.
- Faces with more than 15% of their pixels in 136-159: PORT 4 (37%), 5 (32%), 32, 35, 79, 80, 122, 142-144, 155, 156, 164 (cyan skin), plus the purple creature faces 124-129, 157-159 (meant). Faces 18 and 74 use none of 136-159, 23 only 3%.
- Rendered faces 4, 5, 6, 32, 79, 155 with all 20 RESOURCE PALs, RGN001 PAL 1, RGN032 PAL 50 and DS1 GPLDATA PAL 1: none gives 4/5 natural skin (1000/111xx: cyan; 1002/11009-11011/11153-4: blown out or red/gold UI palettes; DS1: noise). The cyan faces are shaded smoothly along the 136-143 ramp, so they were drawn that way: in the original they are cyan-skinned too (no capture shows PORT 4 or 5 itself).
- RGN001 PAL 1 stays the right choice; recorded in `.okf/reference/dark-sun-data-formats.md` (`PORT` bullet).

## Questions for the user
1. The cyan faces (PORT 4, 5, 32, 35, 79, 80, 122, 142-144, 155, 156, 164) are cyan in the original's palette. Keep them as they are (faithful), or recolour the 136-143 ramp to a skin ramp for these faces in `tools/portraits.py` (a port departure)?
2. If kept: should the cyan faces be tagged `X` in `tools/portrait_genders.txt` (chargen never offers them), and should Terrannus (D2P004) and Ar'Anda (D2P005) in `gemrb/pregens/parties_ds2.txt` get other faces? If so, which (or let an agent pick natural-skinned ones of the right sex)?

Follow-up waiting on the answer: [ds2-cyan-faces-apply](/tasks/ds2-cyan-faces-apply.md).

## Answer (user, 2026-12-07)
"Those are jann. They're supposed to look like that." So: 1. keep them as they are (faithful, no recolour); 2. no `X` tag (any face stays pickable in chargen, user answer of 2026-12-07 on DS2 portraits), and no re-pick needed for the pregens. RGN001 PAL 1 stays. Done; [ds2-cyan-faces-apply](/tasks/ds2-cyan-faces-apply.md) rejected (nothing to apply).
