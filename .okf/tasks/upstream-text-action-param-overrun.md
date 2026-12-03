---
type: task
title: 'Upstream PR: an unclosed action parameter is copied past the end of the string'
description: 'GenerateActionCore''s action-parameter case (ActionOverride) copies src into a 257-char std::string until ")" or "," with no end-of-string or length check, so "ActionOverride(Player1,SmallWait(1)" reads heap memory past the string (and can write past the buffer).'
status: draft
task_state: open
priority: 6
size: S
depends_on: []
touches: [gemrb-wt/pr-text-action-param-overrun]
tags: [gemrb, upstream, scripts, claude-only]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-03T20:30:00Z
---

# Upstream PR: an unclosed action parameter is copied past the end of the string

## Goal
`GenerateActionCore` (`gemrb/core/GameScript/ParseText.cpp`, `case 'a':`) stops at the end of the source string (and at the buffer size) and rejects an unterminated nested action instead of copying memory past it.

## Context
- Found while working [upstream-text-action-no-paren](/tasks/upstream-text-action-no-paren.md) (2026-12-03), upstream/master cd2140f1a. The loop `while (true) { if (*src == ')') ...; action[i] = *src; i++; src++; }` into `std::string action(257, '\0')` has no `*src` (NUL) check and no `i < 257` bound.
- Evidence: `tools/gemrb_text_action_test.py <release install> ao-open 'ids:1 ActionOverride(O:Actor*,A:Action*)' 'ActionOverride(Player1,SmallWait(1)'` on `pr-havespellres-marked-install` (master + an unrelated fix): the log shows `Compiling: 'smallwait(1) <heap bytes...>'`, read past the end of the input. The process survived that run; with an STL-hardened build (`CL=/D_MSVC_STL_HARDENING=1`) a long enough over-read should abort at `action[257]`: check.
- Reachable from text actions: `GemRB.ExecuteString` / console, dialog action text (`DLGImporter::GetAction`), and any engine `GenerateAction` caller.
- Same class, same function: the point case (`case 'p'`) skips `[`, `.` and `]` with blind `src++`, so `movetopoint(` (now past the "(" check) steps over the terminating NUL and `strtosigned` reads beyond the string (`/code-review medium` of pr-text-action-no-paren, unverified). Check every case for a NUL check; one commit per case if they differ, one PR.
- Fix sketch: loop while `*src` and `i < action.size() - 1`; on hitting the end without the closing `)`/`,`, log "Malformed scripting action" and return nullptr. Also `action` keeps 257 NULs after the text: build it with `std::string` from the span instead.
- Workflow: [GemRB upstream MR conventions](/reference/gemrb-upstream-mrs.md) (own `pr-text-action-param-overrun` worktree, hardened and release test, `/code-review medium`, lint, texts, `-submit` task).

## Done when
A signed commit on `pr-text-action-param-overrun` with issue and PR texts, and its `-submit` task filed.
