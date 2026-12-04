---
type: task
title: 'Check GemRB.SaveGame argument parsing upstream (slot+version form, docstring example, bad preview)'
description: 'Found by the medium review of pr-upstream-savegame-preview-null, pre-existing on master: SaveGame(slot, version) takes the save-object path, the docstring example matches neither prototype, and a non-sprite preview returns with a Python exception set.'
status: draft
task_state: open
priority: 8
size: S
depends_on: [/tasks/upstream-savegame-preview-null.md]
touches: [.okf/tasks/upstream-savegame-args.md]
tags: [gemrb, upstream, saves, claude-only]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-04T03:40:00Z
---

# Check GemRB.SaveGame argument parsing upstream

**Opened (agent, 2026-12-04):** from the `/code-review medium` of [upstream-savegame-preview-null](/tasks/upstream-savegame-preview-null.md); pre-existing on master `cd2140f1a`, not verified in game.

## Goal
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
