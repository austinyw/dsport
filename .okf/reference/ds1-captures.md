---
type: reference
title: "DS1 screen captures (GOG, DOSBox)"
description: "What the user's DOSBox captures of the original DS1 show, where they are, and how to take more: exact 320x200 8-bit screens with the live VGA palette."
status: draft
tags: [reference, captures, ds1]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-04T00:00:00Z
---

# DS1 screen captures (GOG, DOSBox)

## Taking them
The user plays the **GOG** DS1 (`E:\games\Dark Sun`, DOSBox 0.74-2.1), not the Steam copy. Ctrl+F5 in the DOSBox window saves `capture\dsun_NNN.png` there: 320x200, palette mode, the live VGA palette, so colours can be compared by index. Click into the window first; a key press while another window has focus is lost. Windows' own captures (Win+Alt+PrtScn) are scaled, blended and, with HDR on, darkened (brightest value 197): no use for colours.

## CINE.GFF playback evidence (ds1-intro-cinematic)

### GOG video (2026-12-17)

User recording: `C:\Users\austi\Videos\2026-12-17 00-07-23.mp4` (165.9 seconds, 1920×1080 at 30 fps; audio present). Sparse frame review and the user's confirmation establish this order:

- SSI / title cards, then the starfield sequence and story scroll, before the first menu. The story text is visible by about 1:24; the menu is visible by about 1:53.
- The user selects START GAME at the menu. The decree scroll is visible by about 1:57 and remains through about 2:05; arena play is visible by about 2:20.
- This establishes the decree as part of the new-game path after the menu, while the opening story sequence precedes it. It does not establish idle credits: the clip does not show a full menu idle cycle. Audio was present but not reviewed, and sparse frame samples do not measure exact frame pacing or opcode wait durations.

GOG English, 2026-12-16. Walk each ACF from offset zero by the unsigned byte at the current offset (total record length including that byte and the next byte, opcode). All 13 streams consume exactly their resource. Opcode numbers below are decimal.

- 1 carries three little-endian unsigned words (zero-based bank, frame count, bank byte length). BMA resources 2 through 12 concatenate banks. Each starts with its own u32 length and u16 frame count matching that directory. Slice each bank before calling dsimg.decode_upright with a bank-local frame index. For example BMA 9 banks start with 2, 3, 3, 3 and 24 frames. Opcode 5 occurs once per frame across all banks in each of ACF 2 through 10 and 12. ACF 11 instead has two single-frame banks and opcode 127.
- 20 has four byte operands **red, index, blue, green** in VGA units. Apply to a persistent palette and look for 21 at batch boundaries. ACF 9 bytes [6,1542) give all 256 entries. Compared each RGB channel with capture 005's Pillow getpalette() shifted right two bits for every index used by the image. All 207 channels match, including the seal (161 through 192 match DECREE_SEAL byte for byte). ACF 5 and 10 have 22 and 58 batches respectively, so one static PAL per movie loses transitions.
- 22 names a PAL, 40 names a slot and BMP, 100 selects tracks 26 through 29 in ACF 1, 9, 11 and 13 respectively. Candidate wait opcode 6 has a word operand (66, 60, 140 in ACF 1, 150 in 9, 40 twice in 12). Tick duration and implicit frame pacing need measurement. CSEQ 1000 is a 74-byte XMI, not a playlist of ACF IDs.

### Opcodes and pacing (ds1-intro-playback, 2026-12-17)

`tools/acf2mve.py` plays the ACFs and was matched with every frame of the GOG recording (30 fps, 640x480 crop, both scaled to 160x100). Over ACF 1-8 (100 s) its clips lie 0.1 s early to 0.7 s late; the DOSBox load pauses vary by more than that between cards. This replaces the guesses above:

- Opcode 5 (next BMA frame, drawn over the canvas: frames hold only what changed) lasts one tick, 6 holds n ticks. **Tick = 104 ms** (3.12 recording frames, steady over ACF 2, 3, 5 and 6).
- 8 fills the screen with a colour index, 3 clears the back buffer, 41 draws on it, 43 shows it. 60 shows it by a random dissolve (110 recording frames, linear, operands 1 and 2 alike), 91 by a wipe from the right (10 frames).
- 64 fades to a PAL: 7 is all black, 2 has the AD&D card's blues (18 frames, exponential, whatever the second operand). 63 fades a range to one colour by one 6-bit level a step, 64 steps of operand/120 s (one sample: operand 14, 224 frames).
- 25 cycles palette entries a-b upwards, 58.2 ms a step at operand 4; 26 stops it. 100 starts a track, 102 fades it out over ms.
- Track 26 runs over ACF 1-8, 27 over 9-10, 28 over 11-12, 29 over 13. So the movies are intro, new game, ending, credits. Only the first and the decree (ACF 9) are seen in the recording; its player left the decree by a key after 12.6 s of its 15.6 s hold, so ACF 10 (the arena gate) after it is inferred from the music.
- Not measured: the operands 10 and 15 of opcode 60, 63 with operand 0, 101, 127 (ACF 11-13).

## Set of 2026-12-04
Copied to `ref/captures/ds1-gog-2026-12-04/` (main checkout, not committed):
| File | Shows |
|---|---|
| 000, 006 | Arena opening: herald and Gerakis lines, the gladiator pens |
| 001, 002, 004 | SSI logo, start menu (Start game / Create characters / Load saved game / Exit to DOS) |
| 003 | VIEW CHARACTER with an empty party (inactive character) |
| 005 | King Tectuktitlay's decree ("Let the games begin!"): CINE.GFF ACF 9 / BMA 9 frame 0, shown after START GAME (tools/acf2mve.py, movie `DSDECREE`) |
| 007, 008, 022, 023 | Arena play: Gerakis, fight on the stone platform, bone fences |
| 009-012 | Inventory screen of each starting PC: Gerakis, K'Ratchek, Cermak, Cilla (stats, AC, weapon damage, PSI) |
| 013-016 | VIEW CHARACTER of each (013 Gerakis, 014 K'Ratchek, 015 Cilla, 016 Cermak; checked by scenario `ds1_default_party`): race, sex, alignment, classes, level, EXP, HP, PSI, AC, damage |
| 017-019 | USE screen spell lists: Cilla mage level 1, Cilla cleric level 1, K'Ratchek psionic |
| 020, 021 | Options panel (icons) and its sound/music sliders with GAME DIFFICULTY: BALANCED |
| 024 | Weapon merchant (level 3) pop-up in a market |
| 025 | Selling to a merchant: inventory with the SELL panel, Oronis, 3,680 gold |
| 026, 027 | Notaku's tent, region 07 (red desert, green tent) |

## Set of 2026-12-11
Copied to `ref/captures/ds1-gog-2026-12-11/` (main checkout, not committed), for [ds1-default-party-psionic-captures](/tasks/ds1-default-party-psionic-captures.md):
| File | Shows |
|---|---|
| 028 | King Tectuktitlay's decree scroll |
| 029, 030 | USE psionic lists, Gerakis: Kinetics (4), Telepath (1) |
| 031-033 | K'Ratchek: Kinetics (3), Metabolic (1), Telepath (3) |
| 034, 035 | Cermak: Metabolic (4), Telepath (1) |
| 036 | Cilla: Telepath (5) |

## Findings
- Region 07 (026 vs GPLDATA PAL 7): 169 of the 185 indexes on screen equal PAL 7; the other 16 are all in 224-248 and are the same colours shifted: palette cycling (see [sprite-palette-cycling](/tasks/sprite-palette-cycling.md)). The 224-231/232-239 shifts (screen i = PAL i+2 in 026, i+3 in 027) are the same direction as the fire ramp's, not the opposite: i+2 = i-6 mod 8, and 7 pump steps between the shots fit both (fire 3 -> 1 mod 9, greens 6 -> 5 mod 8); RDAT 7 arms them at delay 2 ([palette-cycling-224-239](/tasks/palette-cycling-224-239.md)). Sprites drawn with the region's PAL are right.
- Sell screen (025 vs RESOURCE PAL 1000): 149 of 150 indexes equal; the outermost 2 px ring is mostly index 16 = (65, 0, 0), dark red: the store window's ragged band colour is right.
