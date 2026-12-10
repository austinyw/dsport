---
type: task
title: 'DS2 PCs: show the full-figure picture DS2 uses instead of a D2Pnnn face'
description: 'DS2 gives its PCs no face portrait (party list: standing figure, inventory: full-figure picture). Find that figure art in RESOURCE.GFF and decide with the user whether DS2 PCs wear it (or a face) as their GemRB portrait.'
status: draft
task_state: done
parent: ds2-roster-party-portraits
priority: 6
size: M
depends_on: []
touches: [gemrb/pregens/parties_ds2.txt, tools/portraits.py]
tags: [ds2]
verify: [ds2_new_game]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-05T00:00:00Z
---

# DS2 PCs: show the full-figure picture DS2 uses instead of a D2Pnnn face

**Opened (agent, 2026-12-05):** follow-up of [ds2-roster-party-portraits](/tasks/ds2-roster-party-portraits.md).

## Why
RESOURCE.GFF `PORT` (the port's `D2Pnnn`) holds only 72x72 faces of dialog speakers; checked on a contact sheet of all 178, none is a default party member. DS2 shows its PCs only as the small standing figure in the party list (the port already uses DS2's OJFF 300-313 party figures for this) and a full-figure picture on the inventory's paper sheet (captures `dsun_011`-`015`, [DS2 screen captures](/reference/ds2-captures.md)). So `parties_ds2.txt`'s `portrait` values are still the port's picks.

## Do
- Find the inventory's full-figure pictures in DS2's RESOURCE.GFF (BMP or another chunk type; per race and sex like the OJFF figures, or per PC?).
- Ask the user (needs-user step): should a DS2 PC's GemRB portrait be that figure (cut to the portrait sizes), or a D2Pnnn face picked by the port?
- Apply the answer to `parties_ds2.txt` and the DS2 chargen portrait list.

## Done when
The DS2 default party's portraits are the user's choice, and the file header says where they come from.

## Findings (agent, 2026-12-06)
- **The figure art**: DS2 RESOURCE.GFF `BMP ` 20000-20013, one frame each, 76x106 (20002 69x83 and 20003 45x100: the dwarves, on black), palette PAL 1000. Each is the figure standing on the torn paper sheet, so it already carries the paper background and burnt edges. 14 pictures in the OJFF 300-313 order: human M, F, dwarf M, F, elf M, F, half-elf M, F, half-giant M, F, halfling M, F, mul M, thri-kreen. One picture per race and sex, not per PC. Checked against capture `dsun_012` (Gerakis, half-giant M = BMP 20008, same pose, blades and loincloth).
- The default party would wear: Ar'Anda (elf F) 20005, Terrannus (human M) 20000, Thy'rokh (thri-kreen) 20013, Gerakis (half-giant M) 20008.
- The port's portraits are square (`tools/portraits.py` SIZES: 72x72 PORT faces at 3x/2x/1x = 216/144/72); the figure is 76x106 (portrait-shaped, about 0.72 wide to 1 high).
- Preview (main checkout, not committed): `work/ds2-pc-figure-portraits/preview.png` puts each member's current face next to option A (whole figure, 3x) and option B (square cut of the top 76x76, 3x); `work/ds2-pc-figure-portraits/bmp20000-20013.png` is a contact sheet of all 14.
- Side finding: the current faces D2P004/D2P005 come out with cyan skin (built `build/ds2/override/D2P005L.bmp` centre pixel (0,228,228)): the PORT faces drawn with RGN001 PAL 1 look wrong. Filed [ds2-face-portrait-palette](/tasks/ds2-face-portrait-palette.md).

## Answer (user, 2026-12-07)
"a face. your model should be determined by your race/class/sex, but you should still be able to pick your face no matter what, even if it is incongruous."
- A DS2 PC's GemRB portrait is a **face** (D2Pnnn), not the full-figure picture.
- The figure/model (the sprite in the world) follows the PC's race, class and sex.
- Character creation lets the player pick **any face**, whatever the race, class or sex: no filtering of the face list.

## Open questions for the user (answered above)
1. Should a DS2 PC's GemRB portrait be the figure (BMP 20000-20013 by race and sex), or stay a D2Pnnn face picked by the port?
2. If the figure: whole figure (option A, a non-square portrait, needs a check that the darksun portrait buttons take it) or a square top cut (option B)?
3. Should the DS2 chargen portrait list then offer only the 14 figures (one per race/sex, as DS2 does), or the figures plus the faces?

## Result (agent, 2026-12-10)
Done as the user answered: faces, not figures. `parties_ds2.txt` now gives the default party faces picked from a contact sheet of all 178 PORT faces to match each DS2 figure: Ar'Anda D2P043 (red hair, F), Terrannus D2P116 (purple headband, M), Gerakis D2P037 (bald, heavy brow, M), Thy'rokh D2P066 (PORT has no thri-kreen face; its non-human faces are lizard/serpent heads, 066 is the nearest yellow head with large dark eyes). The old picks 004/005 were cyan jann faces. The file header now says where the faces come from. The chargen Portrait & Name screen already lists every face (All/DS1/DS2 filters only, no race/sex filter: `DSCharGenScreens.OpenPortraitName`), and the PC models already follow race and sex (pc-animation, ds2-party-figures), so nothing else needed changing. Scenario `ds2_new_game` now checks the four portraits (L and S).
