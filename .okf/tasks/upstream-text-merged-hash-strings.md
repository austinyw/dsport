---
type: task
title: 'Upstream PR: #-delimited merged-string parameters (iwd2 Global(#name#,#GLOBAL#,1)) lose their context'
description: 'GenerateTriggerCore/GenerateActionCore accept # as a string delimiter (iwd2 dialogs) but the merged-string (TF_/AF_MERGESTRINGS) path only accepts ",\"", so Global(#X#,#GLOBAL#,1) compiles to a wrong name, no context and value 0, silently. Fix and PR.'
status: draft
task_state: rejected
rejected_reason: 'Not related to the port and not critical (user, 2026-12-06; user-answers-2026-12-06c)'
priority: 6
size: S
parent: upstream-text-parser-review-leftovers
depends_on: [/tasks/upstream-text-param-blind-skips.md]
touches: [gemrb-wt/pr-text-merged-hash-strings]
tags: [gemrb, upstream, scripts, claude-only]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-04T00:00:00Z
---
# Upstream PR: #-delimited merged-string parameters lose their context

## Goal
A text trigger or action whose merged string pair uses `#` delimiters, as shipped iwd2 dialogs do, compiles to the same Trigger/Action as the `"` form; a merged pair that still cannot be parsed logs a warning instead of silently dropping the context.

## Context
- Found by [upstream-text-parser-review-leftovers](/tasks/upstream-text-parser-review-leftovers.md) (upstream/master 722720dd5, `gemrb/core/GameScript/ParseText.cpp`).
- Shipped data: commit 0a1db7cde (2012, "also treat # as a delimiter, 15 iwd2 cases rely on it") gives `Global(#SH_Creature_Cleared#,#GLOBAL#,1)` and `PartyHasItem(#10Vellum#)`. The single-string case works; the merged pair never did (0a1db7cde's `|| *src++!='#'` check could not pass, and 1a0c528c0 / 64495cb55 later limited `#` to delimiter contexts: `IsParamDelimiter`).
- Mechanism (trigger): the name loop does not stop at the `#` after the name (previous char is a letter, next is `,`, not `)`), so it reads `name#,` up to the `#` of `#GLOBAL#`; then `if (*src++ != '"') break;` leaves the switch before `stringsCount++`, with `string0Parameter` = `******name#,`, and the int is parsed from `GLOBAL#,1)` (0). Action path: the name stops at `,` (`name#`), then `*src++ != '"'` breaks the same way.
- Probe (2026-12-04, `pr-text-param-blind-skips-install`, demo): after `GemRB.SetGlobal("TTAH","GLOBAL",7)`, `Global("TTAH","GLOBAL",7)` = True, `Global(#TTAH#,#GLOBAL#,7)` = False, `Global(#TTAH#,#GLOBAL#,0)` = False, nothing logged. Command: `tools/gemrb_text_action_test.py <install> mergehash NoAction() 'py:GemRB.SetGlobal("TTAH","GLOBAL",7)' 'eval:Global("TTAH","GLOBAL",7)' 'eval:Global(#TTAH#,#GLOBAL#,7)'`.
- Keep the Tashia case (bg2 mod variable names with `#` inside a `"` string, 1a0c528c0) parsing as today; this repo has no iwd2 data, so the 15 shipped cases are known only from that commit message (ask the maintainers in the PR whether they can check 11phaen/30gobpon/11oswald).
- Same function as [upstream-text-param-blind-skips](/tasks/upstream-text-param-blind-skips.md) and [upstream-text-action-param-overrun](/tasks/upstream-text-action-param-overrun.md): branch from upstream/master, or rebase if those merged first.
- Workflow: [GemRB upstream MR conventions](/reference/gemrb-upstream-mrs.md) (own worktree, `/code-review medium`, `upstream_check.py lint`, texts in `D:\Downloads\gemrb\pr-text\`, file [the -submit task](/tasks/upstream-text-merged-hash-strings-submit.md)). Mind `cpp:S3776`: both functions are already long, so put the delimiter handling in a small static helper.

## Done when
`pr-text-merged-hash-strings` holds the fix; the probe shows `Global(#TTAH#,#GLOBAL#,7)` = True (and the action `SetGlobal(#X#,#GLOBAL#,7)` sets X), the `"` forms and a `"a#b"` name unchanged; review, lint and texts done.
