---
type: concept
title: 'DS2 CD audio tracks: what plays each one'
description: 'Which event plays each of DS2''s CD audio tracks 02-41 (GOG MUSIC\TrackNN.ogg): the DJ.DAT music director, the five FLI cinematics, and the code and GPL that trigger them.'
status: draft
tags: [audio, ds2, research]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-01T12:00:00Z
sources:
  - id: audio-routing
    resource: ref/opends/docs/reference/audio-routing.md
    title: 'OpenDS: DS2 DJ.DAT state machine, music dispatcher'
  - id: overlay-formats
    resource: ref/opends/docs/reference/overlay-formats.md
    title: 'OpenDS: FBOV overlays, segment table, entry stubs'
  - id: dsun-exe
    resource: 'file:D:/Downloads/gemrb/games/Dark Sun 2/DSUN.EXE'
    title: 'GOG DS2 DSUN.EXE (1.10 CD), byte-level reading'
---

# DS2 CD audio tracks: what plays each one

**GemRB side:** bundle `D:/Downloads/gemrb/gemrb/.okf/data/ie-file-formats.md`; source `D:/Downloads/gemrb/gemrb-wt/ship/gemrb/core/MusicMgr.h`, `D:/Downloads/gemrb/gemrb-wt/ship/gemrb/plugins/MUSImporter/`, `D:/Downloads/gemrb/gemrb-wt/ship/gemrb/plugins/OGGReader/` ([map](/engine/index.md#gemrb-side-map)).

Static analysis of the GOG `DSUN.EXE` (1.10 CD) and the DS2 GPL scripts, task [ds2-cd-track-references](/tasks/ds2-cd-track-references.md) (2026-12-01). The CD has track 01 = data (`game.gog`) and audio tracks 02-41 (`MUSIC\TrackNN.ogg`, cue sheet `game.ins`). Durations and first by-ear guesses: [Area transition screens](/engine/area-transition-screens.md).

## The rule: track = song + 1
- Every play goes through the music service `3a32:0011` (file 0x3F531) with a **song number**. If the sound device has the CD flag (descriptor `[ds:3411]`+0x14, bit 1) and the CD play pointer `[ds:348E]` is set, it calls `[348E](song + 1)`. That pointer is set at file 0x1B9F9 to the CD driver's play routine `1660:0250` (file 0x1BA50), which takes a real track number and checks it against the disc's track count. Confirmed (code).
- When the drive moves past the end of the current track (`[3e71:0C4A]` = `[3e71:0C3B]` + 1), the poll code (file 0x1B973, 0x1BCED) plays the same track again: **every track loops** until something else is played. Confirmed (code).
- Addressing used here: resident file offset = seg*16 + 0x5200; DGROUP is at file 0x4D000 (the DJ loader pushes `ds:08C2` = "dj.dat", file 0x4D8C2). Overlay code (file 0x57580+) stores far-call segments as segment-table selectors (multiples of 8, segment table at file 0x4B080); calls into overlays go through `CD 3F` entry stubs.

## The music director (DJ.DAT, songs 1-35)
`DJ.DAT` has 38 records (A region, B chance, C intensity bucket, D class, E song). Its only reader is the picker at file 0x1D54C (`1834:000C`), called with (region, intensity) from file 0x201D6; the mode word `[ds:08BC]` is set by `1834:0001`, called from overlays with `in_combat ? 3 : 2` or `in_combat ? 3 : 1` (and plain 3 / 2 at two sites).
- **Mode 1 (explore)**: the first class-1 record whose region equals the current region, else a random pick from the class-1 records with region 0xFF; then the mode becomes 2.
- **Mode 2**: returns at once (keeps the playing track).
- **Mode 3 (combat)**: the records of class 3, split by C into three lists; the intensity argument picks the list (< 4: C=1, 4-7: C=2, > 8: C=3; exactly 8 matches no branch), a region match is preferred, B is a chance gate.
- **Class 2 (songs 21-35) is never chosen by this picker**: mode 2 returns before the record scan. Confirmed dead in 1.10 by [ds2-cd-class2-trigger](/tasks/ds2-cd-class2-trigger.md), see "Unreachable songs" below.
- Record layout (6 bytes): A region (+0), B chance (+1), C bucket (+2), D class word (+3), E song (+5). The scan for modes 2 and 3 is one generic loop (file 0x1D721): records whose class word equals the mode `[08BC]`, split into three lists by C. Both `mode == 2` and `mode == 3` jump to it (file 0x1D70A-0x1D720), so class 2 was designed as a mode-2 pool picked like combat music; only the early return at file 0x1D580 (`cmp [08BC],2; jne; jmp end`, unconditional, before any timer or CD check) keeps it out.

## DJ.DAT bytes and the port's playlists (task ds2-music-director, 2026-12-02)
- File (231 bytes): byte 0 = record count (38), word at +1 = 1000 (not used by the port), then the 6-byte records from offset 3. Pool songs (class 1, region 0xFF) are 11-17, 19, 20 (tracks 12-18, 20, 21); song 18 (track 19) is region 1's. Class 2: region 0xFF songs 21-28 and 33 (tracks 22-29, 34); region 0x38 songs 29, 30; region 0x42 songs 31, 32; region 1 songs 34, 35 (each song may appear twice with other B/C). Combat buckets C: 1 = songs 4, 7, 8, 10; 2 = 2, 6, 9; 3 = 1, 3, 5.
- `tools/ds2music.py` turns this into GemRB MUS playlists (GemRB has one exploration and one battle slot per area, not a random pool): `ds2r<rr>` per DJ region with records (theme, then its class-2 songs), `ds2x00`-`ds2x08` (one per pool theme, then the 0xFF class-2 songs) for regions without records, `ds2b1`-`ds2b3` combat by bucket, `ds2title` (track 02), `ds2fli1`-`ds2fli5`. All share PLName `DS2`, so the OGGs are copied once, unchanged (44.1 kHz stereo; GemRB's OGG reader plays them), to `music/DS2/DS2Tnn.ogg` (MUSImporter plays `<PLName>/<PLName><entry>`). `--selftest` checks the table against the user's DJ.DAT. **Area wiring** ([ds2-music-area-wiring](/tasks/ds2-music-area-wiring.md), 2026-12-10): `build_ds2.py` Stage A writes the playlists to `bin/music` (Stage B copies them to the game's `music/`; the DS1 build ships none) and `songlist.2da` over them (row 0 no music, then one row per playlist, `ds2music.songlist`); each ARE gets day = night = its region playlist, battle = `ds2b2` (mid bucket: GemRB has one battle slot, DS2 picks the bucket by COMBAT_MUSIC_LEVEL), win and lose 0 (`ds2music.area_songs`). DJ region = RGN file number, but RGN039/03A use 0x38 (`SHARED_REGION`); a region without records gets `ds2x<region % 9>` (D2RG32, the new game's start: `ds2x05`, track 17). Scenario `ds2_music_area`. **Start menu** ([ds2-start-menu-music](/tasks/ds2-start-menu-music.md), 2026-12-12): the shared darksun `Start.py` loads `theme.mus` (DS1 ships its own), so `ds2music.write` also writes `theme.mus` = `ds2title`'s entries (`TITLE_ALIAS`; not in `plan()`, so `songlist.2da` rows are unchanged). Before, DS2's menu was silent (`Didn't find playlist ...theme.mus`). `GUIWORLD.py`'s `Theme.mus` is IWD1-only (death window). Scenario `ds2_start_menu_music`.

## Track table

| Track | Song | Length | Trigger | Basis |
|---|---|---|---|---|
| 02 | 1 | 94-175 s | Combat, high intensity (C=3). Also played right after the startup cinematic when music is on (main, file 0x1CC8C): the title music. | code |
| 03 | 2 | " | Combat, mid (C=2). Also played by overlay module 11 entry 0x26 (file 0x672E9) when `[ds:14E3]` is 0, probably the title or main menu. | code (screen not identified) |
| 04-11 | 3-10 | " | Combat. C per song: 3 = 3, 4 = 1, 5 = 3, 6 = 2, 7 = 1, 8 = 1, 9 = 2, 10 = 1. | code + DJ.DAT |
| 12-21 | 11-20 | " | Exploration pool (region 0xFF), except **track 19 (song 18) = region 1** (RGN001), always picked there. | code + DJ.DAT |
| 22-36 | 21-35 | 60-65 s | DJ class 2 with chances (B 3/5/8) and buckets C. Region variants: tracks 30, 31 (songs 29, 30) region 56 (RGN038/039/03A share it); tracks 32, 33 (songs 31, 32) region 66 (RGN042); tracks 35, 36 (songs 34, 35) region 1. **No trigger in 1.10**: unreachable (mode-2 early return; every other path to the music service is dead code, below). The user hears 22-26 as opening credits, but the credits play no class-2 song. | DJ.DAT only (dead) |
| 37 | 36 | 128 s | `1.FLI`, the opening cinematic at startup. | code; user by ear |
| 38 | 37 | 39 s | `2.FLI`: GPL 200 @0x1111 `REQUEST(6, gname[7], 2, 0)`, then `TELEPORT(name(-66))`. The user: the cutscene before entering the inside of the volcano. | code + GPL; user by ear |
| 39 | 38 | 66 s | `3.FLI`: GPL 124 @0x09F2 `REQUEST(6, gname[8], 3, 0)`, after a `TELEPORT` into region 68 (0x44). The user: a Lord Warrior, probably the Tarrasque summoning. | code + GPL; user by ear |
| 40 | 39 | 34 s | `4.FLI`: GPL 1 @0x02F8 `REQUEST(6, gname[7], 4, 0)`, once (gflag[3]), after `TELEPORT(name(-51))`. | code + GPL |
| 41 | 40 | 158 s | `5.FLI`, the won ending (the animated end credits): GPL 126@0x0642 `REQUEST(6, gname[8], 5, 0)`, the object-1318 NOORDERS tick after the fourth relic (`(gnum[26] & 3584) == 2048`); the next tick runs `REQUEST(19, gname[8], 0, 1)`, the won GAME_OVER ([ds2-ending-cinematic](/tasks/ds2-ending-cinematic.md)). | GPL; by ear |

## Cinematics (tracks 37-41)
- The FLI player (overlay module 27 entry 0x264, file 0x831D4) opens the file, plays CD song `arg` and runs the animation against the drive's track position. Its only caller (overlay module 18, entry 0x2546, file 0x72376) builds `<n>.FLI` and passes **song = n + 35**, so `n.FLI` plays **track n + 36** (n = 3 and 5 get fixed timing values 1000 / 4000, the others `[ds:13F2]`).
- That cinematic function (stub 44 of module 18) has two callers: **main** (file 0x1CC68; the cinematic number defaults to 1, a command-line letter switch gated by `[ds:143C]` can set 1-5 with `atoi`), and the GPL **REQUEST** handler (opcode 0x22, file 0xD444 -> module 35 dispatcher at file 0x8BF29), **request code 6 = play cinematic arg2**. The four `REQUEST(6, …)` lines in the table are all of them in `work/ds2gpl` (`extract/ds2/gpl` lacks 5.FLI's: its GPL 126 listing stops at 0x00a0).
- **FLI pacing** (decoded 2026-12-11, [ds2-fli-frame-timing](/tasks/ds2-fli-frame-timing.md)): the animation is **not** tied to the track position. The caller (file 0x725A3) passes `player(name, song, speed = [ds:13F4], delay)` with delay 1000 (3.FLI), 4000 (5.FLI) or `[ds:13F2]`; DGROUP (file 0x4D000) holds `13F2` = 2800 and `13F4` = 107, and only debug command-line switches in main (file 0x1CB0A / 0x1CBE1, gated by `[ds:143C]`) overwrite them. The player (file 0x831D4) sets mode 13h (black screen), installs a timer callback (`inc [ds:21E0]`, file 0x8337B) at 1000 Hz (resident `0x258:0x992` divides 1,000,000 by the rate: ticks are ms), opens the FLI (header at `ds:6299`, frame count `ds:629F`; the header's speed field is unused), starts the CD song, polls the drive until it reports the track (at most 20000 polls), then: waits `delay` ms, shows frame 0, and shows each next frame `speed` = **107 ms** after the previous one (time spent decoding is carried as lag and taken off the next wait). It returns right after the last frame (or on a key: `[ds:631B]` = 1 from this caller, so any key skips at once). So a cinematic lasts delay + (frames - 1) x 107 ms: 2: 2.8 + 39.8 s (track 38 is 39 s: it ends before the animation), 3: 1.0 + 61.4 s (track 66 s), 4: 2.8 + 30.3 s (track 34 s), 5: 4.0 + 149.5 s (track ~159 s). `[ds:6298]` is set to 1 for 2.FLI only (0 otherwise) and **never read** (decoded 2026-12-12, [ds2-fli-flag-6298](/tasks/ds2-fli-flag-6298.md)): the bytes `98 62` occur in the code only at those two writes (file 0x72599, 0x725A0), so no absolute, immediate (`push`/`mov reg, 0x6298`) or pointer form reaches it; the FLI open (file 0x83092) reads 0x80 header bytes to `ds:6299` only, the frame reader (0x831BF -> 0x830EB -> chunk dispatch 0x82F70, table at ovr27 cs:0x116: COLOR 11 -> `0x6b8`/`0x6b0`, LC 12 -> `0x6c8`, BLACK 13, BRUN 15 -> `0x6c0`, COPY 16) and its handlers (file 0x9ACD0-0x9AE1C) never touch it. The nearest other user is a 0x14-byte table at `ds:6284` (resident file 0x3B7B1-0x3BAFF, `si * 0x14`), whose record 0 ends at 0x6297. So 2.FLI plays exactly like the others (a dead store). **The CD stops when the player returns**: after the last frame (or a key) the player closes the file (`0x1f8:0x3a`), removes its timer (file 0x833B3) and far-calls `0x5d8:0xf7` (file 0x8325F; segtab record 0xBB, cls 3 stub at file 0x4C0F0, stub +0xf7 -> ovr18 entry 0x2b6c = file 0x7299C), which clears `[ds:4263]` and, when `[ds:13F7]` is set (DGROUP default 1; one main command-line switch at file 0x1CAD6 clears it), calls `0x278:0x185` (file 0x3F6A5): in CD mode that is the driver callback `[ds:3492]` = `0x1660:0x447` (file 0x1BC47), which sends device request **0x85 (MSCDEX STOP AUDIO)** and sets `[0x3e71:0C3B]` to -1; then `0xa0:0x1(0)` sets `[ds:08BC]` = 0. So the tail of a track after the last frame is cut in DSUN.EXE too.
- **The port** (2026-12-10, [ds2-area-transition-cinematics](/tasks/ds2-area-transition-cinematics.md); paced as above since [ds2-fli-frame-timing](/tasks/ds2-fli-frame-timing.md)): `tools/fli2mve.py` turns `2.FLI`-`5.FLI` (320x200) into 640x400 MVEs at 107 ms a frame, led by round(delay / 107) black frames (26, 9, 26, 37: within 54 ms of the delay, since an MVE has one frame time). The track plays through `mvesnd.2da` `sound_override` from the movie's start (GemRB stops it when the movie ends or is skipped, so the tails of tracks 39-41 after the last frame are cut, as DSUN.EXE cuts them with its STOP AUDIO when the player returns; 2.FLI needs nothing special, since `[ds:6298]` is never read).

## Unreachable songs (task ds2-cd-class2-trigger, 2026-12-01)
Every call to the music service `3a32:0011` in the EXE (5 resident `9A 11 00 32 3A`, 2 overlay `9A 11 00 78 02`; selector = byte offset of the segment-table entry, 3a32 = 0x278):
| File | Caller | Song | Reached? |
|---|---|---|---|
| 0x1CC8C | main | 1 (title) | yes |
| 0x672E9 | overlay | 2 | yes |
| 0x8320F | FLI player | n + 35 | yes (n = 1-5) |
| 0x1DBB0 | `1834:0665`, wrapper called only by the DJ picker (near calls at 1834:011A, 019E, 0363, 0406) | DJ record E | classes 1 and 3 only |
| 0x1B83A, 0x1B8A1 | `1660:0004` (list filler) and `1660:0061` (list poll) | `ds:A354` list | **no caller** |
| 0x3FB95 | `3a6e:022D` (sound, then music `si`) | arg | **no caller** |
- **The `ds:A354` list is dead code.** The old address `15af:0B14` is really `1660:0004`: segment 15af is only 0xB14 bytes long (segment-table entry at file 0x4B0E0: seg, size, flags), so a search for callers of `15af:0B14` looks in the wrong place. Segment 1660 (selector 0x68, entry 0x4B0E8) is the CD driver. The filler copies bytes from a far pointer until 0 or 100 (max 80) into `ds:A354`, plays song `A354[0]` and sets `[347D]`; the poll steps (song, speech) pairs, calls `3654:04FE(speech, 0x1770, 0x1771)`, repeats on 100 and stops on 0. Searched for 1660:0004, 0061 and the callback setter 1660:01AF: resident far calls and far pointers (`60 16` occurs only in the driver's own init at file 0x1B9DD-0x1BA05, a call to 1660:0404 at 0x3FFFB and one false hit), overlay calls and pointers with selector 0x68 (only `9A C4 01 68 00` = the init at 0x6726A and `9A F3 04 68 00` at 0x8321C), near calls inside 1660 (only the poll's own call to 0250 at 0x1B973 and one at 0x1BCED), `push`/`mov` immediates of 0x68 in overlays: none.
- `3a6e:022D` (file 0x3FB0D, selector 0x288): no far call, overlay call, near call or stored pointer.
- So in 1.10 **songs 21-35 (tracks 22-36) are never played**: their only consumer is the disabled mode-2 branch of the DJ picker. They were probably meant as a post-theme exploration pool (class 2 = mode 2, the mode the picker enters right after an explore pick, with chance B and buckets C like combat). A DOSBox runtime capture is not needed for this: no reachable code passes a computed song other than the DJ wrapper and the FLI player.
- `5.FLI` (track 41): GPL 126@0x0642, the ending (2026-12-10; the earlier "only the debug switch" came from `extract/ds2/gpl/gpl126.gpl`, a listing cut off at 0x00a0: use `work/ds2gpl`, the translator's).
- Whether the port should use tracks 22-36 anyway (e.g. restore the mode-2 pool) is a user decision: [ds2-class2-songs-decision](/tasks/ds2-class2-songs-decision.md).
- Helper used: a throwaway byte scanner (hex dump, pattern/regex find, near-call search within a segment, file offset to segment via the table at 0x4B080); no disassembler is installed and the venv has no pip.
