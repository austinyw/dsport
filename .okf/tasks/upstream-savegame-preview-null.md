---
type: task
title: 'Offer a null-preview fix for GemRB.SaveGame to GemRB upstream'
description: 'On master GemRB_SaveGame leaves preview = nullptr when no 4th argument is given and calls SpriteFromPy(nullptr), which crashes (0xC0000005); an explicit None then reaches PutImage with an empty sprite.'
status: draft
task_state: done
priority: 3
size: S
depends_on: []
touches: [.okf/tasks/upstream-savegame-preview-null.md, .okf/tasks/upstream-savegame-preview-null-submit.md, .okf/tasks/upstream-savegame-args.md, tests/repro]
tags: [gemrb, upstream, saves, claude-only]
verify_none: 'the fix is in GemRB, not dsport; its proof is tests/repro/savegame_console_no_preview.json run against the unfixed and fixed GemRB builds (DS_GEMRB), which the stock-GemRB suite receipt cannot hold'
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-03T12:00:00Z
---

# Offer a null-preview fix for GemRB.SaveGame to GemRB upstream

**Upstream workflow (user decision, 2026-12-01):** do the change, test it, and commit it on `pr-<slug>` ready to push to `origin` (`austinyw/gemrb`), with the adversarial self-review in [GemRB upstream MR conventions](/reference/gemrb-upstream-mrs.md) ("Perfect commits"), and one `/code-review medium <target>`. The task ends `done`; [upstream-savegame-preview-null-submit](/tasks/upstream-savegame-preview-null-submit.md) is the user's push.

**Result (2026-12-04):** `6db1b68e0` (signed) on `pr-upstream-savegame-preview-null` (worktree `D:\Downloads\gemrb\gemrb-wt\pr-upstream-savegame-preview-null`, on upstream/master `cd2140f1a`): `GemRB_SaveGame`'s `preview` defaults to `Py_None`, one line. A missing preview now behaves like an explicit `None` (save written, 0-byte preview BMP, listed, `GetPreview` → None); writing no BMP instead would hide the save from the iterator. Repro `tests/repro/savegame_no_preview.json` (run with `DS_GEMRB` = the branch's install): 0xC0000005 before, pass after. Unit tests 280 passed + the 2 known VFS failures; `upstream_check.py lint` 0; clang-format 17 clean; `/code-review medium`: nothing introduced, 3 pre-existing parsing bugs + 1 doc nit filed as [upstream-savegame-args](/tasks/upstream-savegame-args.md). Texts: `D:\Downloads\gemrb\pr-text\issue-savegame-preview-null.md`, `pr-savegame-preview-null.md`. Push: [upstream-savegame-preview-null-submit](/tasks/upstream-savegame-preview-null-submit.md).

## Goal
`GemRB.SaveGame(save, name)` and `GemRB.SaveGame(slot)` without a preview do not crash on master.

## Context
- Found by [master-save-load-crash](/tasks/master-save-load-crash.md) (2026-12-03): our harness called `GemRB.SaveGame(None, name)` and master (1900789bd) died with 0xC0000005 right after `[LoadScreen] close`. The port now always passes `GemRB.GetGamePreview()` (`DSHarness.SaveAs`), so this is a fix for other callers (mods, old scripts), not for us.
- `gemrb/plugins/GUIScript/GUIScript.cpp` `GemRB_SaveGame`: `PyObject* preview = nullptr;` and `if (preview != Py_None) areaPic = SpriteFromPy(preview);` — with no 4th argument `SpriteFromPy(nullptr)` runs `PyObject_TypeCheck(nullptr, …)`. Introduced by the preview refactoring (b22935ed2 "SaveGameIterator: resolve fixme about image generation location"); 26efe5a0c (2026-08-08) fixed the quicksave parse but not the default. 0.9.5 made the preview inside `DoSaveGame`, so its `SaveGame` took no preview.
- With an explicit `None`, `areaPic` stays empty and `DoSaveGame` calls `im->PutImage(&outfile, nullptr)` (`SaveGameIterator.cpp`, "Write the area preview image"): check whether the BMP writer survives that.
- Upstream status: check open PRs/issues first ([check-gemrb-prs](/tasks/check-gemrb-prs.md)).

## Approach
- Initialise `preview` to `Py_None` (or test `preview && preview != Py_None`); when no preview is given, either make one with `core->GetGame()`'s area preview as `GemRB_GetGamePreview` does, or skip writing the BMP / write a blank one. Match what the docstring promises.
- Test on a master build with the demo or the DS harness scenario `save_fixture` changed back to a 2-argument call (scratch only).

## Done when
The fix is staged on `pr-upstream-savegame-preview-null` in `D:\Downloads\gemrb\gemrb` with issue/PR texts in `D:\Downloads\gemrb\pr-text`, reviewed at `medium`.

## Depends on
- None

Reopened (user, 2026-12-05): not pushed until the bug and the fix are verified for real, per "Everything verified for real" in [GemRB upstream MR conventions](/reference/gemrb-upstream-mrs.md). Check the evidence above against it: reproduce on a stock setup through the shipped code path with the real trigger, show the fix on that same path (before and after), record both here, rebase onto current upstream/master and rerun `tools/upstream_check.py lint`. If it cannot be verified, set `needs-user` asking for what is missing, or close it. Known gap: Show the crash and the fix through the stock save path, not only a scratch call.

## Verified for real (unattended worker, 2026-12-05)
- **Trigger:** GemRB's stock in-game Python console (Ctrl+Space, `Console.py` → `Console::Exec`, loaded for every game at `QF_ENTERGAME`) with the documented call `GemRB.SaveGame(None, 'console')` (no optional preview), typed and run with Enter. The bundled GUIScripts always pass `GetGamePreview()`, so the console (and mods/scripts) is how a user meets it.
- **Builds:** branch rebased onto upstream/master `e4bb74900` → `d72f40127` (signed `G`); `savegame-base` = unfixed `e4bb74900` (removed afterwards), `pr-upstream-savegame-preview-null` = the same plus the one-line fix. Each with the DS1 game built for it (`DS_GEMRB=<install>`, `build_game.py b`).
- **Repro:** `tests/repro/savegame_console_no_preview.json` (posted keys on the hidden desktop; `harness.py` key step now takes `ctrl+space`). The `console_typed` shot shows the console open with the command typed.
  - before (unfixed master): `FAIL ... no done event (crash? exit code 3221225477)` (0xC0000005) right after Enter.
  - after (fix): `PASS expects 1/1`: the save is written and listed by `GetSaveGames`.
- `tools/upstream_check.py lint` on the rebased branch: 0 findings. Issue/PR drafts in `pr-text` now give the console steps.

**Verifier fail 1 fixed (2026-12-05):** added `verify_none` (the proof is the repro against two GemRB builds, outside the stock suite receipt); merged main (`8ad7181`, which fixed `ds2_death_give` via ship-getpc-onlyalive); suites on that merge: DS1 135/135, DS2 17/18 with only `ds2_journal_end` failing, as in main's own receipt (`17a71fb`).

## Verifier

### Verifier fail 1 (2026-12-05)

Reasons: the verifier passed it, but session.py finish refused: upstream-savegame-preview-null: merge refused (nothing merged), the suite gate (finish-suite-gate): ds2: no suite receipt (D:\Downloads\gemrb\dsport\.claude\worktrees\upstream-savegame-preview-null\build\receipt-ds2.json): run `& "D:\Downloads\gemrb\dsport\.venv\Scripts\python.exe" tools/harness.py --all --ds2` in the worktree (after its build), commit, then finish again task upstream-savegame-preview-null has no `verify: [scenario, ...]` (the scenarios that prove it) and no `verify_none: <reason>` line: add one to its task file and commit

- check-done-when: pass - I ran `tools/harness.py tests/repro/savegame_console_no_preview.json`: the unfixed build ends `FAIL ... exit code 3221225477` and the signed fix `d72f40127` (on upstream/master `e4bb74900`) passes, lint reports 0 findings, and both pr-text drafts exist.
- check-scenarios: pass - The new repro opens the stock console with Ctrl+Space, types `GemRB.SaveGame(None, 'console')` and presses Enter; it deletes any old 'console' save first, so the check that the save is listed reads something the game wrote, not a value the scenario set.
- check-loosened: pass - `git diff main...HEAD -- tests/` only adds `tests/repro/savegame_console_no_preview.json` and changes no existing expect, wait or timeout.
- check-todo-delta: n/a - This is an upstream GemRB fix, not a translator task.
- check-followups: pass - The branch adds no task files; the index changes only move this task to done, unblock `-submit`, and relist the existing `upstream-savegame-args-fix`, which is separate scope.
