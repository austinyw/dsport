---
type: task
title: 'DS exits: build the walk-in trigger'
description: 'After the user confirms that the original travels on walk-in: make walking Player1 into a DS1/DS2 exit run the same exit handler as a click, once per entry, with walk-in scenarios for both games.'
status: draft
task_state: in-progress
parent: ds-exit-walk-in-trigger
priority: 4
size: M
depends_on: [/tasks/ds-exit-walk-in-trigger.md]
touches: [tools/translate/bafbuild.py, tests/scenarios]
tags: [ds1, ds2, areas]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-17T00:00:00Z
---

# DS exits: build the walk-in trigger

**Opened (agent, 2026-12-17):** from [ds-exit-walk-in-trigger](/tasks/ds-exit-walk-in-trigger.md), which holds the evidence and the question. Promoted 2026-12-17: the user confirmed that walking into a DS2 exit asks whether to leave (yes/no).

**Why:** GemRB never takes a travel region on a plain walk (gemrb-facts, "Walking into an exit never travels"), so a player who walks along a map edge passes an exit without any prompt.

**Possible approach (not tried):** in `bafbuild.py`, where regions with a `handler` become scripted travel regions, also append a proximity region over the same polygon, with the same fields as the `Move<k>` regions and its own script from the same handler, guarded by `Entered(Player1)`. `handler_script` caches by `(chunk, offset)` only, so the key needs the region kind too.

**Risks to check:**
- A click on the exit also walks Player1 into the proximity box, so the handler can start twice (two prompts, or a second dialog cancelling the first one's Yes teleport).
- After a No, the prompt must not reopen until the party has left the box.
- The travel region checks that the party is gathered; a proximity region does not.
- A party that arrives inside or next to an exit box must not be sent straight back.
- Walking past an exit along the edge now prompts.

## The closed city gate (user, 2026-12-17)
At the exit just below the DS2 new-game start (D2RG32), the original does not ask: it says the city gates are closed, until a nearby NPC tells the party they can travel through it. Walking in must run that exit's own handler, so it shows the closed message before the talk and the normal exit after it. Not yet traced in the GPL. A possible lead: "The gates are locked." (strings @8652) is used by the dialogs S137C276 and S137C277.

## Done when
A scenario walks the party (`move`, no click) into a DS1 exit and one into a DS2 exit and each gets its exit prompt or travels; a No does not reopen the prompt; walking into the D2RG32 exit shows the closed-gate message before the NPC's permission and the normal exit after it; and the click scenarios (`yes_no_exit`, `exit_side_effects`, `ds2_exit_d2rg01`) still pass.

## Progress (agent, 2026-12-18)
- Walk-in regions (`bafbuild.translate_inits`, `Walk<k>`): the touching boxes of one exit are merged into one polygon (`bafbuild.merge_boxes`), since GemRB counts an actor in one trap at a time and a step from one box into the next was a new entry that reopened the prompt after a No (D1RG26's hole, three boxes in a U).
- The "prompt opens only some of the time" of the parked session was the test's walk: with the harness `move`/`do MoveToPoint` running, Player1 kept walking after the region's `ActionOverride` and the queued `StartDialogOverride` never ran (DebugMode 8 trace). The scenarios walk by a ground `click` past the exit (pitfalls.md).
- DS1: `exit_walk_in` (walk in, prompt, No, no reopen for 6 s) and `exit_walk_in_yes` (walk in, Yes, D1RG28) pass twice each and are proven on main's game; `yes_no_exit` and `exit_side_effects` still pass.
- DS2: `ds2_exit_walk_in_gate` (closed gate: S137C276, no reopen) and `ds2_exit_walk_in_gate_open` (gnum[84] bit 1 set at the start: S137850D, Yes, D2RG3B) written, not yet a valid test: the click to 3576,4700 lies below the view's lowest centre (map 4736 tall), so the harness aim landed at raw 3576,4616, inside the gate box: an exit click. The closed-gate run passed that way (proves nothing about walk-in); the open-gate run opened no dialog. Next: pick a ground target the view can centre on whose path crosses the box (e.g. walk along the strip from x<3360 to x>3840, after checking walkability), or start south of the box. The permission is set as a global, not by talking to the NPC. ds2_exit_d2rg01 still passes on this branch's DS2 build.
- A second walk-in in the same run proved unreliable to script (Player1 can stop wedged at the hole's rim; a click far off screen after a dialog lands on Player1), so No and Yes are separate scenarios.