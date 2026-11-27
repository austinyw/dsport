---
type: task
title: 'Continue button label'
description: 'The dialog continue/end button shows no label although TLK 66/67 = "Continue"/"End dialog".'
status: draft
task_state: done
priority: 3
size: S
depends_on: []
touches: [tools/build_game.py, tests/scenarios/click_look.json]
tags: [ui]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-11-24T07:51:15Z
sources:
  - id: plan-md
    resource: git:77ea09f:PLAN.md
    title: 'PLAN.md (removed; tasks moved here)'
---

# Continue button label

## Goal
The button shows its label (probably font/colour in the placeholder UI).

**Result (2026-11-27):** not a font problem: the stock GUIWORLD asks for strrefs 9372/9371, which were empty TLK padding. `build_game.py` writes "Continue"/"End dialog" (demo 66/67) there; `click_look` shots `statue_look` and `statue_end` show CONTINUE and END DIALOG.

## Done when
A harness screenshot shows the label.

## Depends on
- Nothing: this task can start now.
