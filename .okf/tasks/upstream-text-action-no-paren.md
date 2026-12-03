---
type: task
title: 'Upstream PR: GenerateAction matches the last action.ids entry for a string without "("'
description: 'ParseText.cpp GenerateAction: find_first_of("(") + 1 wraps npos to 0, the assert(len != npos) never fires, and FindString with a 0-length key returns the last action (strnicmp with count 0).'
status: draft
task_state: todo
priority: 6
size: XS
depends_on: [/tasks/upstream-text-trigger-negate-no-paren.md]
touches: [gemrb-wt/pr-text-action-no-paren]
tags: [gemrb, upstream, scripts, claude-only]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-03T20:00:00Z
---

# Upstream PR: text action without "(" matches the last action

## Goal
`GenerateAction` (`gemrb/core/GameScript/ParseText.cpp` ~499 on upstream/master a6e366082) rejects an action string with no `(` ("Invalid scripting action") instead of looking it up with a 0-length key.

## Context
Found while fixing [upstream-text-trigger-negate-no-paren](/tasks/upstream-text-trigger-negate-no-paren.md) (2026-12-03). `auto len = actionString.find_first_of('(') + 1;` is 0 when there is no `(`, so `assert(len != std::string::npos)` cannot fire; `FindString(StringView(data, 0))` then returns the last entry of the override/actions table (`strnicmp(..., 0) == 0`), and the string is parsed against that action's signature. First check whether it is reachable at all (`GemRB.ExecuteString`, dialog actions, `GenerateActionDirect` callers) and what it does in the demo, with `tools/gemrb_text_trigger_id_test.py` adapted to `ExecuteString`. If it only ends in a parse error, it may not be worth a PR: then set the task done with that finding. Same upstream workflow as the trigger fix (own `pr-<slug>` worktree, review, lint, texts, `-submit` task); could join the trigger PR if that one is still unpushed and the user agrees.
