---
type: task
title: 'DS2 build: check DS2 door frames and anchors in game'
description: 'Checked in game: DS2 doors drawn with BMP frame 0 closed and the last frame open, both at the OJFF anchor, are right (scenario ds2_door); no code change.'
status: draft
task_state: done
priority: 5
size: S
depends_on: [/tasks/ds2-build-stamp.md, /tasks/ds2-first-scenario.md]
touches: [tools/doors.py, tests/scenarios]
tags: [ds2]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-03T00:00:00Z
---

# DS2 build: check DS2 door frames and anchors in game

**Opened (agent, 2026-12-03):** follow-up of [ds2-actor-mind-doors](/tasks/ds2-actor-mind-doors.md).

## Found
- DS2 door OJFFs (2400-2770) all have SCMD 0. Their BMPs hold 2 or 3 frames (2400: three 64x64; 2445: 6x49 then
  58x49; 2505: 43x60 then 16x64), and 2770 ("Hole") one.
- `doors._frames` (DS2): closed = frame 0, open = last frame, both drawn at the OJFF anchor (+2/+4). Frame widths
  differ, so a shared anchor may misplace the open leaf.
- DS2 EXE file 0x691EA: state & 3 -> slot 1, else slot 2; the frame word comes from a resident table
  `[0x6573] + obj[+0x16] * 0x48 + slot * 2` (not traced: where that table is filled from).

## Do
- Look at a few DS2 doors closed and open in game (D2RG3D: 2445/2446, 2453/2454; D2RG43: 2505) and fix the frame
  pick or the anchor if the open leaf is wrong; trace the 0x6573 table fill if needed.

## Done when
A harness scenario opens a DS2 door and its open art sits in the doorway.

## Result (2026-12-03)
No fix needed: the frame pick and the shared anchor are right. Offline renders of D2RG3D and D2RG43 and scenario
`tests/scenarios/ds2_door.json` (D2RG3D: Explore, Unlock + OpenDoor on DR2453 and DR2449, shots closed/open) show
it: a door in a N-S wall (bmp 1308/1310: 2445, 2449) is a thin edge-on pole closed (frame 0) and a face-on panel
swung into the room from the hinge open (frame 1); the 2453/2454 double door (bmp 1312/3489) is two leaves meeting
closed and two leaves against the jambs open; 2505 (bmp 3369) is a panel filling the doorway closed and a narrow
leaf open. The differing frame widths are the oblique view of a door turning 90 degrees. The 0x6573 table fill was
not traced (no disassembler, and the art needs no other pick).
