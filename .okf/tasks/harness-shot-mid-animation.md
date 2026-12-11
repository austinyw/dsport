---
type: task
title: 'Harness: shots in the middle of a short animation'
description: 'A shot lands about 0.6 s after the step before it (window capture), past a 0.67 s attack swing; give the harness a way to catch a given frame (pause the game after N ms, or a burst of shots).'
status: draft
task_state: proposed
parent: sprite3d-two-handed-hold
priority: 8
size: S
tags: [harness, tests]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-10T22:30:00Z
---

# Harness: shots in the middle of a short animation

Follow-up of [two-handed hold](/tasks/sprite3d-two-handed-hold.md).

## Facts
- sprite3d_two_handed (2026-12-10): `SetSequence(0)` at t=14948 ms, the next shot at t=15553 even with no wait between them; every attack shot showed the recovery frames.

## Justification
The sprite tasks prove poses by shots; a strike frame cannot be shot today, so reviewers see only the sheet from the rendered PNGs.

## Done when
A scenario can shoot an attack's strike frame (sprite3d_two_handed shows the chop mid-swing).
