---
type: task
title: 'Psionics: items that teach a power or raise its rank'
description: 'DS1''s power items (RDFF 1400-1499, 91F7:03D0) teach a power at rank 1 or raise a known one a rank; the port has the rank store (DSPsionics.RaiseRank) but no item that uses it.'
status: draft
task_state: in-progress
parent: psionics-power-ranks
priority: 6
size: M
depends_on: [/tasks/psionics-power-ranks.md]
touches: [gemrb/GUIScripts/darksun/DSPsionics.py, tools/items.py]
tags: [psionics, items, rules]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-12T12:00:00Z
---

# Psionics: items that teach a power or raise its rank

**Opened (agent, 2026-12-12):** follow-up of [psionics-power-ranks](/tasks/psionics-power-ranks.md).

## Why
[DS1 psionics](/gameplay/psionics.md) "Items": `RDFF` 1400-1499 (`91F7:03D0`) teach a power at rank 1, or raise a known one a rank (at most 30), with no class, discipline or count check. psionics-power-ranks added the rank store (GLOBAL `DSPR<slot>_<id>`, `DSPsionics.RaiseRank`) and the level-up raise; no item uses it, so a PC reading such an item in the port gains nothing.

## Do
- Find which DS1 (and DS2) items are power items (1400-1499) and what the port's converted items do on use today.
- On use: a new power `LearnSpell` (DSPsionics readies it), a known one `RaiseRank`; consume the item as DS1 does.

## Done when
A scenario uses a power item twice on one PC: the first teaches the power (rank 1), the second raises it to rank 2 (score +1).
