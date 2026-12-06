---
type: task
title: 'DS2 REQUEST 46/47: scripted missiles'
description: 'REQUEST 47 sets a target cell and 46 animates a missile to it (232 + 75 todo lines); find the sprite that b selects and play a GemRB projectile or VVC between the two points.'
status: draft
task_state: proposed
parent: ds2-request-codes-rest
priority: 6
size: M
depends_on: []
touches: [tools/translate/actions.py]
tags: [ds2, translator]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-06T00:00:00Z
---

# DS2 REQUEST 46/47: scripted missiles

**Opened (agent, 2026-12-06):** from [ds2-request-codes-rest](/tasks/ds2-request-codes-rest.md); the arms are in [DS2 REQUEST codes](/reference/ds2-request-codes.md). 47 (PROJECTILE_TARGET) stores the target cells. 46 (MISSILE) flies a sprite to them, from an object or (when who = 9999) from cell a. b packs the sprite and speed digits (e.g. 1115026, 11120236). These are cutscene effects (GPL 325, 322, 137).

## Leads
- Trace ovr35+0x18CD past the digit split, and the per-match callback 0x660:0x93, down to the draw loop: find which digit picks the OJFF/BMP sprite.
- On the GemRB side, a VVC at the target (`CreateVisualEffect`) is the cheap version; a real projectile needs a PRO.

## Done when
46/47 sites with static arguments show a visual in GemRB, with a scenario.
