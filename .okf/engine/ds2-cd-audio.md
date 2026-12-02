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
- **Class 2 (songs 21-35) is never chosen by this picker**: mode 2 returns before the record scan. What plays them is still open (below).

## Track table

| Track | Song | Length | Trigger | Basis |
|---|---|---|---|---|
| 02 | 1 | 94-175 s | Combat, high intensity (C=3). Also played right after the startup cinematic when music is on (main, file 0x1CC8C): the title music. | code |
| 03 | 2 | " | Combat, mid (C=2). Also played by overlay module 11 entry 0x26 (file 0x672E9) when `[ds:14E3]` is 0, probably the title or main menu. | code (screen not identified) |
| 04-11 | 3-10 | " | Combat. C per song: 3 = 3, 4 = 1, 5 = 3, 6 = 2, 7 = 1, 8 = 1, 9 = 2, 10 = 1. | code + DJ.DAT |
| 12-21 | 11-20 | " | Exploration pool (region 0xFF), except **track 19 (song 18) = region 1** (RGN001), always picked there. | code + DJ.DAT |
| 22-36 | 21-35 | 60-65 s | DJ class 2 with chances (B 3/5/8) and buckets C. Region variants: tracks 30, 31 (songs 29, 30) region 56 (RGN038/039/03A share it); tracks 32, 33 (songs 31, 32) region 66 (RGN042); tracks 35, 36 (songs 34, 35) region 1. Trigger not found; the user hears 22-26 as opening credits. | DJ.DAT only |
| 37 | 36 | 128 s | `1.FLI`, the opening cinematic at startup. | code; user by ear |
| 38 | 37 | 39 s | `2.FLI`: GPL 200 @0x1111 `REQUEST(6, gname[7], 2, 0)`, then `TELEPORT(name(-66))`. The user: the cutscene before entering the inside of the volcano. | code + GPL; user by ear |
| 39 | 38 | 66 s | `3.FLI`: GPL 124 @0x09F2 `REQUEST(6, gname[8], 3, 0)`, after a `TELEPORT` into region 68 (0x44). The user: a Lord Warrior, probably the Tarrasque summoning. | code + GPL; user by ear |
| 40 | 39 | 34 s | `4.FLI`: GPL 1 @0x02F8 `REQUEST(6, gname[7], 4, 0)`, once (gflag[3]), after `TELEPORT(name(-51))`. | code + GPL |
| 41 | 40 | 158 s | `5.FLI`: no script or code path found; only the startup debug switch can pick it. The user: probably the final boss (or the ending). | not found; by ear |

## Cinematics (tracks 37-41)
- The FLI player (overlay module 27 entry 0x264, file 0x831D4) opens the file, plays CD song `arg` and runs the animation against the drive's track position. Its only caller (overlay module 18, entry 0x2546, file 0x72376) builds `<n>.FLI` and passes **song = n + 35**, so `n.FLI` plays **track n + 36** (n = 3 and 5 get fixed timing values 1000 / 4000, the others `[ds:13F2]`).
- That cinematic function (stub 44 of module 18) has two callers: **main** (file 0x1CC68; the cinematic number defaults to 1, a command-line letter switch gated by `[ds:143C]` can set 1-5 with `atoi`), and the GPL **REQUEST** handler (opcode 0x22, file 0xD444 -> module 35 dispatcher at file 0x8BF29), **request code 6 = play cinematic arg2**. Only the three `REQUEST(6, …)` lines in the table exist in the 350 DS2 GPL chunks.

## Open
- Songs 21-35 (tracks 22-36): no static trigger. Candidates: the loading-screen sequence (a list of (song, speech id) pairs at `ds:A354`, filled by `15af:0B14`, file 0x1B804, which has no static caller; 0 stops, 100 repeats), or a caller that hands class 2 to the DJ some other way. A runtime capture (DOSBox debugger breakpoint on file 0x1BA50, i.e. `1660:0250`) settles it: [ds2-cd-class2-trigger](/tasks/ds2-cd-class2-trigger.md).
- `5.FLI` (track 41): no in-game caller found.
