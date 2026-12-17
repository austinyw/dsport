---
type: task
title: 'Harness: say "target not in sight" when a click step aims at an unseen creature'
description: 'A click step on a creature the party cannot see fails as "dialog did not start", like a missed aim. Detect the unseen target before the click and fail (or warn) with that reason.'
status: draft
task_state: done
result: 'Aimed creature click asks PCCanSeePoint (new DS trigger 0x40EA) at the target Pos and fails "click: target not in sight"; new scenario key expect_fail; harness_click_unseen proves it'
verify: [harness_click_unseen, ds2_click_warrior_talk]
parent: ds2-warrior-click-no-talk
priority: 6
size: S
depends_on: []
touches: [tools/harness.py, gemrb]
tags: [harness]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-10T13:30:00Z
---

# Harness: name the unseen click target

**Opened (agent, 2026-12-10):** from [ds2-warrior-click-no-talk](/tasks/ds2-warrior-click-no-talk.md).

## Why
In ds2-warrior-click-no-talk a click on DS123 from the next corridor failed as "dialog did not start", and the aim looked right (`aim mouse`, `raw` on his Pos). The cause, stock GemRB ignoring a hovered actor the party cannot see (`GameControl.cpp` 1328-1332, `area->IsVisible(gameMousePos)`), took a dozen runs to find. The next scenario author would lose the same time; a clear message saves it.

## Context
- Pitfall entry: "Harness `click` on a creature the party cannot see" in `.okf/project/pitfalls.md`.
- The click step already stores the target Pos with `SaveObjectLocation`. A visibility test could be a trigger the harness evaluates before the click, e.g. `See("DS123")` / `CanSee` from Player1, or a GUIScript check if one exposes area visibility; check `gemrb-facts.md` first.
- Repro: `ds2_click_warrior_talk` without its `move` step (start D2RG32 [216, 1368]).

## Done when
A click step on an unseen creature fails with a message that names the cause (or the report adds a NOTE), shown by a scenario, while every existing click scenario still passes.
