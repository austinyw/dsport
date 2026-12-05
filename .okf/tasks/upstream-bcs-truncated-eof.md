---
type: task
title: 'Upstream PR: a BCS truncated inside a response hangs the loader; other silent BCS stops'
description: 'ReadResponse loops forever at EOF (ReadLine returns Error and leaves the old line), CacheScript drops the rest of a script silently when the line after a block is not CR, and ReadResponse may index actionflags with an invalid action ID.'
status: draft
task_state: done
priority: 5
size: S
depends_on: [/tasks/upstream-bcs-null-response-set.md]
touches: [gemrb-wt/pr-bcs-truncated-eof]
verify_none: upstream GemRB engine PR; proven by tools/gemrb_bcs_truncated_bgee_test.py before/after runs on stock BG:EE, no dsport scenario covers it
tags: [gemrb, upstream, scripts, claude-only]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-03T18:00:00Z
---

# Upstream PR: truncated BCS hangs the loader

## Goal
A compiled script cut off anywhere (or with stray lines) loads without hanging and logs the script name; no out-of-bounds flag reads.

**Result (2026-12-05):** verified for real on stock BG:EE (cut-off shipped `BALDUR.bcs` via `ModPath`): master hangs loading it, the branch logs once and starts the game; ready for the `-submit` task once #2620 lands.

## Context
Found by `/code-review medium` on [upstream-bcs-null-response-set](/tasks/upstream-bcs-null-response-set.md) (2026-12-03), pre-existing, not verified by a run:
1. `GameScript::ReadResponse` (ParseBCS.cpp ~266) reads the line after each action and loops until it starts with `RE`. At EOF `DataStream::ReadLine` returns `Error` without clearing `line` (DataStream.cpp ~112), so a file cut off after an action never ends the loop and pushes actions until memory runs out. Check ReadLine's return (also in ReadAction/ReadTrigger/ReadObject loops).
2. `CacheScript` (GameScript.cpp ~1850) reads and ignores the line after each block without checking it is `CR`; when the stream is out of step the next `ReadResponseBlock` sees a non-CR line and the rest of the script is dropped with no log. Log the same error as the null-block check (or when stopping before EOF).
3. Check `ReadResponse` ~248-259: after logging "Invalid script action ID!" it still reads `actionflags[aC->actionID]` (line ~259); if the ID can be >= MAX_ACTIONS, that is an out-of-bounds read like the one fixed in [upstream-bcs-trigger-id-bounds](/tasks/upstream-bcs-trigger-id-bounds.md).
Test like `tools/gemrb_bcs_null_rs_test.py` (append a block cut off after an AC line, without `RE`/`RS`/`CR`/`SC`). Same upstream workflow as other PR tasks, plus a `-submit` task. May fold into one PR if all three are small.

## Progress (2026-12-03)
- **Branch** `pr-bcs-truncated-eof` (`D:\Downloads\gemrb\gemrb-wt\pr-bcs-truncated-eof`), **stacked** on `pr-bcs-null-response-set` (`2fdff3da0`, same `CacheScript` check): one new signed commit `90421bdae` `GameScript: stop at a truncated or out of step script block`. `ReadResponse` (ParseBCS.cpp ~266) also breaks when `ReadLine` returns `Error`; `CacheScript` (GameScript.cpp ~1845) now checks the line closing each block is `CR` in the same condition as the null check, with one message `Script <name> has a broken or truncated block, ignoring it and the rest of the script!` (block dropped, earlier blocks kept).
- Item 3 is **not a bug**: the invalid-ID branch sets `aC->actionID = 0` before `actionflags[aC->actionID]` is read.
- The other `ReadLine` loops are safe: `ReadTrigger`, `ReadResponseSet`/`ReadResponse` and `ReadResponseBlock` use a fresh local `line`, which stays empty at EOF and fails the marker check.
- **Real files**: a Python emulation of the parser (scratch, `build/bcscheck.py` in the worktree, not committed) over 695 BCS (the demo's 6 and the port's 689 in `build/ds1` / `work`) found every block closed by `CR` and every file ending at `SC`, so the stricter check drops nothing from well-formed scripts. No BG/IWD/PST BCS were on this PC.
- **Test** `tools/gemrb_bcs_null_rs_test.py <install> <name> eof|nocr` (new modes). Baseline `gemrb-build\pr-bcs-null-response-set-install`: `eof` hangs on loading AR0100.bcs (log grew to 9.5 M lines of "Got confused parsing object line" in 15 s, DayNight never runs); `nocr` keeps the block silently. Fix `gemrb-build\pr-bcs-truncated-eof-install`: all four modes (`eof`, `nocr`, `rs`, `co`) alive after 15 s, error logged once, DayNight runs.
- clang-format 17 on the changed lines: clean; `tools/upstream_check.py lint`: 0 findings.
- Texts: `D:\Downloads\gemrb\pr-text\issue-bcs-truncated-eof.md` / `pr-bcs-truncated-eof.md`. Push and PR: [upstream-bcs-truncated-eof-submit](/tasks/upstream-bcs-truncated-eof-submit.md).
- **Review** (`/code-review medium`, 2026-12-03), no code change: (a) a file ending right after a complete block's `RS` (no closing `CR`/`SC`) now loses that block: kept on purpose, it is a truncated file, none of the 695 real files has that shape, and keeping it would also keep half-read responses (both look the same at load time); (b) the `CR` prefix compare over a 10-char read matches the existing marker checks. Pre-existing: `triggerflags` read before the ID check and an unknown trigger ending the condition early are the [trigger ID PR](/tasks/upstream-bcs-trigger-id-bounds.md); stale-line reads inside a cut-off action and the partly-read script staying in `BcsCache` (error logged once per session) are harmless now that such a block is dropped; not filed.
- **Result:** done. Push and PR: [upstream-bcs-truncated-eof-submit](/tasks/upstream-bcs-truncated-eof-submit.md).

Reopened (user, 2026-12-05): not pushed until the bug and the fix are verified for real, per "Everything verified for real" in [GemRB upstream MR conventions](/reference/gemrb-upstream-mrs.md). Check the evidence above against it: reproduce on a stock setup through the shipped code path with the real trigger, show the fix on that same path (before and after), record both here, rebase onto current upstream/master and rerun `tools/upstream_check.py lint`. If it cannot be verified, set `needs-user` asking for what is missing, or close it. Known gap: The evidence was a Python emulation of the parser over the BCS files; run the real GemRB on a truncated / out-of-step BCS instead.

Note (2026-12-05): its base PR #2620 is in review round 1 ([upstream-bcs-null-response-set-review](/tasks/upstream-bcs-null-response-set-review.md)), which moves the check into the block reader; rebase onto that result and re-check whether this change is still needed as written.

## Rebased after #2620 round 1 (2026-12-05)
By [upstream-bcs-null-response-set-review](/tasks/upstream-bcs-null-response-set-review.md): `pr-bcs-truncated-eof` is now `debb64df5` (#2620 reworked) + `e4ab901c5` `ReadResponseBlock: reject a truncated or unclosed script block`. The closing-`CR` check moved from `CacheScript` into `ReadResponseBlock` (lynx on #2620: detect it where it is read, keep no invalid block); message `Script block truncated or not closed, ignoring it and the rest of the script!`. The `90421bdae` / `2fdff3da0` notes above are history (`backup/pr-bcs-truncated-eof-r0`). Retested rs/co/eof/nocr; `pr-text\pr-bcs-truncated-eof.md` updated ("Builds on #2620").

## Verified for real (2026-12-05)
Real GemRB on the stock BG:EE install (`tools/gemrb_bcs_truncated_bgee_test.py <install> <name> ac|half|none`): the shipped `BALDUR.bcs` (33279 bytes, read from the BIFFs) cut off and served through the stock `ModPath` cfg key (game folder only read), new game with IMOEN, 25 s. This is the real trigger: a compiled script cut off as a broken download or mod copy leaves it, loaded by the shipped path (`Game` global script -> `CacheScript`).
- **Before** = `gemrb-build\pr-bcs-trigger-id-bounds-install` (#2608, merged as upstream/master `e4bb74900`; same BCS reader as master): `ac` (cut to 11026 bytes, right after the first action's `AC` in a middle block) and `half` (16639 bytes, inside an object line) both hang loading `BALDUR.bcs`: 19.1 M / 19.9 M "Got confused parsing object line" lines and 2.0-2.1 GB of memory after 25 s, the game never starts.
- **After** = `gemrb-build\pr-bcs-truncated-eof-install` (`e4ab901c5`, sources unchanged since the build): both cuts log `Script block truncated or not closed, ignoring it and the rest of the script!` once and the game starts (`TRUNCTEST in game`, ~410 MB). `none` (the unchanged shipped file): no error, game starts.
- Branch still on current upstream/master `e4bb74900` (fetched 2026-12-05), no rebase needed; `tools/upstream_check.py lint`: 0 findings.
- `pr-text\pr-bcs-truncated-eof.md`: the Python parser-emulation claim (695 scripts) is replaced by the BG:EE before/after and the unchanged-file control run.
- Still stacked on #2620 (in review); the `-submit` task waits for it as before.

## Verifier

### Verifier fail 1 (2026-12-05)

Reasons: the verifier passed it, but session.py finish refused: eceipt-ds1.json): run `& "D:\Downloads\gemrb\dsport\.venv\Scripts\python.exe" tools/harness.py --all` in the worktree (after its build), commit, then finish again ds2: no suite receipt (D:\Downloads\gemrb\dsport\.claude\worktrees\upstream-bcs-truncated-eof\build\receipt-ds2.json): run `& "D:\Downloads\gemrb\dsport\.venv\Scripts\python.exe" tools/harness.py --all --ds2` in the worktree (after its build), commit, then finish again task upstream-bcs-truncated-eof has no `verify: [scenario, ...]` (the scenarios that prove it) and no `verify_none: <reason>` line: add one to its task file and commit

- check-done-when: pass - My runs on stock BG:EE show the master-equivalent build hanging on a truncated `BALDUR.bcs` (`ac`/`half`: 18–20 M "confused" lines, about 2 GB, game never starts), while the `e4ab901c5` build logs "Script block truncated or not closed" once and reaches `TRUNCTEST in game`, the unchanged-file control loads cleanly, the branch contains upstream/master `e4bb74900`, and `upstream_check.py lint` reports 0 findings.
- check-scenarios: n/a - The branch adds or changes no `tests/scenarios/` files; the new tool loads the cut script through the shipped `Game` global-script path in real GemRB.
- check-loosened: n/a - `git diff main...HEAD --stat` shows no changes under `tests/`.
- check-todo-delta: n/a - This is an upstream GemRB engine PR task, not a translator task.
- check-followups: pass - The branch files no new task files; it only moves the already-existing `upstream-bcs-truncated-eof-submit` entry in `index.md`.

Fixed (2026-12-05): added `verify_none`; built DS1/DS2 in the worktree and ran the suites on the final code: DS1 136/136, DS2 17/18 (only `ds2_journal_end`, which also fails on main's baseline); receipts in `build/receipt-ds1.json` / `receipt-ds2.json`.

**Closed (2026-12-05):** the verified branch was merged into main (`1389178`) but the task was left `open`; reclaimed only to mark it done. Push and PR stay with [upstream-bcs-truncated-eof-submit](/tasks/upstream-bcs-truncated-eof-submit.md) once #2620 lands.

