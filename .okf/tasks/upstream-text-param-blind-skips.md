---
type: task
title: 'Upstream PR: the remaining text-script delimiter skips step past the end of the string'
description: 'ParseText.cpp still skips a quote, "]", ")" or "," with a blind src++ in ParseObject, ParseIdsTarget and the string case, so truncated text actions and triggers read past the string; verify each, fix without rejecting what parses today.'
status: draft
task_state: open
priority: 6
size: S
depends_on: [/tasks/upstream-text-action-param-overrun.md]
touches: [gemrb-wt/pr-text-param-blind-skips]
tags: [gemrb, upstream, scripts, claude-only]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-04T00:00:00Z
---
# Upstream PR: the remaining text-script delimiter skips step past the end of the string

## Goal
No parameter parser in `gemrb/core/GameScript/ParseText.cpp` (upstream master) advances `src` over the terminating NUL.

## Context
- Pre-existing findings of the `/code-review medium` of [upstream-text-action-param-overrun](/tasks/upstream-text-action-param-overrun.md) (2026-12-04, unverified), the same class as its action and point fixes:
  - `ParseObject` quoted name: `src++` after the loop even when it stopped at NUL (`Attack("goblin`).
  - `ParseIdsTarget`: always `src++` for `]`; `ParseObject` nested filters: `src += Nesting` without checking for `)`.
  - String case (`case 's'`, actions and triggers): the leading `src++` (skip `"`) runs even at NUL, e.g. `DisplayStringHead(Myself,` ends right after an object.
  - Merged strings: `if (*src++ != ',') break;` / `if (*src++ != '"') break;` advance past NUL (actions and triggers).
- Lesson from that task: **do not reject** (return nullptr) on a truncated string. The engine compiles strings like `MoveToPoint()` itself and dereferences the result without a null check (Actions.cpp `RandomWalk...`, GameControl.cpp ~1879, Actor.cpp ~3932 assert only). Only skip a delimiter that is there (`if (*src) src++`), so every input that parsed before parses the same.
- Probe: `tools/gemrb_text_action_test.py` (add the action to the demo's action.ids with `ids:`); run master first to show the over-read, then the fix on an STL-hardened build.
- Possibly rebase onto pr-text-action-param-overrun if it is merged first (same file); one commit per site kind, one PR.
- Workflow: [GemRB upstream MR conventions](/reference/gemrb-upstream-mrs.md) (own worktree, hardened test, `/code-review medium`, lint, texts, `-submit` task).

## Done when
Signed commits on `pr-text-param-blind-skips` with issue and PR texts, and its `-submit` task filed; or a note here that a site is unreachable and why.
