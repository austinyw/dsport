---
type: task
title: 'DSO: searchable index of the GPL script text'
description: 'Pull every string out of Dark Sun Online''s 298 GPL scripts (about 17,400 long string lines: quests, NPC dialogue, merchant houses) into a per-script text index under the gitignored extract/dso/, labelled by script and region, so the content can be grepped like work/2e-text.'
status: draft
task_state: open
priority: 7
size: S
depends_on: []
touches: [extract/dso, .okf/reference/dark-sun-online.md]
tags: [dso, research, reference]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-08T12:00:00Z
---

# DSO: searchable index of the GPL script text

**Opened (user, 2026-12-08):** from the DSO survey: Dark Sun Online is a reference only (never ported, nothing shipped), mined for ideas.

## Context
- DSO (Dark Sun Online: Crimson Sands, 1997 MMO, same GFF engine) is in `D:\Downloads\gemrb\DSO`. `extract/dso/game/` is a hard-linked view of its GFFs with `RESFLOP.GFF` linked as `RESOURCE.GFF`, so the DS1/DS2 tools run unchanged.
- `tools/gpl.py extract/dso/game/GPLDATA.GFF -o extract/dso/gpl` already disassembles all 298 GPL and 69 MAS scripts cleanly (2026-12-08). The listings hold about 17,400 lines with a string of 25+ characters (DS2: about 13,900), e.g. "Welcome to the House Inika storage facility. I am caravan master Djall.", "Old Magda has the key to caverns.", "This function may only be called from Cyclops Island (65)."
- Copyright: DSO text is third-party. Everything stays under gitignored `extract/dso/`; no DSO text goes into a commit (only the method and counts in the reference page).

## Do
1. Write the strings of each script, in order, to `extract/dso/text/gplNNN.txt` (joining the split string pieces of one message), and one `extract/dso/text/index.txt` line per message: script, region(s) it is tied to if the script says, first words.
2. Tie scripts to regions where the data allows (region ETAB/script references), else leave the region blank.
3. Add a short "GPL text" section to `.okf/reference/dark-sun-online.md` (create it if [dso-region-catalogue](/tasks/dso-region-catalogue.md) has not): how to regenerate, counts, how to search.

## Done when
`grep -ri "altaruk" extract/dso/text/index.txt` lists the Altaruk messages with their script ids, and the reference page says how to rebuild it.
