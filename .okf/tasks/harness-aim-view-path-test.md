---
type: task
title: 'Harness aim: exercise the view-estimate path in a scenario'
description: 'DSHarness.Aim falls back to the view estimate (aim: view) only when SDL garbage moves the mouse point, which no suite run hit yet. Add a way to force that path (e.g. a scenario key that ignores the mouse point) and a scenario that clicks by it, including a target by an area edge.'
status: draft
task_state: done
parent: harness-aim-view-position
priority: 6
size: S
depends_on: []
touches: [gemrb/GUIScripts/darksun/DSHarness.py, tests/scenarios]
tags: [harness]
verify: [harness_aim_view, harness_aim_topleft, harness_aim_garbage, talk_click_serf, ds2_tapestry]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-04T23:59:00Z
---

# Exercise the aim's view-estimate path

**Opened (agent, 2026-12-04):** from [harness-aim-view-position](/tasks/harness-aim-view-position.md).

## Context
- `Aim` uses `ViewCentre` (target clamped like `GameControl::MoveViewportTo`, area sizes from `harness.py`) when the mouse point is over 96 px from it, after `settle`. In three `--all -j 8` runs, all 52 centred clicks had a mouse point exactly on the estimate, so the clamp matched the engine. But the `view` branch itself (and the 3 s wait before it) never ran.
- Points by an area's edge (the clamp's other branches) were not seen either.

## Done when
A scenario forces the `view` path (for example a step key `"aim": "view"` that treats the mouse point as garbage), clicks a creature and a point near an area edge, and passes; its click events show `aim: view`.

**Result (2026-12-10):** click step key `"aim": "view"` makes `DSHarness.Aim` treat the mouse point as garbage (settle wait, then the estimate, no `leave`), and each aimed click appends its path to `DSHarness.S["aims"]`. `harness_aim_view` (DS1, D1RG26) clicks serf DS66_3 (talk to its end, GF254 set) and a walk point [100, 1400] by the left edge (probe: the PC got there), and asserts `['view', 'view']`. It passes on the dummy driver with in-game input. Both click events show `aim: view` with est = raw = [576, y], the left clamp at 1280 px. Without the key, the same scenario fails `['mouse', 'mouse']`. In-game input (harness-input-in-game) means the `mouse_garbage` scenarios no longer reach their fallbacks; see the proposed follow-up.

Notes: the DS2 Warrior DS123 in D2RG32 (ARE dialog G1550001, page s12 "Go away...") did not open its dialog when clicked: the party walked up, and nothing started within 10 s (run 20261210-113338). This was not pursued here; it is a proposed follow-up.
