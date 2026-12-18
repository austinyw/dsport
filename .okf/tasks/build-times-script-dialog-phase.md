---
type: task
title: 'Time script-started dialogs apart from scripts in build_times.py'
description: 'The Stage A "scripts" phase includes the dialog drains that translate_inits runs; give them their own phase so the timing report shows where the time goes.'
status: draft
task_state: in-progress
parent: translation-script-cache
priority: 3
size: S
depends_on: []
touches: [tools/translate/bafbuild.py, tools/buildslots.py]
verify_none: build timing is tooling, which no harness scenario can show; check a real DS1 and DS2 Stage A's phases instead
tags: [build, workflow]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-17T00:00:00Z
---

# Time script-started dialogs apart from scripts in build_times.py

**Justification:** `build_times.py` shows `scripts` as about half of Stage A (DS1 median 402 s, DS2 1,870 s). A probe found that most of it is `driver.drain` of dialogs that scripts start: of a serial DS1 `translate_inits` of 607 s, script jobs took 146 s. DS2: 286 s of 3,460 s ([cache design](/pipeline/translation-cache-design.md), "Scripts: measured, not built"). The report sent [translation-script-cache](/tasks/translation-script-cache.md) after the wrong target.

## Approach
In `bafbuild.translate_inits`, switch to a `script-dialogs` phase around `driver.drain` and back to `scripts` after it (`buildslots.phase` resumes a phase by name). Phases still add up to the total.

## Done when
A DS1 and a DS2 Stage A each log a `script-dialogs` phase, and `scripts` holds only the script jobs (DS1 about 150 s serial).
