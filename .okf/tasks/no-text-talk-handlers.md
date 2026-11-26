---
type: task
title: 'Talk handlers without text'
description: '21 talk handlers have no text and so no dialog; they need to run as scripts.'
status: draft
task_state: done
priority: 2
size: M
depends_on: []
touches: [tools/translate/bafbuild.py, tools/translate/driver.py]
tags: [translator, dialog]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-11-24T07:51:15Z
sources:
  - id: plan-md
    resource: git:77ea09f:PLAN.md
    title: 'PLAN.md (removed; tasks moved here)'
---

# Talk handlers without text

## Goal
Clicking those creatures runs the handler (a script block keyed on a dialog-less talk).

Result (2026-11-26): they were not text-less. Each opens with an exit guard (`IF RANGE(..) > 8 EXIT_GPL`, `IF obj.74 == 2 EXIT_GPL`) that dlgbuild assumed true. Exit guards are now assumed false (`dlgbuild.exit_guard`), so all 21 became dialogs (two of them, G0120064 and G1840007, now hit the state limit: [oversized dialogs](/tasks/oversized-dialogs.md)). No script mechanism was needed. The LOOK of object 2639 is a bare EXIT_GPL, so its TODO stays. Scenario `guarded_talk`.

## Approach
Same pattern as creature USE/LOOK ([Creature dialogue](/gameplay/creature-dialogue.md)) but with a script-run handler; or a one-state dialog whose action sets a global the creature script reacts to.

## Done when
The 21 are translated; the post-filter TODO "that handler has no text" disappears for them.

## Depends on
- Nothing: this task can start now.
