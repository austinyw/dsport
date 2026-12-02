---
type: task
title: 'Support the German DS1 (Steam "Dark Sun-GER")?'
description: 'Decide whether the port should convert the German DS1 that ships on Steam, and what that would take.'
status: draft
task_state: done
priority: 7
size: M
depends_on: []
touches: [tools/install.py]
tags: [ds1, installer, localization, research]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-01T12:00:00Z
---

# Support the German DS1 (Steam "Dark Sun-GER")?

## Goal
Know whether the port accepts the German DS1 as `--source`, and if so make the converter handle it.

**Result (2026-12-02): no.** The user does not want the German DS1 supported. Nothing built.

## Context
- Found by steam-vs-gog-releases; the per-file and per-resource differences are under "Steam release" in [Reference games](/reference/reference-games.md).
- German changes `DSUN.EXE`, `GPLDATA.GFF` (all scripts, text compiled in), `RESOURCE.GFF` (strings, font, icons, buttons), `SEGOBJEX.GFF` (162 record names), and a cut-down `CINE.GFF`. Regions and music are identical. No speech.
- `install.py` today warns "not the known release" and carries on; nobody has tried a conversion.
- Anything hard-coded to the English release (EXE offsets in extractors, string matches, `patches/ds1/` hand edits keyed to English text, the font) may break.

## Open question for the user
- Should the port support German DS1 at all (a second source language), or only English for now? If yes: German-language output, or German data with English UI?

## Approach (if yes)
- Run Stage A on `games\Dark Sun-GER\GAME\DARKSUN` into a separate `--work`, list what fails or differs from English, and file the fixes.
- Add the German hashes to `KNOWN` as a second known release.
