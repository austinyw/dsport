---
type: lesson
title: "GemRB practicalities"
description: "Engine behaviours found the hard way (script passes, DLG order, ids, TLK, Esc crash, travel, clicks, hidden desktop input)."
status: draft
tags: [gemrb, lessons, engine]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-11-24T07:51:15Z
sources:
  - id: plan-md
    resource: git:77ea09f:PLAN.md
    title: "PLAN.md §4 lessons (removed; content moved here)"
---

# GemRB practicalities

**GemRB side:** bundle `D:/Downloads/gemrb/gemrb/.okf/subsystems/gamescript.md`, `D:/Downloads/gemrb/gemrb/.okf/architecture/main-loop.md`, `D:/Downloads/gemrb/gemrb/.okf/subsystems/guiscript.md`; doc `D:/Downloads/gemrb/gemrb-wt/ship/gemrb/docs/en/EngineChanges.txt`; source `D:/Downloads/gemrb/gemrb-wt/ship/gemrb/core/` ([map](/engine/index.md#gemrb-side-map)).

Links and verified source facts: [GemRB reference](/reference/gemrb-reference.md). Summaries elsewhere: [GemRB script execution](/engine/gemrb-script-execution.md), [Dialog evaluation order](/engine/dialog-evaluation-order.md).

## DLG evaluation order
- Roots: first true in trigger order. Every condition combination needs a root. OR-merge conditions per target; clone states that need pre-actions (never mutate shared ones).
- Text-less continues: **highest-index true wins**, so the unconditional one goes at index 0.
- Actions are queued and run *after* the next state's triggers are evaluated (reply and continue triggers alike). Dialog transition actions are queued on the speaker and run when the **next** choice is made (or the dialog ends); the harness matches them through the DT trace variable.

## Area-script execution (GameScript.cpp/Map.cpp/Game.cpp)
- Blocks are evaluated in order. With `Continue()`, a later block's condition is evaluated after the earlier block has *queued* its actions, but before they run (SetGlobal is queued). So all blocks in one pass see the values from before that pass.
- Maps are `IF_NOINT`: while an action is queued on the area, no new block starts.
- `OnCreation` fires once per Scriptable construction. `MAX_MAPS_LOADED` is 1, but master areas (mastarea.2da) stay loaded, so OnCreation is no "party entered" signal: use the DS_AREA guard. A loaded area with no party member does not evaluate its script blocks (`Map::UpdateScripts`: `Update()` only `if (has_pcs)`, else just `ProcessActions()` for a master area with actors; task ds2-area-init-resume-guard, 2026-12-10), so an area init cut by a travel waits at its resume point (`P<area>` stays n) and goes on when the party returns; only actions already queued can still finish in the background. Scenario `ds2_area_init_leave`. Those queued actions land before the new area's init (task ds2-area-init-queued-actions-travel, 2026-12-10): an init response starts with `FadeToColor`, and while a fade runs `GlobalTimer::Update` runs no scripts at all, so the travel (the party's queued `LeaveAreaLUA`s) and the rest of the left area's response run in the same tick once the fade ends, and the new area's init can only match on a later tick (after its own fade). Measured: on arrival in D2RG45 `DS_AREA` was still D2RG32's 1050 (its leftover response had finished), then D2RG45's 1069; `PD2RG32` stayed 2 and TU2976 = 11 for 6 s (scenario `ds2_area_init_queued_travel`). A travel must move every PC: `LeaveAreaLUA` moves only the actor that runs it, and one PC left behind keeps the area's script blocks running (`has_pcs`): with Player1 alone moved, D2RG32's init ran on (`PD2RG32` 2 -> 7 -> 0) and set TU2976 back to 1 within 6 s. Translated exits do it per player (`ActionOverride(PlayerN,LeaveAreaLUA(...))`); a scenario needs one `do` per `who`.

## Resources and ids
- Area resrefs are at most 6 chars. `SetTimer` repeats=0 fires once.
- stdout only flushes on a clean `GemRB.Quit()`.
- Demo `.ids` files lack most actions/symbols: use our generated ids ([GemRB id tables](/engine/gemrb-id-tables.md)). The demo object.ids had only Myself/Player1.
- GemRB merges `unhardcoded/shared/gemact.ids` (ids 392-399, e.g. 395 StartDialogOverride, 396 SetToken2DA) into action.ids: our extra actions use 400+ (a shared number makes one action run as the other).
- The demo `effects.ids` maps only opcodes 0xc and 0x96: any other item/spell effect is silently dropped. The port ships GemRB's `unhardcoded/bg2/effects.ids` in `gemrb/override` (GemRB does not load `unhardcoded/bg2` for our game type).
- A V1.0 CRE has a fixed 38 item slots (`CREImporter`): new inventory slots must reuse a slottype row, not append one. Slot-type bit 15 is `SLOT_INVENTORY`; new slot kinds start at bit 16 ([Item conversion](/conversion/item-conversion.md)).
- TLK strrefs aren't bounds-checked. The demo UI requests strref 9371: past the end, GemRB reads string text as an entry header ("Invalid seek position"). The build pads the TLK to 9400 entries.
- Strref -1 is safe for `GetString` (it takes the override branch) but not for `TLKImporter::GetStringBlock`, which seeks to `18 + 26*0xFFFFFFFF` ("Invalid seek position 4294967288 in file dialog.tlk"). Engine strings come from `strings.2da` (rows by `HCStrings` index, blank = -1). `Game::AddJournalEntry` passes `JournalChange` (row 28) to `GetStringBlock` on every journal add, so `gemrb/override/strings.2da` sets that row to 0: strref 0 returns early with no text or sound (d1rg29-tlk-negative-strref).
- The core calls `GUIWORLD.OpenContinueMessageWindow`/`OpenEndMessageWindow` by name, so they can be wrapped from our scripts ([Dialog continue window](/engine/dialog-continue-window.md)).

## Esc crash
Esc that no view consumes makes `Window::OnKeyPress` hide the focused window. If that is GAMEWIN, the screen goes black and the next mouse event hits `assert(target->IsVisible())` in Window.cpp:565. Found from crash dumps (`%LOCALAPPDATA%\CrashDumps`; the assert text is in the dump as UTF-16). Fix: [Esc guard](/engine/esc-guard.md), installed by timer *after* EnterGame (a window focuses the first focusable subview added to it, and EnterGame runs before GameControl is added).

## Travel and placement
- `GemRB.MoveToArea` keeps the party's old coordinates; arriving off the new map, a later `JumpToPoint` does nothing. Travel with `LeaveAreaLUA(area,"",[x.y],0)` per PC, also within the same area.
- Object 248 is placed 8 times in D1RG02, plus 4 clones: `"DS248"` is ambiguous.

## Clicks and input
- GemRB hit-tests creatures by the selection circle at the feet (`Selectable::IsOver`), not the sprite; a placed creature may stand elsewhere than its ARE point (moved off blocked cells). A click-talk needs the button held across frames. `Dialogue(obj)` uses the *speaker's* dialog (BD_SOURCE): not a test for party-initiated talk.
- On the hidden desktop SDL answers WM_MOUSELEAVE by moving its mouse to the real cursor (screen 0,0 there): the harness centres the window's client area on (0,0) and waits a frame after the first move (GameControl picks the object under the mouse once per frame). Never send a move with the button held (a drag).
- Posted WM_KEYDOWN needs the scancode in lParam bits 16-23, or SDL drops it.
