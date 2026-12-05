---
type: task
title: 'GemRB.SaveGame: pick the call form by the first argument, fix the docstring example, return NULL on a bad preview (upstream PR)'
description: 'Upstream fix for the three GemRB_SaveGame argument bugs found by upstream-savegame-args: SaveGame(slot, version) reads an int as a string (UB), the docstring example saves then raises SystemError, a bad preview returns with an exception set.'
status: draft
task_state: open
parent: upstream-savegame-args
priority: 8
size: S
depends_on: [/tasks/upstream-savegame-preview-null.md]
touches: [.okf/tasks/upstream-savegame-args-fix.md, .okf/tasks/upstream-savegame-args-fix-submit.md, tests/repro/savegame_args.json]
tags: [gemrb, upstream, saves, claude-only]
verify_none: upstream GemRB fix; proved by the repro tests/repro/savegame_args.json on a GemRB build, not by a dsport scenario
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-05T00:00:00Z
---

# GemRB.SaveGame argument parsing (upstream PR, work half)

First half of the two-task shape ([GemRB upstream MR conventions](/reference/gemrb-upstream-mrs.md)); the user half is [upstream-savegame-args-fix-submit](/tasks/upstream-savegame-args-fix-submit.md). Findings and source trace: [upstream-savegame-args](/tasks/upstream-savegame-args.md), "Findings".

## Goal
A signed commit on a `pr-upstream-savegame-args` branch (from upstream/master, or on top of `pr-upstream-savegame-preview-null` if that PR is still open: same function) plus issue and PR drafts in `D:\Downloads\gemrb\pr-text\`.

## Fix sketch (`gemrb/plugins/GUIScript/GUIScript.cpp`, `GemRB_SaveGame`)
- Choose the form by the first argument: `PyLong_Check(PyTuple_GetItem(args, 0))` → `"i|iO"` (slot), else `"OO|iO"` (save object or None, description). Drop the parse-failure fallback and its `PyErr_Clear`.
- In the object form, require `folder` to be a str (`PyUnicode_Check`, else `TypeError`); a non-None `obj` whose `CObject<SaveGame>` is empty → return `nullptr` (exception already set by `PyCapsule_GetPointer`).
- `preview` not None and `SpriteFromPy` empty with `PyErr_Occurred()` → return `nullptr`. (A str preview is a valid resref for `SpriteFromPy`.)
- Docstring example: `GemRB.SaveGame (None, 'After meeting Dhall')` (new save) and a slot example such as `GemRB.SaveGame (1, -1, GemRB.GetGamePreview ())` (quicksave, as `GUISAVE.QuickSavePressed`); say that leaving out the preview saves an empty preview bmp.
- Stock callers (`GUISAVE.py:160,197`, `pst/GUISAVE.py:283,286`) keep working: check each against the new dispatch.

## Check
Build the PR branch (`tools/gemrb_build.py`, /reference/gemrb-source-build.md), and in a running game (GUIScripts console or a scratch override script) call `GemRB.SaveGame (5, -1)`, `GemRB.SaveGame (None, 'x')`, `GemRB.SaveGame (None, 'x', -1, 3)` before and after: before = garbage/crash, saved-then-SystemError, SystemError; after = slot save, clean new save, TypeError. Quicksave and the save window still work. Then `/code-review medium <branch>`.

## Done when
Commit, drafts and test notes recorded; the -submit task carries the branch name and drafts.

## Result (2026-12-05)
`b5ced102f` (signed `G`) on `pr-upstream-savegame-args` (worktree `D:\Downloads\gemrb\gemrb-wt\pr-upstream-savegame-args`), stacked on `pr-upstream-savegame-preview-null` `d72f40127` (that PR is not pushed yet). `GemRB_SaveGame` now picks `"i|iO"` when the first argument is a `PyLong`, else `"OU|iO"` (`U` = the description must be a str); it converts the save object and the preview before saving and returns `nullptr` if either left an error (`PyErr_Occurred`). Docstring example: `(None, 'After meeting Dhall')` plus the quicksave call; the preview line says a missing one gives an empty preview. Every stock caller (`GUISAVE.py:160,197`, `pst/GUISAVE.py:283,286`) passes an int slot or a save object/None plus a str name: unchanged path.

**Verified in game** (DS1 on each master build, `DS_GEMRB=<install>`, `build_game.py b`; repro `tests/repro/savegame_args.json`):
- Before (`pr-upstream-savegame-preview-null-install`): the three stock forms saved; `SaveGame(1, -1)` aborted on `assert(PyUnicode_Check(obj))` in `PythonConversions.cpp:138` (0xC0000409) and left a garbage save folder `000000001-`; `SaveGame(10, 'After meeting Dhall')` and `SaveGame(None, 'badprev', -1, 3)` each wrote the save, then `SystemError`; `SaveGame(None, 5)` aborted the same way (single-case runs).
- After (`pr-upstream-savegame-args-install`): repro PASS: four saves written (both object forms, quicksave with and without preview), `TypeError`/`ValueError` for the three bad calls and no save written for them.
- Unit tests: 280 passed + the 2 known VFS failures. `upstream_check.py lint`: 0. clang-format 17 on 4300-4365: no replacements.
- Texts: `D:\Downloads\gemrb\pr-text\issue-savegame-args.md`, `pr-savegame-args.md`. Push: [upstream-savegame-args-fix-submit](/tasks/upstream-savegame-args-fix-submit.md).
- `/code-review medium` on the commit: the "important" finding (a bad preview now raises instead of saving) and the `U` description check are the intended change (before, both calls already ended in `SystemError` after saving); `bool`/`IntEnum` as a slot is left as is (they are ints); the version doc now says "0 or less keeps the current one" (`GUISAVE.py` passes 0); the parameter list mixing both forms is pre-existing and left alone.

## Verifier

### Verifier fail 1 (2026-12-05)

Reasons: the verifier passed it, but session.py finish refused: upstream-savegame-args-fix: merge refused (nothing merged), the suite gate (finish-suite-gate): ds1: no suite receipt (D:\Downloads\gemrb\dsport\.claude\worktrees\upstream-savegame-args-fix\build\receipt-ds1.json): run `& "D:\Downloads\gemrb\dsport\.venv\Scripts\python.exe" tools/harness.py --all` in the worktree (after its build), commit, then finish again task upstream-savegame-args-fix has no `verify: [scenario, ...]` (the scenarios that prove it) and no `verify_none: <reason>` line: add one to its task file and commit

- check-done-when: pass - `git log` in the PR worktree shows commit `b5ced102f` signed `G` on `pr-upstream-savegame-args`, stacked on `d72f40127`; `issue-savegame-args.md` and `pr-savegame-args.md` exist in `D:\Downloads\gemrb\pr-text\`; the -submit task names the branch and both drafts; the repro `tests/repro/savegame_args.json` PASSed on the fixed install and crashed with exit code 3221226505 (0xC0000409) on the unfixed install once the cfg pointed at that install's plugins.
- check-scenarios: n/a - the branch adds no scenario under tests/scenarios/, only an upstream repro under tests/repro/ that calls GemRB.SaveGame from Python, the way GUISAVE does.
- check-loosened: pass - `git diff main...HEAD -- tests/` only adds `tests/repro/savegame_args.json` and changes no existing expect, wait or timeout.
- check-todo-delta: n/a - this is an upstream GemRB fix, not a translator task.
- check-followups: pass - `git diff main...HEAD --name-only -- .okf/tasks` lists only this task and its existing -submit twin, so the branch files no new tasks.
