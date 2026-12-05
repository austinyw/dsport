---
type: task
title: 'DS2 PCs: show the full-figure picture DS2 uses instead of a D2Pnnn face'
description: 'DS2 gives its PCs no face portrait (party list: standing figure, inventory: full-figure picture). Find that figure art in RESOURCE.GFF and decide with the user whether DS2 PCs wear it (or a face) as their GemRB portrait.'
status: draft
task_state: proposed
parent: ds2-roster-party-portraits
priority: 6
size: M
depends_on: []
touches: [gemrb/pregens/parties_ds2.txt, tools/portraits.py]
tags: [ds2]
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
