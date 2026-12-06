---
type: reference
title: "DS2 REQUEST codes (DSUN.EXE overlay 35)"
description: "What each DS2 GPL REQUEST code does, read from DS2 DSUN.EXE's REQUEST dispatcher, which DS1 codes keep their meaning, and what the translator maps."
status: draft
tags: [ds2, gpl, request, dsun-exe, reference]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-03T00:00:00Z
sources:
  - id: dsun2
    resource: "D:/Downloads/gemrb/games/Dark Sun 2/DSUN.EXE (GOG 1.10 CD), overlay 35 at file 0x8BDC0"
    title: "The REQUEST dispatcher (+0x165), jump table (+0x6C7), codes 1-53; read 2026-12-03 with tools/x86dis16.py"
  - id: opends-elevator
    resource: ref/opends/docs/reports/elevator-digs-2026-11-02.md
    title: "OpenDS: the dispatcher's location and arms 37-39 (its 'elevator' names are wrong: 37 is a fade, 39 the transition line)"
  - id: opends-requests
    resource: ref/opends/tools/gpl-disasm/syms/requests.toml
    title: "DS1 REQUEST names (codes 1-20; translate/actions.py _REQ)"
---

# DS2 REQUEST codes

DS2's VM opcode 0x22 (resident 0xD444) far-calls the dispatcher at overlay 35 + 0x165 (file 0x8BF25). Arguments: `[bp+6]` code, `[bp+8]` who (si), `[bp+0xA]` dword a, `[bp+0xE]` dword b; the return value (di) is what a REQUEST inside an expression reads. `bx = code - 1`, bound 0x34 (codes 1-53), `jmp [cs:0x6C7 + 2*bx]`. Several arms push a callback (segtab selector 0x660, overlay 35 entries) and jump to a shared loop (ovr35+0x1A68) that runs it on every object matching `who`.

Read it with `tools/x86dis16.py --ds2-request N...` (a small 16-bit decoder: no disassembler is installed and pip installs are not allowed). Far-call segment words in overlay code are segtab byte offsets: record = word >> 3; class 1 records are resident code (file = 0x5200 + start_para*16 + off), class 3 are stub blocks (opends `ovr-map.py --json` gives each stub's overlay and entry). DGROUP is at file 0x4D000.

## DS1 codes in DS2
Arms 1-13, 15, 17-20 have the same shape as DS1's (requests.toml): 1/4 share one body with a flag (REST_RAISE/REST), 2 per-door, 3 returns a value, 5 and 18 run a per-match callback (18's writes combat +0x15, DS2's allegiance, field 23), 6 a cinematic byte, 7 (who, a, b), 9 per-match TRANSFORM, 10-13 cell flags 0x40/0x80 through the same routine as 31/32, 17 at cell (a*16, b*16), 19 sets the game-over byte, 20 returns a count. **14 (ARENA_BOUT) and 16 (MUSIC_LEVEL) are empty functions in DS2** (14 is `push bp; mov bp,sp; pop bp; retf`, 16 shares the do-nothing arm of 42/43); no DS2 script calls them, and the translator ignores them on DS2 (`actions.DS2_EMPTY_REQ`) so ARENA_BOUT's DS1 object ids never fire.

## DS2 codes the scripts call
| Code | Arm (cs:) | What it does | Translator |
|---|---|---|---|
| 29 | 0x51F → 0x1F45 | SAVE_LOCALS: copies four buffers (9, 0x40, 0x28, 0x1A4 bytes: lflag, lnum, lbignum, lstr) to a save area; always right before a CALL_GLOBAL | nothing (IE locals are per chunk) |
| 30 | 0x527 → 0x1FB7 | RESTORE_LOCALS: copies them back after the call | nothing |
| 31 / 32 | 0x52F / 0x53F | set / clear map flag 4 on cell (a, b) | TODO |
| 33 | 0x562 | MAP_BORDER: a, b = x*1000+y; stores the cell rectangle (a) to (a + b) in pixels, clamped to 128x98 cells, at [14D7..14DD]; the camera ([1408]/[140A]) is clamped to it and the automap uses it ("BORDER: %d/%d %d/%d") | TODO: [ds2-sub-map-regions](/tasks/ds2-sub-map-regions.md) |
| 34 | 0x623 | OVERHEAD_MAP: byte [4459] = a (0-24); the automap loads BMP `region*25 + a + 20100` | TODO: same task |
| 35 | 0x62C | byte [4458] = a (saved with 33/34 by overlay 23) | not called |
| 37 | 0x657 | FADE: b = 0 → [14E5] = 1, palette zeroed (a = 1 also clears the screen to 0xF0 first); b = 1 → [14E5] = 0, the region's PAL faded in over steps | `FadeToColor([1.0],0)` / `FadeFromColor([20.0],0)` |
| 38 | 0x63D | VIEW_CELL: the view moves to cell (a, b) (resident 0x219E3, the same call overlay 32 uses with the border origin); called with GETXY's cell | `MoveViewObject(<GETXY object>,0)` or `MoveViewPoint` |
| 39 | 0x3E3 | TRANSITION_LINE: byte 0x370:[4] = b, INTRb.VOC at the next region change | `PlaySoundNotRanged("INTRn")` (ds2-region-entry-speech) |
| 44 | 0x4D4 → 0x22E0 | SPEECH: if [13F7] (speech on), play voice line a: the loose `SPCHn.VOC` (ids 50-300) | `PlaySoundNotRanged("SPCHn")`; build_ds2 writes spch<n>.wav |
| 49 | 0x1FB → callback 0x259D | SET_FIELD: field a of every match = b. Combat records: 0 id (+6), 13/14 words +0/+2, 18/19 +0xE/+0xF, 23 allegiance (+0x15), 25 flags (+0x18), 32 facing (+0x1F, then the sprite is redrawn), 33 +0x20; other object kinds take others (3, 7) | 0 → rename (ALIAS), 23 → allegiance, 32 → `Face`; others TODO |
| 50 | 0x6A0 | CD_SPEECH query: 1 if [14E3] and [14E4], 2 if [14E3], else 0 (all set together at startup when the CD is found); scripts call 44 only when it is 1 | constant 1 in conditions (`core.DS2_CD_SPEECH`) |
| 52 | 0x3DA | COMBAT_MUSIC_LEVEL: byte [14E7] = a; the DJ picker (1834:000C) gets it as the intensity in combat mode (< 4 bucket 1, 4-7 bucket 2, > 8 bucket 3) | TODO: [ds2-combat-music-level](/tasks/ds2-combat-music-level.md) |

Unused by the scripts, not traced: 21-28, 36 (resident 0x21929, a view call), 40, 41 (per-match callback 0x214E), 45-48, 51 (cursor-mode query, with 15), 53.

## Facing
DS facing 0-7 runs clockwise from north; IE orientation 0-15 runs from south through west: `ie = (8 + 2*ds) % 16` (`actions.ds_facing_ie`).

## Scenario
`ds2_request_codes` (task ds2-request-codes-real-scenario, 2026-12-05) runs translated scripts, not raw actions: D2RG33's init (FADE pair, DS_AREA = 1051), then Player1 walks onto Move9, whose handler `D2RG3304` (GPL 164@0x0091) plays SPCH77 (`[Actions]: PlaySound(spch77)` is in run.log at the default DebugMode) and sets allegiance 4 on DS172/DS168 (`ChangeEnemyAlly`, `AL172` = 4). Both CREs are ALLY already, and DS168 is not placed in D2RG33, so the scenario creates DS168 and makes it NEUTRAL first. VIEW_CELL and facing ([ds2-view-facing-probe](/tasks/ds2-view-facing-probe.md), 2026-12-06): with `DSRG172_147` (D2RG33) set, D2RG3304 takes its `MoveViewObject("DS172",0)` branch; the scenario turns `SF_CENTERONACTOR` off and its `view` steps (DSHarness `ViewAt`: the view centre read like `Aim`, from the mouse point or the top-left garbage) find the view off Matthias ([648.2229]) before the walk and on him after dialog S1649858 closes (a dialog pans to its speaker and back to the view at its start). `ds2_request_facing` walks Player1 onto D2RG39's Move20 (D2RG3908): `ActionOverride("DS264",Face(4))` turns the new DS264 from 0 to IE 4, read with GemRB's `IsRotation(O,I)` (no BG2 IDS entry: `tools/gen_ids.py` adds it as 0x40E8).
