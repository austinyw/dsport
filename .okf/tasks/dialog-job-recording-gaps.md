---
type: task
title: 'Close the shared-state gaps in the dialog worker log'
description: 'toggle_actor misses, missile_to, COMPLEMENT and unknown Ctx fields reach a dialog job without being logged or reset; close them so a replayed result is always checked.'
status: draft
task_state: in-progress
parent: translation-incremental-cache-design
priority: 2
size: M
depends_on: []
touches: [tools/translate/driver.py, tools/translate/core.py, tools/translate/actions.py]
tags: [build, translation, cache]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-17T00:00:00Z
---

# Close the shared-state gaps in the dialog worker log

**Justification:** a parallel Stage A can differ from a serial one through these reads today, and a cache would make such a difference last. No wrong output is known.

## Approach
Do the four numbered items under "Shared state" in [the cache design](/pipeline/translation-cache-design.md).

## Done when
- Serial (`DS_JOBS=1`) and pooled Stage A trees are byte-identical for DS1 and DS2.
- A unit check shows `_can_commit` rejects a log whose `toggle_actor` result changed, and that an unlisted `Ctx` field raises.
