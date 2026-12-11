---
type: task
title: 'Upstream PR: the remaining text-script delimiter skips step past the end of the string'
description: 'ParseText.cpp still skips a quote, "]", ")" or "," with a blind src++ in ParseObject, ParseIdsTarget and the string case, so truncated text actions and triggers read past the string; verify each, fix without rejecting what parses today.'
status: draft
task_state: rejected
priority: 6
size: S
depends_on: [/tasks/upstream-text-action-param-overrun.md]
touches: [gemrb-wt/pr-text-param-blind-skips]
verify_none: the only dsport change is the demo probe tool's print quoting (gemrb_text_action_test.py), checked by running it; the GemRB fix lives on the upstream branch pr-text-param-blind-skips, tested with that probe and the unit tests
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

## Result (2026-12-04)
- Branch `pr-text-param-blind-skips` (worktree `D:\Downloads\gemrb\gemrb-wt\pr-text-param-blind-skips`, on upstream/master 722720dd5, not stacked on pr-text-action-param-overrun: same file, different lines), three signed commits (302ed6d87, 632440434, 643142538):
  - `GameScript: stop IDS symbols at the end of the string` (found by the `/code-review medium`, confirmed): `GetIdsValue` copied the symbol while `IsMySymbol(*symbol)`, which is true for NUL, so `OpenDoor(Player1` copied up to 63 bytes past the string. The loop now also checks `*symbol`.
  - `GameScript: stop object parameters at the end of the string`: a `SkipChar(src)` helper (returns `*src`, advances only if not NUL) for ParseObject's closing quote, ParseIdsTarget's `]` and the nested filters' `)` (`src += Nesting` is now a loop of `SkipChar`).
  - `GameScript: stop string parameters at the end of the string`: the string case's leading quote and the merged-string `*src++` checks (actions and triggers) use `SkipChar`. Same result on every non-NUL character, so nothing that parsed before changes.
- Evidence: the over-reads are 1 to a few bytes and land in heap slack; no crash or visible difference on master (`tools/gemrb_text_action_test.py`, demo, ids `143 OpenDoor(O:Object*)` and `120 StartCutScene(S:CutScene*)`; valid and truncated `OpenDoor`/`SetGlobal`/`StartCutScene` strings). Before (`pr-text-action-param-overrun-install`) and after (`pr-text-param-blind-skips-install`, STL-hardened, `-DUSE_TESTS=ON`) logs match line for line, both alive 15 s. No page heap (gflags) or admin rights on this PC to make a 1-byte over-read fault; the PR says the bugs were found by reading the code.
- Probe tool fix: `gemrb_text_action_test.py` printed each string inside a `"..."` Python literal, which broke on strings containing quotes; it now uses `repr`.
- `/code-review medium` on the branch: 1 important (the IDS symbol over-read, fixed above), 6 pre-existing, 1 nit (no unit test; GemRB has no ParseText test fixture and the over-read needs a memory checker). Action/point findings belong to pr-text-action-param-overrun; the merged-string break, prototype-end and signed `tolower` findings are filed as [upstream-text-parser-review-leftovers](/tasks/upstream-text-parser-review-leftovers.md); `SkipChar` not checking which character it skips is deliberate (every input parses as before).
- Final build re-probed with `OpenDoor(Player1` / `OpenDoor(Player1)` added: same compiles as before, alive 15 s.
- Unit tests: 280 passed, only the 2 known VFS failures. clang-format 17 clean on changed lines, `upstream_check.py lint` 0 findings.
- Texts: `D:\Downloads\gemrb\pr-text\issue-text-param-blind-skips.md`, `pr-text-param-blind-skips.md` (placeholders for the overrun PR's issue/PR numbers). Submit task: [upstream-text-param-blind-skips-submit](/tasks/upstream-text-param-blind-skips-submit.md).

Reopened (user, 2026-12-05): not pushed until the bug and the fix are verified for real, per "Everything verified for real" in [GemRB upstream MR conventions](/reference/gemrb-upstream-mrs.md). Check the evidence above against it: reproduce on a stock setup through the shipped code path with the real trigger, show the fix on that same path (before and after), record both here, rebase onto current upstream/master and rerun `tools/upstream_check.py lint`. If it cannot be verified, set `needs-user` asking for what is missing, or close it. Known gap: The task notes say "unverified"; reproduce with real script text in a running game.

## Re-verification (2026-12-10): no visible effect on a stock setup
- Real trigger, as for the sibling PR: stock BG:EE (only read, its own `action.ids`), text typed through the console's `Console.Exec('ex(...)')` with `tools/gemrb_console_action_bgee_test.py`, on GemRB 0.9.5 (`gemrb-build/ship-install`, the release players run; these ParseText lines are unchanged on upstream/master 56871aa4a).
- Strings tried, one per site kind: `OpenDoor(Player1` (IDS symbol), `Attack("goblin` (quoted object), `SetGlobal("CONTESTB",`, `SetGlobal("CONTESTC"`, `SetGlobal("CONTESTD","GLOBAL",`, `IncrementGlobal("CONTESTE",`, `StartCutScene("cut01"` (string case and merged-string checks). `StartCutScene(` and `SetGlobal(` are rejected earlier as `Malformed scripting action`, so the string case's leading skip cannot start at the NUL that way.
- Result: every string logs only its own `Compiling: '<input>'` line, no junk, no error, no crash; the process is alive after 20 s (log `build/conbgee/ship/run.log` in this worktree, second run). Unlike the sibling's nested-action copy, none of these sites copies the over-read bytes into anything the log or the game shows: the extra bytes past the NUL are heap slack and the parse ends there.
- So "Everything verified for real" is not met, and the user's 2026-12-07 condition (this PR must stand on its own reproduction before the point fix rides along) is not met either. Also against the 2026-12-06 scope rule: the port never feeds truncated text actions to the parser (its scripts and dialogs are compiled from well-formed source), and a 1-byte read into heap slack is not a crash.

## Open questions for the user (2026-12-10)
1. **Close (recommended):** set this task, [upstream-text-param-blind-skips-submit](/tasks/upstream-text-param-blind-skips-submit.md) and [upstream-text-point-param-overrun](/tasks/upstream-text-point-param-overrun.md) to done/rejected with "not verifiable on a stock setup, outside port scope"; branches `pr-text-param-blind-skips` and `pr-text-point-param-overrun` stay unpushed.
2. **Or accept detector evidence:** an MSVC `/fsanitize=address` build of upstream/master, before and after, on the same BG:EE console strings (padded so the input ends at its heap allocation's end). Only worth doing if you count an ASan report on console text as "real"; if yes, set this back to `open` with that answer.

## Closed (user, 2026-12-10)
Rejected (option 1 above): not verifiable on a stock setup through the real path, and outside the port's scope (the port never feeds truncated text actions to the parser). Branches `pr-text-param-blind-skips` and `pr-text-point-param-overrun` stay unpushed. Closed with it: [upstream-text-param-blind-skips-submit](/tasks/upstream-text-param-blind-skips-submit.md), [upstream-text-point-param-overrun](/tasks/upstream-text-point-param-overrun.md).
