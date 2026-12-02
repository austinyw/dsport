---
type: task
title: 'Portrait gender tags'
description: 'Fill the GENDER column of pictures.2da for the 290 DS1/DS2 portraits so chargen can offer male and female sets.'
status: draft
task_state: done
priority: 5
size: S
depends_on: [/tasks/ds-portraits.md]
touches: [tools/portraits.py, tools/portrait_genders.txt]
tags: [art, chargen]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-11-26T14:40:00Z
---

# Portrait gender tags

## Goal
`tools/portraits.py` writes GENDER 1 for every row of pictures.2da. GemRB's chargen (bg2 GUICG12) splits the list at the first GENDER 2 row, so the rows need a real gender and male-first order.

## Context
- [Portraits](/tasks/ds-portraits.md), [Dark Sun data formats](/reference/dark-sun-data-formats.md) (PORT).
- No DS data says a portrait's gender; tag them by eye from contact sheets (both games), keep the tags in a small plaintext table next to the tool. Non-human faces (thri-kreen, monsters) can be marked so chargen skips them.

## Done when
pictures.2da lists male rows then female rows; a check counts both for each set.

## Depends on
- [Portraits](/tasks/ds-portraits.md)

## Outcome (2026-12-01)
- Tags live in `tools/portrait_genders.txt` (`D1P001 M` pairs; M=1, F=2, X=0). Tagged by eye from
  contact sheets of all 290 faces (DS1 112, DS2 178).
- `portraits.py` writes pictures.2da male rows, then female, then X rows, and prints per set:
  D1P 55 male / 26 female / 31 not offered; D2P 89 male / 44 female / 45 not offered. The build fails
  if a portrait has no tag or a set lacks either gender.
- X marks creatures, thri-kreen, masks, skulls, crowds and objects. bg2 GUICG12 only steps through rows
  whose GENDER equals the PC's, so GENDER 0 rows never show; an initial random pick that lands on one
  is advanced to the next matching row.
- FYI: some faces are ambiguous at 32x32 (e.g. D1P012, D1P038, D1P118, D2P082, D2P087/088, D2P118,
  D2P122, D2P130); they got a best guess. Correct a tag in the txt file and rebuild.
- Checked with `portraits.main` into a scratch folder (all 290 tagged, table order male/female/X);
  the full build and scenarios run on `finish`.
