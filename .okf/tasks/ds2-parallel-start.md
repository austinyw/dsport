---
type: task
title: 'Start DS2 in parallel with DS1'
description: 'Record the user''s decision to port DS2 now, alongside DS1, and open the DS2 build tasks for agents.'
status: draft
task_state: done
priority: 3
size: XS
depends_on: []
touches: [.okf/decisions/port-decisions.md, .okf/project/darksun-port-project.md]
tags: [ds2]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-03T12:30:00Z
---

# Start DS2 in parallel with DS1

## Goal
Agents pick up DS2 tasks now instead of after DS1.

**Result (2026-12-03): done.** Asked in [ds2-build-intr-speech](/tasks/ds2-build-intr-speech.md); the user: "agents should start picking up ds2 tasks now. it's not that 1 needs to be done before 2. 2 is more advanced, and i think some lessons learned will help shape the port of 1 to be better." Recorded in [Port decisions](/decisions/port-decisions.md) ("Order") and [Dark Sun port to GemRB](/project/darksun-port-project.md). [ds2-build-stage-a](/tasks/ds2-build-stage-a.md) is open (P3, first session splits it); ds2-build-intr-speech is back to `open`; it and [ds2-music-area-wiring](/tasks/ds2-music-area-wiring.md) wait on Stage A instead of on the [Phase 5](/tasks/phase-5-ds2.md) epic.
