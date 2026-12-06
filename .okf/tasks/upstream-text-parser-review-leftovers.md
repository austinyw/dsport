---
type: task
title: 'Upstream: verify the remaining ParseText.cpp review findings (merged-string break, prototype end, signed tolower)'
description: 'Pre-existing findings of the /code-review medium of pr-text-param-blind-skips, unverified: merged-string delimiter mismatch drops the context silently, str++ past a prototype without ")", tolower on signed char. Verify each; file an upstream-<x> work task per real bug.'
status: draft
task_state: done
priority: 7
size: S
depends_on: [/tasks/upstream-text-param-blind-skips.md]
touches: []
verify_none: 'no game or test change; the only dsport change adds py:/eval: options to the demo probe tool gemrb_text_action_test.py, checked by running it (results below)'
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

## Notes (2026-12-04)
- **Merged-string delimiter mismatch: real, filed** as [upstream-text-merged-hash-strings](/tasks/upstream-text-merged-hash-strings.md) (+ [-submit](/tasks/upstream-text-merged-hash-strings-submit.md)). Shipped iwd2 data uses it: commit 0a1db7cde's message names `Global(#SH_Creature_Cleared#,#GLOBAL#,1)` among "15 iwd2 cases". Probe on `pr-text-param-blind-skips-install` (demo): with `TTAH` = 7, `Global("TTAH","GLOBAL",7)` = True but `Global(#TTAH#,#GLOBAL#,7)` = False, no warning. Mechanism in the new task.
- **Prototype without ")": not worth a PR.** The over-read needs a malformed action.ids/trigger.ids line (game or mod data, not user text) and is one byte past the NUL (`str++` after `SKIP_ARGUMENT` stops at it) or a short run in `ParseIntParam`'s first loop. None of GemRB's own `unhardcoded/*/gemact.ids` / `gemtrig.ids` has a `(` line without `)`; no shipped table known to.
- **tolower on signed char: not worth a PR.** `GenerateAction`/`GenerateTrigger` already lowercase the whole string with `StringToLower` (`std::towlower`, defined for every value), so the per-byte `tolower` only sees bytes >= 0x80 that towlower left alone; UB in the standard and an assert in a debug MSVC CRT, but the release build is fine: probe with a Python-built name `"TT" + chr(0xC4) + chr(0xE9)`: `GemRB.SetGlobal` then `Global("<name>","GLOBAL",7)` = True, alive. Variable and resource names in IE dialog actions are ASCII; no game data known with others.
- Probe tool: `tools/gemrb_text_action_test.py` gained `py:<statement>` and `eval:<trigger>` (prints `GemRB.EvaluateString`), so text triggers can be checked against a variable set from Python. A second `GemRB.SetTimedEvent` from inside the timed handler does nothing: `Game` clears the handler after calling it.

## Verifier

### Verifier fail 1 (2026-12-04)

Reasons: the verifier passed it, but session.py finish refused: merged), the suite gate (finish-suite-gate): ds1: no suite receipt (D:\Downloads\gemrb\dsport\.claude\worktrees\upstream-text-parser-review-leftovers\build\receipt-ds1.json): run `& "D:\Downloads\gemrb\dsport\.venv\Scripts\python.exe" tools/harness.py --all` in the worktree (after its build), commit, then finish again ds2: no suite receipt (D:\Downloads\gemrb\dsport\.claude\worktrees\upstream-text-parser-review-leftovers\build\receipt-ds2.json): run `& "D:\Downloads\gemrb\dsport\.venv\Scripts\python.exe" tools/harness.py --all --ds2` in the worktree (after its build), commit, then finish again

- check-done-when: pass - `tools/gemrb_text_action_test.py` on pr-text-param-blind-skips-install (build/verify_probe.log, build/verify_na.log) gave `Global(#TTAH#,#GLOBAL#,7) = False` vs the `"` form `= True` with no warning, and `TTA na True` / `SUMMARY: alive after 15s` for the non-ASCII name; a grep of the 8 shipped gemact/gemtrig.ids found no `(` line without `)`; the task has a note per finding, and the real bug has a work task plus `-submit`.
- check-scenarios: n/a - `git diff main...HEAD --stat -- tests/` is empty: no scenario was added or changed.
- check-loosened: n/a - the branch makes no change under tests/, so nothing was loosened.
- check-todo-delta: n/a - this is not a translator task; the only tool change adds `py:`/`eval:` options to the demo probe tool.
- check-followups: pass - the only tasks filed are upstream-text-merged-hash-strings and its -submit, a separate upstream fix and PR that this task's "Done when" asks to be filed, not one of its own parts.
