---
type: task
title: 'Portrait gender tags'
description: 'Fill the GENDER column of pictures.2da for the 290 DS1/DS2 portraits so chargen can offer male and female sets.'
status: draft
task_state: open
priority: 5
size: S
depends_on: [/tasks/ds-portraits.md]
touches: [tools/portraits.py]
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
