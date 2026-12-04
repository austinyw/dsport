---
type: task
title: 'Upstream: verify the remaining ParseText.cpp review findings (merged-string break, prototype end, signed tolower)'
description: 'Pre-existing findings of the /code-review medium of pr-text-param-blind-skips, unverified: merged-string delimiter mismatch drops the context silently, str++ past a prototype without ")", tolower on signed char. Verify each; file an upstream-<x> work task per real bug.'
status: draft
task_state: open
priority: 7
size: S
depends_on: [/tasks/upstream-text-param-blind-skips.md]
touches: []
tags: [gemrb, upstream, scripts, claude-only]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-04T00:00:00Z
---
# Upstream: verify the remaining ParseText.cpp review findings

## Goal
Each pre-existing finding below is either shown to be a real bug (with a probe or a concrete game file) and filed as its own `upstream-<x>` work task, or noted here as not worth a PR and why.

## Context
From the `/code-review medium` of [upstream-text-param-blind-skips](/tasks/upstream-text-param-blind-skips.md) (2026-12-04, upstream/master 722720dd5, `gemrb/core/GameScript/ParseText.cpp`), all unverified:
- **Merged-string delimiter mismatch**: in `GenerateActionCore` / `GenerateTriggerCore`, when the `,`/quote check after the first merged string fails, `break` leaves the switch before `stringsCount++`, so a later string parameter overwrites `string0Parameter` and the context is dropped without a warning. Reviewer's example: a `TF_MERGESTRINGS` trigger written with `#` delimiters (`Global(#name#,#GLOBAL#,1)`; iwd2 dialogs use `#`, see `IsParamDelimiter`). Check whether any shipped dialog does this (iwd2 11phaen, 30gobpon, 11oswald are named in the source comment) before calling it a bug.
- **Prototype without ")"**: after each parameter both functions run `str++` without a NUL check, and `ParseIntParam`'s first loop has none either; a modded action.ids / trigger.ids line without the closing `)` would read past the table string. Low value: data, not user text.
- **tolower on signed char**: string parameters call `tolower(*src)` on `char`; bytes >= 0x80 are UB (MSVC debug CRT asserts). Check whether any IE game has non-ASCII variable or resource names in dialog actions (localized PST/BG?).
- Not in scope here (already covered): action and point parameters ([upstream-text-action-param-overrun](/tasks/upstream-text-action-param-overrun.md)); `SkipChar` not checking which character it skips is deliberate (keeps every input parsing as before).
- Workflow: [GemRB upstream MR conventions](/reference/gemrb-upstream-mrs.md).

## Done when
A note per finding here (real / not and why), and a work task (+ `-submit`) filed for each real one.
