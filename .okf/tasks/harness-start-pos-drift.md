---
type: task
title: 'Harness: the party is not at start.pos when the steps run'
description: 'usewith_infopoint started the party at (3312, 4330) in D1RG29, but Player1 stood at the pool edge (about 3285, 4040) when the click came.'
status: draft
task_state: open
priority: 4
size: S
depends_on: []
touches: [gemrb/GUIScripts/darksun/DSHarness.py, tools/harness.py]
tags: [harness, scenarios]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-02T00:00:00Z
---

# Harness: the party is not at start.pos when the steps run

## Goal
A scenario's `start.pos` places the party where it says, or the report says where the party really is.

## Context
- Found in [well-click-dead-zone](/tasks/well-click-dead-zone.md). The report printed `ready d1rg29 pos=[3312, 4330]`, yet the screenshots after the click show Player1 (green circle, tooltip "Jora the ...") at the pool's lower edge, about (3285, 4040), ~290 px north. Her standing there swallowed the scenario's click on the well's box centre.
- (3312, 4330) is probably south of the brick wall at the map's bottom edge (outside the walkable part). Check whether GemRB moved her to a free spot, whether the area init moved her, or something else.
- This GemRB has no `NearLocation` trigger (`Invalid scripting trigger`), so a scenario cannot check a position by script.

## Done when
The cause is known, and `ready` reports the actual position (or a `start.pos` on an unwalkable point fails the run with a clear message).
