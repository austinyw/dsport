---
type: task
title: 'Check GemRB.SaveGame argument parsing upstream (slot+version form, docstring example, bad preview)'
description: 'Found by the medium review of pr-upstream-savegame-preview-null, pre-existing on master: SaveGame(slot, version) takes the save-object path, the docstring example matches neither prototype, and a non-sprite preview returns with a Python exception set.'
status: draft
task_state: done
priority: 8
size: S
depends_on: [/tasks/upstream-savegame-preview-null.md]
touches: [.okf/tasks/upstream-savegame-args.md, .okf/tasks/upstream-savegame-args-fix.md, .okf/tasks/upstream-savegame-args-fix-submit.md, .okf/engine/gemrb-facts.md]
tags: [gemrb, upstream, saves, claude-only]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-04T03:40:00Z
---

# Check GemRB.SaveGame argument parsing upstream

**Opened (agent, 2026-12-04):** from the `/code-review medium` of [upstream-savegame-preview-null](/tasks/upstream-savegame-preview-null.md); pre-existing on master `cd2140f1a`, not verified in game.

## Goal
**Result (2026-12-05):** all three are real upstream bugs (source trace); fix and PR filed as proposed [upstream-savegame-args-fix](/tasks/upstream-savegame-args-fix.md) + -submit.
Know whether these are real bugs worth an upstream issue/PR (two-task shape, [GemRB upstream MR conventions](/reference/gemrb-upstream-mrs.md)); if so, make the fix.

## Context
`gemrb/plugins/GUIScript/GUIScript.cpp` `GemRB_SaveGame` tries `"OO|iO"` (save, name, version, preview) first and falls back to `"i|iO"` (slot, version, preview) only if that parse fails:
- `GemRB.SaveGame(5, -1)` parses as the first form (obj = 5, folder = -1): `CObject<SaveGame>(5)` fails ("Bad CObject extracted", exception left set) and `PyString_AsStringObj(-1)` gets an int. So the slot form with a version and no preview misroutes. Stock quicksave (`GUISAVE.QuickSavePressed`, `(Slot, -1, preview)`) is not affected: the preview capsule cannot fill the `i`, so the first parse fails and the slot form runs (26efe5a0c "fixed quicksaving regression" is that call).
- The docstring example `GemRB.SaveGame (10, 'After meeting Dhall')` matches neither prototype.
- A preview that is neither None nor a sprite: `SpriteFromPy` → `CObject<Sprite2D>` leaves an exception set, and the function returns a value anyway (SystemError in the caller).
- Nit: leaving out the preview (or passing None) writes a 0-byte `<game>.bmp`; the save is listed with a blank preview (`BMPImporter` logs "Not a valid BMP File"). Docstring does not say so.
- Likely fix: choose the form by `PyLong_Check` on the first argument instead of by parse failure.

## Done when
Either a reproduction plus an upstream work task (and its -submit), or a note why each is not a bug.

## Findings (agent, 2026-12-05; source trace on upstream/master `722720dd5`, not run in game)
All three are real; only non-stock callers reach them (every stock call, `GUISAVE.py:160,197` and `pst/GUISAVE.py:283,286`, takes the intended path).
- **`SaveGame(slot, version)`**: parses as the object form. `CObject<SaveGame>(5)` leaves a `ValueError` from `PyCapsule_GetPointer` set and gives an empty holder, then `PyString_AsStringObj(-1)` runs `PyUnicode_KIND`/data access on a `PyLong`: undefined behaviour (garbage name or crash), not a clean error.
- **Docstring example `(10, 'After meeting Dhall')`**: same path; the empty holder is the "new save" branch of `SaveGameIterator::CreateSaveGame`, so it *does* write a new save named "After meeting Dhall", then returns an int with the exception still set, so the caller gets `SystemError`. The working form is `(None, 'After meeting Dhall')` (what `GUISAVE.py:197` passes for a new slot).
- **Bad preview**: `SpriteFromPy` accepts a sprite or a str resref; anything else goes through `CObject<Sprite2D>` and leaves an exception set, and the save still runs: `SystemError` after saving.
- The 0-byte bmp nit stands (docstring gap only).

Fix and upstream PR: [upstream-savegame-args-fix](/tasks/upstream-savegame-args-fix.md) + [upstream-savegame-args-fix-submit](/tasks/upstream-savegame-args-fix-submit.md), both `proposed`; the in-game reproduction is part of the fix task's check.
