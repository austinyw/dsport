---
type: task
title: 'DS2 build: 967,169 name-wide action lines'
description: 'instances.expand_sources adds 967,169 lines to the DS2 sources (DS465.baf alone 8.5 MB) for 51 multiply placed objects; find a smaller form.'
status: draft
task_state: open
priority: 5
size: S
depends_on: [/tasks/ds2-build-translator.md]
touches: [tools/translate/instances.py]
tags: [ds2, build]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-03T00:00:00Z
---

# DS2 name-wide action expansion size

**Opened (agent, 2026-12-03):** from [ds2-build-translator](/tasks/ds2-build-translator.md). `instances.expand_sources` repeats actions on `DS<oid>` for each other placement: DS1 adds 146,451 lines for 80 objects, DS2 967,169 for 51 (the `DS465/DS467/DS433.baf` creature scripts are ~8.5 MB each; `work/ds2/src` baf 108 MB, dlg 337 MB). Stage A takes ~45 min, Stage B compiles it all.

## Do
- Find which objects and actions blow up (likely the DS2 global scripts' blocks copied per instance) and whether GemRB's name-wide forms or a per-instance script can replace the copies.
- DS1 output may change only in size, not behaviour: all scenarios pass.
