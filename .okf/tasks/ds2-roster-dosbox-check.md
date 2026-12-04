---
type: task
title: 'DS2 roster: check in DOSBox which party a new game offers and which portraits it shows'
description: 'The shipped CHARSAVE.GFF roster stores no portrait id and no party grouping the port can read. Starting a new DS2 game in DOSBox answers both: does DS2 offer a pre-made party (which four of the ten) or only chargen, and which portrait each roster member wears.'
status: draft
task_state: done
priority: 6
size: S
depends_on: []
touches: []
tags: [ds2]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-03T00:00:00Z
---

# DS2 roster: check in DOSBox which party a new game offers and which portraits it shows

**Opened (agent, 2026-12-03):** follow-up of [ds2-roster-fidelity](/tasks/ds2-roster-fidelity.md). The work that waits for the answer: [ds2-roster-party-portraits](/tasks/ds2-roster-party-portraits.md).

## User answer (2026-12-03, DOSBox)
A new DS2 game's **Create party starts empty**. If the player leaves it empty and starts the game, DS2 gives **default characters**. So DS2 offers no choice among pregen parties: there is one default party, used only when the player makes none. Which characters and portraits make up that default party is still unknown; [ds2-roster-party-portraits](/tasks/ds2-roster-party-portraits.md) takes it from here.

## Questions for the user (answered above)
1. In DOSBox, start a new Dark Sun 2 game. Does it offer a ready-made party (which four of Frin'kal'kan, Bzz'klkd'ng, Clk'whrr, Meggyn, Zontorra, Borzak, Ar'Anda, Terrannus, Thy'rokh, Gerakis), a pick from the ten, or only character creation (and import)?
2. For each roster member you can see: which portrait does it wear (a screenshot of each is enough; the agent matches it to `D2Pnnn`)?

## What was tried (agent, 2026-12-03)
- The 66-byte character record and the combat block hold no portrait id: the bytes in the 1..178 range are PSP (combat +2 = record +12) and the party slot. Combat +31 is 0 for all ten (1..6 on the joinable NPCs 29-33, 50-53).
- Combat +4 (0..3) looks like a party slot and combat +6 (0x8015..0x801a) like a handle, but they don't split the ten into parties of four: slot 0 Borzak, Terrannus; 1 Zontorra, Thy'rokh, Gerakis; 2 Frin'kal'kan, Bzz'klkd'ng, Meggyn; 3 Clk'whrr, Ar'Anda.
- DSUN.EXE names `CHARSAVE.GFF` only in its file errors; there is no pregen/roster string.
