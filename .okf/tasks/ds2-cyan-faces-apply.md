---
type: task
title: 'DS2 cyan faces: apply the user''s choice (keep, recolour, or re-pick Terrannus/Ar''Anda)'
description: 'After ds2-face-portrait-palette''s questions are answered: recolour the cyan-ramp DS2 faces, or tag them X and give Terrannus and Ar''Anda natural-skinned faces.'
status: draft
task_state: rejected
rejected_reason: 'The cyan faces are jann and meant to look that way (user, 2026-12-07): nothing to apply'
parent: ds2-face-portrait-palette
priority: 5
size: S
depends_on: [tasks/ds2-face-portrait-palette.md]
touches: [tools/portraits.py, tools/portrait_genders.txt, gemrb/pregens/parties_ds2.txt]
tags: [ds2]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-06T00:00:00Z
---

# DS2 cyan faces: apply the user's choice

**Opened (agent, 2026-12-06):** follow-up of [ds2-face-portrait-palette](/tasks/ds2-face-portrait-palette.md), waiting on its "Questions for the user".

## Why
DS2 PORT 4, 5, 32, 35, 79, 80, 122, 142-144, 155, 156, 164 are drawn on the palette's cyan ramp (136-143) and are cyan-skinned in the original too. The port's DS2 pregens Terrannus (D2P004) and Ar'Anda (D2P005) use two of them.

## Do
- As the user answered: either recolour 136-143 (and 152-159 if used) to a skin ramp for those faces in `tools/portraits.py`, or tag them `X` in `tools/portrait_genders.txt` and pick natural-skinned faces of the right sex for Terrannus and Ar'Anda in `gemrb/pregens/parties_ds2.txt`.
- Rebuild DS2 and check a contact sheet of the built `D2P*L.bmp`.

## Done when
The built DS2 pregens show natural-skinned faces (or the user's chosen look), and the chargen list matches the answer.
