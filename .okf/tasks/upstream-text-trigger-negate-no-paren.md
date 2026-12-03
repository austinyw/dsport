---
type: task
title: 'Upstream PR: GenerateTrigger over-reads a negated trigger string without "("'
description: 'ParseText.cpp GenerateTrigger: for "!foo" find_first_of("(") is npos, len wraps to npos and FindString gets a StringView of length SIZE_MAX (heap over-read).'
status: draft
task_state: done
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

## Progress (2026-12-03)
- **Finding, sharper than the review said:** the `"foo"` case (len 0) is not a harmless failed lookup: `strnicmp(..., 0)` is 0, so `FindString` returns the *last* trigger.ids entry and `foo` is parsed against its signature (demo: ends as "Malformed scripting trigger: 'foo'"). For `"!foo"` the count is SIZE_MAX; glibc's `strncasecmp` just stops at the NUL, but the MSVC CRT's `_strnicmp` rejects a count > INT_MAX and fast-fails (0xc0000409), in any Windows build (checked with ctypes on `ucrtbase._strnicmp`, and on the non-hardened `pr-music-channels-install`).
- **Branch** `pr-text-trigger-negate-no-paren` (`D:\Downloads\gemrb\gemrb-wt\pr-text-trigger-negate-no-paren`), own branch on upstream/master a6e366082: signed `fafdfe46c` `GenerateTrigger: reject trigger strings without a (`: `FindString` is skipped (i = -1, the existing "Invalid scripting trigger" path) when there is no `(`. Merges cleanly with `pr-text-trigger-id-bounds` (`git merge-tree`).
- **Test** `tools/gemrb_text_trigger_id_test.py <install> <name> Foo foo '!foo'` (extra args = expressions evaluated instead of `Foo()`). Unfixed hardened `pr-text-trigger-id-bounds-install`: control True, `foo` "Malformed" / False, then exits 0xc0000409 right after "Compiling: '!foo'".
- clang-format 17 on lines 475-477: clean; `tools/upstream_check.py lint`: 0 findings.
- Texts: `D:\Downloads\gemrb\pr-text\issue-text-trigger-negate-no-paren.md` / `pr-text-trigger-negate-no-paren.md`.
- `GenerateAction` has the same pattern: `find_first_of('(') + 1` wraps npos to 0 (so its `assert(len != npos)` can never fire) and a 0-length key matches the last action.ids entry. Filed [upstream-text-action-no-paren](/tasks/upstream-text-action-no-paren.md).
- Fixed hardened install `pr-text-trigger-negate-no-paren-install` (`CL=/D_MSVC_STL_HARDENING=1` set from PowerShell: from Git Bash MSYS turns `/D...` into a path and configure fails with "No CMAKE_C_COMPILER"): alive after 15s; control True; `foo` and `!foo` log "Invalid scripting trigger" and return False; `True()` True, `!True()` False.
- **Review** (`/code-review medium`, 2026-12-03): no bug in the change. The `GenerateAction` finding is the already filed [upstream-text-action-no-paren](/tasks/upstream-text-action-no-paren.md). Kept as is (nit): `len` is still computed from npos, but only used after the `i < 0` return; an early return would duplicate the error log.
- **Result:** done. `pr-text-trigger-negate-no-paren` = signed `fafdfe46c` on upstream/master; texts in `D:\Downloads\gemrb\pr-text\`. Upstream issues/PRs not searched. Push and PR: [upstream-text-trigger-negate-no-paren-submit](/tasks/upstream-text-trigger-negate-no-paren-submit.md).
