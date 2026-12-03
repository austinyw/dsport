---
type: task
title: 'Upstream PR: GenerateTrigger over-reads a negated trigger string without "("'
description: 'ParseText.cpp GenerateTrigger: for "!foo" find_first_of("(") is npos, len wraps to npos and FindString gets a StringView of length SIZE_MAX (heap over-read).'
status: draft
task_state: open
priority: 5
size: XS
depends_on: [/tasks/upstream-text-trigger-id-bounds.md]
touches: [gemrb-wt/pr-text-trigger-negate-no-paren]
tags: [gemrb, upstream, scripts, claude-only]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-03T18:00:00Z
---

# Upstream PR: negated text trigger without "(" over-reads

## Goal
`GenerateTrigger` (`gemrb/core/GameScript/ParseText.cpp` ~475 on upstream/master a6e366082) rejects a trigger string with no `(` as "Invalid scripting trigger" instead of building a `StringView` of length npos.

## Context
Found by `/code-review medium` on [upstream-text-trigger-id-bounds](/tasks/upstream-text-trigger-id-bounds.md) (2026-12-03), pre-existing. `len = string.find_first_of('(', start) + 1 - start`: with no `(`, `find_first_of` is npos; with `start == 0` len wraps to 0 (harmless failed lookup), but for `"!foo"` (`start == 1`) len = npos, and `triggersTable->FindString(StringView(ptr, npos))` reads past the string. Reachable from a dialog condition or `GemRB.EvaluateString("!foo")`. Fix: check for npos and return nullptr with the existing error. Test: `tools/gemrb_text_trigger_id_test.py` shows how to run `EvaluateString` in the demo (one round after `EnterGame`); adapt it to evaluate `!foo` in an STL-hardened / ASan build. Same upstream workflow (own `pr-<slug>` worktree, review, lint, texts, `-submit` task); could share a PR with other ParseText fixes if one is still unpushed.
