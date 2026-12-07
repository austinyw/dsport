---
type: task
title: 'Upstream PR: an unclosed action parameter is copied past the end of the string'
description: 'GenerateActionCore''s action-parameter case (ActionOverride) copies src into a 257-char std::string until ")" or "," with no end-of-string or length check, so "ActionOverride(Player1,SmallWait(1)" reads heap memory past the string (and can write past the buffer).'
status: draft
task_state: done
priority: 6
size: S
depends_on: []
touches: [gemrb-wt/pr-text-action-param-overrun, tools/gemrb_console_action_bgee_test.py]
tags: [gemrb, upstream, scripts, claude-only]
verify_none: upstream GemRB parser fix proved on stock BG:EE by tools/gemrb_console_action_bgee_test.py (out-of-suite probe); no Dark Sun scenario exercises it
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

## Re-verification (2026-12-05)
- **Shipped data has no trigger.** A scan of every DLG (BIFs + override) of BG:EE, BG2:EE, IWD:EE, PST:EE, IWD and IWD2 (6,000+ dialogs; a throwaway KEY/BIF reader) found no action or trigger text with an unclosed nested action or an unbalanced point bracket, so a stock game's dialogs never hit either case. The real trigger is text typed into the stock console: `ex("<action>", 1)` (`Console.py`, Ctrl+Space, no cheats needed) is `GemRB.ExecuteString`.
- **Probe:** `tools/gemrb_console_action_bgee_test.py <install> <name> <action>...` (new, from the `gemrb_nto_bgee_test.py` template): stock BG:EE (only read, its own `action.ids`, no override), new game with IMOEN as Player1, then each string goes through `Console.Exec('ex(...)')`, the function the console calls with the typed line. The earlier demo evidence patched the demo's `action.ids`, which the rule does not accept.
- **Before**, `ActionOverride(Player1,SmallWait(2))` then `ActionOverride(Player1,SmallWait(1)`:
  - GemRB 0.9.5 (`ship-install`, v0.9.5-4, no GameScript changes): `Compiling: 'smallwait(2)' + ~245 NULs`, then `'smallwait(1) bal"' + NULs` (bytes past the input); alive after 20 s.
  - upstream master e4bb74900, STL-hardened (`CL=/D_MSVC_STL_HARDENING=1`): same `'smallwait(2)' + NULs`, then exit 0xc0000409 right after `Compiling: 'actionoverride(player1,smallwait(1)'`.
- **After** (branch rebased onto e4bb74900, same hardened build dir): `'smallwait(2)'`, `'smallwait(1)'`, alive after 20 s. Logs: `build/conbgee/{ship,master,fix}/run.log` in this worktree.
- Unit tests: 280 passed, the 2 known VFS failures. `upstream_check.py lint`: 0 findings.
- **Point commit dropped from this PR.** `MoveToPoint(`, `MoveToPoint([300.400` and `MoveToPoint([123456789012345678` on hardened master compile and run with no visible effect (no crash, no junk in the log), and the engine's own `MoveToPoint()` over-read stays inside the `std::string`'s small buffer before its point is overwritten. Not verifiable for real on a stock setup, so no PR for it: the commit is kept on branch `pr-text-point-param-overrun` (eec750eca) and filed as [upstream-text-point-param-overrun](/tasks/upstream-text-point-param-overrun.md) (proposed).
- `pr-text-action-param-overrun` is now one signed commit, `90042dcb5 GenerateActionCore: stop an action parameter at the end of the string`, on upstream/master e4bb74900. Issue and PR texts rewritten for the BG:EE console steps and the one commit; the issue ends with `A fix is ready: PR #<number>.`

## Verifier

### Verifier fail 1 (2026-12-05)

Reasons: the verifier passed it, but session.py finish refused: : run `& "D:\Downloads\gemrb\dsport\.venv\Scripts\python.exe" tools/harness.py --all` in the worktree (after its build), commit, then finish again ds2: no suite receipt (D:\Downloads\gemrb\dsport\.claude\worktrees\upstream-text-action-param-overrun\build\receipt-ds2.json): run `& "D:\Downloads\gemrb\dsport\.venv\Scripts\python.exe" tools/harness.py --all --ds2` in the worktree (after its build), commit, then finish again task upstream-text-action-param-overrun has no `verify: [scenario, ...]` (the scenarios that prove it) and no `verify_none: <reason>` line: add one to its task file and commit

- check-done-when: pass - `git -C gemrb-wt/pr-text-action-param-overrun log --format='%h %G? %s'` shows a single commit, `90042dcb5 G GenerateActionCore: stop an action parameter at the end of the string`, which is signed and sits on upstream/master e4bb74900; `upstream_check.py lint` reports 0 findings; the issue and PR texts are in `D:\Downloads\gemrb\pr-text\`; the `-submit` task is filed; and my own runs of `tools/gemrb_console_action_bgee_test.py` on stock BG:EE through the console's `ex(...)` reproduce the bug and the fix: ship-install (0.9.5) logs `Compiling: 'smallwait(1)^@^@...^Y^AM-^_b...'` (heap bytes past the input), while the fix install (gemrb_core.dll built at 09:21, after the 09:15 commit) logs a clean `'smallwait(2)'` and `'smallwait(1)'`, ends with `RESULT alive after wait`, and stays running.
- check-scenarios: n/a - the branch adds no files under tests/scenarios/ (`git diff main...HEAD -- tests/` is empty), and the new probe types the text into GemRB's real in-game console (`Console.Exec`).
- check-loosened: n/a - `git diff main...HEAD -- tests/` has 0 lines, so no existing expect, wait or timeout was touched.
- check-todo-delta: n/a - this is an upstream GemRB parser fix, not translator work.
- check-followups: pass - the only new task, upstream-text-point-param-overrun (proposed), holds the point-parameter commit taken out of this PR for a stated reason (no visible effect on a stock setup); it is not part of this task's "Done when", which only asks for the signed action commit, its texts and the submit task.

### Worker note (2026-12-05)
- The verifier passed; the branch was then merged to main (33b7edf, with the probe and texts), but the task was left `open`. Nothing left to do: this branch only differs from main by the task state, so the suite gate (`HEAD...branch`) has no build input or test to check. Re-checked: `verify_none` is present.

## Submitted (2026-12-07)
Submitted by the user 2026-12-07: issue https://github.com/gemrb/gemrb/issues/2650, PR https://github.com/gemrb/gemrb/pull/2651 (open), head `90042dcb5`. See [upstream-pr-submit-1207](/tasks/upstream-pr-submit-1207.md).
