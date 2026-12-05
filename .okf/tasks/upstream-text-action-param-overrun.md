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

## Result (2026-12-04)
- Branch `pr-text-action-param-overrun` (worktree `D:\Downloads\gemrb\gemrb-wt\pr-text-action-param-overrun`, on upstream/master cd2140f1a), two signed commits:
  - `be3617394 GenerateActionCore: stop an action parameter at the end of the string`: the copy loop runs `while (*src)` and the nested action is `std::string(actionStart, src)` (no 257-char buffer, no trailing NULs).
  - `dfbbcf763 GameScript: stop point parameters at the end of the string`: a `ParsePointParam` helper for both `GenerateActionCore` and `GenerateTriggerCore` skips `[`, `.`, `]` only when `*src` is not NUL.
- **Lenient, not rejecting** (changed after `/code-review medium`): a first version returned nullptr on an unterminated point/action. The engine calls `GenerateAction("MoveToPoint()")` itself (Actions.cpp ~5771, RandomWalkContinuous) and dereferences the result without a null check, so rejecting would crash. The fix only stops at the NUL; nothing that parsed before is rejected. That call also over-read on master on every random-walk step (`)` skipped as `[`, NUL skipped as `.`).
- Evidence (`tools/gemrb_text_action_test.py`, demo, ids `1 ActionOverride(O:Actor*,A:Action*)` and `23 MoveToPoint(P:Point*)`, strings `ActionOverride(Player1,SmallWait(1)`, `ActionOverride(Player1,SmallWait(2))`, `MoveToPoint(`, `MoveToPoint([10`, `MoveToPoint([300.400])`): on `pr-havespellres-marked-install` (master + unrelated fix) the log shows `'smallwait(1) <heap junk>'` and `'smallwait(2)' + ~245 NULs`, then exit 0xc0000374 (heap corruption). On `pr-text-action-param-overrun-install` (STL-hardened, `-DUSE_TESTS=ON`) it compiles `'smallwait(1)'`, `'smallwait(2)'` and stays alive 15 s, with 6 `movetopoint()` compiles from random walkers.
- Unit tests: 280 passed, only the 2 known VFS failures. clang-format 17 clean on changed lines, `upstream_check.py lint` 0 findings.
- No Dark Sun suite run: the change is in the text parser only and the demo exercises it; DS does not run on a master build ([ds-on-gemrb-master](/tasks/ds-on-gemrb-master.md)).
- Texts: `D:\Downloads\gemrb\pr-text\issue-text-action-param-overrun.md`, `pr-text-action-param-overrun.md`. Submit task: [upstream-text-action-param-overrun-submit](/tasks/upstream-text-action-param-overrun-submit.md).
- Review's pre-existing findings (not in this PR): other blind skips past the NUL in the same file (ParseObject quoted name `src++`, ParseIdsTarget `]`, `src += Nesting`, the string case's leading `src++`, merged-string `*src++` checks) and callers that dereference `GenerateAction` results without a null check: filed as [upstream-text-param-blind-skips](/tasks/upstream-text-param-blind-skips.md).

Reopened (user, 2026-12-05): not pushed until the bug and the fix are verified for real, per "Everything verified for real" in [GemRB upstream MR conventions](/reference/gemrb-upstream-mrs.md). Check the evidence above against it: reproduce on a stock setup through the shipped code path with the real trigger, show the fix on that same path (before and after), record both here, rebase onto current upstream/master and rerun `tools/upstream_check.py lint`. If it cannot be verified, set `needs-user` asking for what is missing, or close it. Known gap: The task notes say "not run" / "unverified"; reproduce the overrun with real script text in a running game.
