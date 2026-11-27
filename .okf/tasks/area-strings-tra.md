---
type: task
title: 'Area and creature strings through strings.tra'
description: 'Plaintext-pipeline step 2c: creature names and the strrefs an area source holds (door locked text, info-point text) become @ids in strings.tra instead of going straight into the TLK.'
status: draft
task_state: done
priority: 2
size: M
depends_on: [/tasks/plaintext-areas.md]
touches: [tools/actors.py, tools/plain/areasrc.py, tools/build_game.py]
tags: [pipeline]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-11-26T23:45:00Z
---

# Area and creature strings through strings.tra

## Goal
Sources hold no TLK strrefs: an area yaml writes `"locked_str": "@123"` and the CRE names (`ActorBuilder.strref`) come from `strings.tra`, so a translation edits one file and Stage B needs no TLK order from Stage A.

**Result (2026-11-27):** the 41 stuck doors write `"locked_str": "@6970"` (no numeric strref left in the area yamls; `areasrc.load` rejects one), CRE names go to `src/creatures/names.yaml` as @ids and `actors.set_names` patches them into the CREs in Stage B; natural-attack ITMs use the build's deduplicating `strref`. The TLK text behind every ARE/CRE/ITM strref (685 files) is identical to before; all scenarios pass.

## Context
[Plaintext sources pipeline](/pipeline/plaintext-sources-pipeline.md), [TRA string tables](/pipeline/tra-string-tables.md). Today `areasrc.dump` writes the strref numbers (`locked_str`, region `strref`) as Stage A computed them, and `ActorBuilder.strref` appends to the TLK directly.

## Done when
No numeric strref in `work/ds1/src/areas/*.yaml`; CRE names resolve through `strings.tra`; the TLK text per strref used by AREs and CREs is unchanged and all scenarios pass.

## Depends on
- [Areas, actors and exits as plaintext sources](/tasks/plaintext-areas.md)
