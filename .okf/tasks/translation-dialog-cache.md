---
type: task
title: 'Cache individual dialog translations with dependency and side-effect tracking.'
description: 'Implement the content-addressed dialog job cache (DS_TRANSLATE_CACHE=off|on|verify, default off) to the rules of the cache design.'
status: draft
task_state: open
parent: workflow-improvement-plan
priority: 2
size: L
depends_on: [/tasks/dialog-job-recording-gaps.md]
touches: [tools/translate/driver.py, tools/translate/jobcache.py, tools/buildstamp.py]
tags: [workflow, automation]
generated:
  by: codex
  at: 2026-12-17T00:00:00Z
---

Cache individual dialog translations with dependency and side-effect tracking.

**Justification:** 36% of the commits that force a Stage A rebuild touch no dialog translator file, yet each rebuilds about 560 s of dialog jobs (DS1, summed over workers).

## Approach
Follow [the cache design](/pipeline/translation-cache-design.md): key table, validated variants, shared store, `verify` mode, stamp label. Default stays `off`; [build-incremental-equivalence](/tasks/build-incremental-equivalence.md) decides when gates accept it.

## Done when
Every row of the design's equivalence table passes for DS1 and DS2, with hit counts and Stage A times in the Result.
