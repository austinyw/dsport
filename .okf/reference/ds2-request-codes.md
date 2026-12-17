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
    title: "DS1 REQUEST names (codes 1-20; translate/actions.py _REQ is a committed copy)"
---

# DS2 REQUEST codes

DS2's VM opcode 0x22 (resident 0xD444) far-calls the dispatcher at overlay 35 + 0x165 (file 0x8BF25). Arguments: `[bp+6]` code, `[bp+8]` who (si), `[bp+0xA]` dword a, `[bp+0xE]` dword b; the return value (di) is what a REQUEST inside an expression reads. `bx = code - 1`, bound 0x34 (codes 1-53), `jmp [cs:0x6C7 + 2*bx]`. Several arms push a callback (segtab selector 0x660, overlay 35 entries) and jump to a shared loop (ovr35+0x1A68) that runs it on every object matching `who`.

Read it with `tools/x86dis16.py --ds2-request N...` (a small 16-bit decoder: no disassembler is installed and pip installs are not allowed). Far-call segment words in overlay code are segtab byte offsets: record = word >> 3; class 1 records are resident code (file = 0x5200 + start_para*16 + off), class 3 are stub blocks (opends `ovr-map.py --json` gives each stub's overlay and entry). DGROUP is at file 0x4D000.

## DS1 codes in DS2
Arms 1-13, 15, 17-20 have the same shape as DS1's (requests.toml): 1/4 share one body with a flag (REST_RAISE/REST), 2 per-door, 3 returns a value, 5 and 18 run a per-match callback (18's writes combat +0x15, DS2's allegiance, field 23), 6 a cinematic byte, 7 (who, a, b), 9 per-match TRANSFORM, 10-13 cell flags 0x40/0x80 through the same routine as 31/32, 17 at cell (a*16, b*16), 19 sets the game-over byte, 20 returns a count. **14 (ARENA_BOUT) and 16 (MUSIC_LEVEL) are empty functions in DS2** (14 is `push bp; mov bp,sp; pop bp; retf`, 16 shares the do-nothing arm of 42/43); no DS2 script calls them, and the translator ignores them on DS2 (`actions.DS2_EMPTY_REQ`) so ARENA_BOUT's DS1 object ids never fire.

## DS2 codes the scripts call
| Code | Arm (cs:) | What it does | Translator |
|---|---|---|---|
| 19 | 0x438 | GAME_OVER (decoded in [ds2-request-game-over-decode](/tasks/ds2-request-game-over-decode.md)): sets byte [13FB] = 1 (game over) and [4458] = a (the byte REQUEST 35 also sets; overlay 23 saves it, and nothing else reads it). [0690] = 1 if b == 1, else 0. Returns di. The resident main loop (file 0x1CCE0 to 0x1CF48) reads these. **b = 1** (GPL 126, after 5.FLI): at the end of the frame (file 0x1CF29), [13FB] && [0690] clears [13FB] and far-calls ovr23 entry +0x15, the in-game **SAVE** dialog (save/load dialog +0x24B with mode byte 0x3A8:[4] = 0; the LOAD/SAVE GAME menu's LOAD button calls entry +0x0, mode 1). When that dialog closes (ovr23+0x3E8), [0690] still set means [13FB] = 1, [0690] = 0, so the next frame takes the death path. **b = 0, a = 0/3** (deaths) skip the dialog. **Death path** (file 0x1CCE0 → 0x1CCFC): drain the object list, tear down (ovr31+0x1D9, ovr13+0x1525), reset the world tables, copy DARKSAVE.GFF over DARKRUN.GFF, then jump to file 0x1CC79. That clears [0690]/[13FB] and calls ovr25+0x37B, the **main menu** (the overlay that holds START GAME and LOAD). It never quits to DOS. The D2CREDIT cards (BMP 11166-11174, nine cards centred on 320x200, a 0x3E80 delay call each, ovr18+0x2A21) do not come from this code: overlay 18's FLI player shows them after FLI 5 (ovr18+0x2A0C `cmp [bp+6], 5`) | b = 1: `TextScreen("D2CREDIT")` (the cards that 5.FLI shows in the original); the main menu is not ported: [ds2-ending-after-credits](/tasks/ds2-ending-after-credits.md) |
| 22 | 0x46D, callback 0x1B7A | LEAVE_TURN_ORDER: if a combat runs ([0x2E0:0x19]), each match goes through ovr4+0x306B, which sets its turn slot's initiative (0x308:[0xDC + 4n]) to -1: it drops out of the round. Before a party TELEPORT or a device use | nothing (real-time combat) |
| 23 | 0x47E, callback 0x2057 | ADD_CONDITION: a < 113: ovr24+0x166F puts condition a on each match (b passed along, caster -1). Codes name DS2's condition table (`spells.ds2_condition_name`: 35 Afraid, then FLEE, in GPL 322) | `ApplySpellRES("DSCA<code>",who)` for the codes in `spells.DS2_SCRIPT_COND` (18 Brave, 35 Afraid, 37 Feebleminded, 69 Paralyzed and 70 Petrified (both an opcode 109 hold: 134 takes a PC out of the party), 71 Poisoned, 91 Slowed; with no IE state 11 Blinking (GemRB's Blink, opcode 0x1B1 added to effects.ids), 19 Burning (1d10 fire once), 47 Immune to Missiles (opcode 83 vs the weapon projectile), 98 Strength (+1d6 an hour); [ds2-request-conditions](/tasks/ds2-request-conditions.md)); 1 and 2 (below the name table, not traced) TODO |
| 24 | 0x48F, callback 0x2029 | HAS_CONDITION query: 1 if a match has condition a (resident lookup 0xD8:0xA8 != -1) | `StateCheck(who, bit)`: the IE state bit the condition's effect sets (`core.has_condition_formula`; in a GETPARTY loop an OR over Player1-4); 26 Detect Traps has none, and nothing in the port gives it (no ported DS2 spell's effect byte is 26): TODO |
| 25 | 0x4C4 | FIRST_STRIKE: byte 0x308:[6] = a, reset to 0xFF around combat (file 0x5B5A0). The initiative roll (file 0x5B710) gives the side's members (allegiance bit in 0x71 = {0,4,5,6} for a = 0, 0x184 = {2,7,8} for 1, 0x608 = {3,9,10} for 2) a +30 roll, everybody else a random one. Set right before FIGHT | nothing (GemRB has no initiative order) |
| 26 | 0x4E0 → 0x1B9F | PALETTE_TINT: a = r*100 + g*10 + b, steps = (b/10)*640/100, delay 90 - 10*(b%10); every palette entry shifts toward the colour. b < 10: the region's palette back (the FADE-in routine 0x1D2E). GPL 200 (100, 21) red, then (0, 1) | TODO (no GemRB palette tint action) |
| 27 | 0x4EF → 0x1F06 → 0x0 | SHAKE: amplitude a/10 px (320x200 screen), axis a%10 (1 one axis, 2 the other, 3/4 both, jump table cs:0x161), b steps of a full-screen blit. GPL 326's "sounds like more than one!" | `ScreenShake([2*amp...],b)` |
| 28 | 0x502 | STORE_PRICES: words 0x370:[0x36] = a, [0x34] = b; two price modifiers (file 0x914A5 / 0x915B8): 1..100 adds a, > 100 is a percent, -100..-1 subtracts, < -100 is (200 + a) percent. Set before a merchant's CLONEd stock, (0, 0) after | nothing (prices are the STO's) |
| 29 | 0x51F → 0x1F45 | SAVE_LOCALS: copies four buffers (9, 0x40, 0x28, 0x1A4 bytes: lflag, lnum, lbignum, lstr) to a save area; always right before a CALL_GLOBAL | nothing (IE locals are per chunk) |
| 30 | 0x527 → 0x1FB7 | RESTORE_LOCALS: copies them back after the call | nothing |
| 31 / 32 | 0x52F / 0x53F | set / clear map flag 4 on cell (a, b) | TODO |
| 33 | 0x562 | MAP_BORDER: a, b = x*1000+y; stores the cell rectangle (a) to (a + b) in pixels, clamped to 128x98 cells, at [14D7..14DD]; the camera ([1408]/[140A]) is clamped to it and the automap uses it ("BORDER: %d/%d %d/%d") | TODO: [ds2-sub-map-regions](/tasks/ds2-sub-map-regions.md) |
| 34 | 0x623 | OVERHEAD_MAP: byte [4459] = a (0-24); the automap loads BMP `region*25 + a + 20100` | TODO: same task |
| 35 | 0x62C | byte [4458] = a (saved with 33/34 by overlay 23) | not called |
| 36 | 0x635 | REDRAW_VIEW: resident 0x21929 redraws the map at the camera ([1408]/[140A]) and clears [143F] | nothing (GemRB redraws every frame) |
| 37 | 0x657 | FADE: b = 0 → [14E5] = 1, palette zeroed (a = 1 also clears the screen to 0xF0 first); b = 1 → [14E5] = 0, the region's PAL faded in over steps | `FadeToColor([1.0],0)` / `FadeFromColor([20.0],0)` |
| 38 | 0x63D | VIEW_CELL: the view moves to cell (a, b) (resident 0x219E3, the same call overlay 32 uses with the border origin); called with GETXY's cell | `MoveViewObject(<GETXY object>,0)` or `MoveViewPoint` |
| 39 | 0x3E3 | TRANSITION_LINE: byte 0x370:[4] = b, INTRb.VOC at the next region change | `PlaySoundNotRanged("INTRn")` (ds2-region-entry-speech) |
| 40 | 0x4A0, callback 0x2085 | REMOVE_CONDITION: a < 113: condition a off each match (ovr24 0x608:0x4D); a >= 113: a fixed list (1, 19, 22, 23, 59, 61, ...). GPL 99 tests 24 first (69 Paralyzed, 70 Petrified, 91 Slowed) | `ApplySpellRES("DSCR<code>",who)`: the IE cure opcode plus opcode 321 (the add SPL's effects off), on Player1-4 for gname[8] of a GETPARTY loop (GPL 99's release: `core.party_member_reg`); unmapped codes and a >= 113 (list not traced) TODO |
| 44 | 0x4D4 → 0x22E0 | SPEECH: if [13F7] (speech on), play voice line a: the loose `SPCHn.VOC` (ids 50-300) | `PlaySoundNotRanged("SPCHn")`; build_ds2 writes spch<n>.wav |
| 46 | 0x25E | MISSILE: flag [45AA]; who = 9999: from cell a (x*1000+y, pixel centre to [43DB]/[43DD]) via ovr35+0x18CD, else from each match (callback 0x660:0x93); b's digits: b%1000 is a **spell record** (RESOURCE.GFF DATA, the DS2 spell table: 26 Dispel Magic, 27 Fireball, 83 Delayed Blast Fireball, 236 Disintegrate), (b/1000)%100 the speed, (b/100000)%100 → [43D9], parity of b/10⁷ → [43CE]; ovr35+0x18CD passes them to ovr24+0x0 (stub 0x608:0x7F), which loads the record (resident 0xb8:0x3, GFF type `DATA`), shows the effect object at word +0xD (0xFFFF none) at the source, then flies object 8100 + byte +0x10 (0xFF none; Fireball 8105, Magic Missile 8109, Disintegrate 8115: directional sprites, no SCMD) to the PROJECTILE_TARGET | `actions.ds2_missile` ([ds2-missile-visuals](/tasks/ds2-missile-visuals.md)): the cast effect `D1E<obj>` at the source (cell a or the object) and the missile `D1M<obj>` (`sprites.missile_bam`: every frame, centred) at the target, both one-shot `CreateVisualEffect`; the missile does not fly (GemRB has no caster-less projectile). A computed spell or target stays TODO |
| 47 | 0x20B | PROJECTILE_TARGET: cells a, b (x*1000+y) as pixel centres (x*16+8) in [43D1..43D5]; always right before 46 | the target point (cell a) kept in `ctx.missile_to` for the next 46 of the chunk; b is not used |
| 49 | 0x1FB → callback 0x259D | SET_FIELD: field a of every match = b, by the object kind byte ([0xC33]). Combat records (kind 2): 0 id (+6), 13/14 words +0/+2, 18/19 +0xE/+0xF, 23 allegiance (+0x15), 25 flags (+0x18), 32 facing (+0x1F, then the sprite is redrawn), 33 +0x20. Kind 1 (0x17-byte records at [19C1]): 0, 1 (+2), 3 (+6), 7 (+0xE), 8 (+0x10), 10 (+0x13); kind 5 (0x17-byte records at [19D1]): 0, 25 (+0x15), 33 (+0x16). The scripts use 7, 25 and 33 as scratch bits they read back (`obj.25 & 2`) | 0 → rename (ALIAS), 7 → `F7_<oid>` global (`core.F_DS2_FIELD7`), 23 → allegiance, 32 → `Face`; 19, 25, 33: [ds2-field-scratch-bits](/tasks/ds2-field-scratch-bits.md) |
| 50 | 0x6A0 | CD_SPEECH query: 1 if [14E3] and [14E4], 2 if [14E3], else 0 (all set together at startup when the CD is found); scripts call 44 only when it is 1 | constant 1 in conditions (`core.DS2_CD_SPEECH`) |
| 51 | 0x1AC | RESET_MODE query: reads the interface mode ([0xDAB], resident 0x203B2), calls ovr13+0x1E81 with (mode == 1), returns mode == 1. GPL 189 after a message, before DAMAGE or EXIT (not fully traced) | nothing |
| 52 | 0x3DA | COMBAT_MUSIC_LEVEL: byte [14E7] = a; the DJ picker (1834:000C) gets it as the intensity in combat mode (< 4 bucket 1, 4-7 bucket 2, > 8 bucket 3) | TODO: [ds2-combat-music-level](/tasks/ds2-combat-music-level.md) |
| 53 | 0x18E, callback 0x648:0x48 (ovr32+0x9D1) | DESTROY_SCENE: centres the view on each match (object list 0x25-byte rows at [67BC..]), redraws, loads BMP 11016 and plays it over the object; returns the match count. Once: the Elder Brain's destruction (DS1339) | nothing |

Unused by the scripts, not traced: 21, 41 (per-match callback 0x214E), 45, 48.

Far calls in overlay code resolve with `ovr-map.py --json` (segtab record = segment word >> 3; a class 3 record's stub at file 0x5200 + start_para*16 + offset names the overlay entry).

## Facing
DS facing 0-7 runs clockwise from north; IE orientation 0-15 runs from south through west: `ie = (8 + 2*ds) % 16` (`actions.ds_facing_ie`).

## Scenario
`ds2_request_codes` (task ds2-request-codes-real-scenario, 2026-12-05) runs translated scripts, not raw actions: D2RG33's init (FADE pair, DS_AREA = 1051), then Player1 walks onto Move9, whose handler `D2RG3304` (GPL 164@0x0091) plays SPCH77 (`[Actions]: PlaySound(spch77)` is in run.log at the default DebugMode) and sets allegiance 4 on DS172/DS168 (`ChangeEnemyAlly`, `AL172` = 4). Both CREs are ALLY already, and DS168 is not placed in D2RG33, so the scenario creates DS168 and makes it NEUTRAL first. VIEW_CELL and facing ([ds2-view-facing-probe](/tasks/ds2-view-facing-probe.md), 2026-12-06): with `DSRG172_147` (D2RG33) set, D2RG3304 takes its `MoveViewObject("DS172",0)` branch; the scenario turns `SF_CENTERONACTOR` off and its `view` steps (DSHarness `ViewAt`: the view centre read like `Aim`, from the mouse point or the top-left garbage) find the view off Matthias ([648.2229]) before the walk and on him after dialog S1649858 closes (a dialog pans to its speaker and back to the view at its start). `ds2_request_facing` walks Player1 onto D2RG39's Move20 (D2RG3908): `ActionOverride("DS264",Face(4))` turns the new DS264 from 0 to IE 4, read with GemRB's `IsRotation(O,I)` (no BG2 IDS entry: `tools/gen_ids.py` adds it as 0x40E8).

`ds2_shake` (task ds2-request-codes-rest): Player1 walks into D2RG38's Move55; its handler D2RG3801 (GPL 82) runs `ScreenShake([6.6],33)` (REQUEST 27 with a = 34, b = 33), seen in run.log with `"debugmode": 8` (GemRB logs each executed action as `Action: 254 screenshake(...)`).
