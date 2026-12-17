---
type: task
title: 'DS exits: build the walk-in trigger'
description: 'After the user confirms that the original travels on walk-in: make walking Player1 into a DS1/DS2 exit run the same exit handler as a click, once per entry, with walk-in scenarios for both games.'
status: draft
task_state: proposed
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

**Opened (agent, 2026-12-17):** from [ds-exit-walk-in-trigger](/tasks/ds-exit-walk-in-trigger.md), which holds the evidence and the question. Promote this only if the user answers "yes, match it".

**Why:** GemRB never takes a travel region on a plain walk (gemrb-facts, "Walking into an exit never travels"), so a player who walks along a map edge passes an exit without any prompt.

**Possible approach (not tried):** in `bafbuild.py`, where regions with a `handler` become scripted travel regions, also append a proximity region over the same polygon, with the same fields as the `Move<k>` regions and its own script from the same handler, guarded by `Entered(Player1)`. `handler_script` caches by `(chunk, offset)` only, so the key needs the region kind too.

**Risks to check:**
- A click on the exit also walks Player1 into the proximity box, so the handler can start twice (two prompts, or a second dialog cancelling the first one's Yes teleport).
- After a No, the prompt must not reopen until the party has left the box.
- The travel region checks that the party is gathered; a proximity region does not.
- A party that arrives inside or next to an exit box must not be sent straight back.
- Walking past an exit along the edge now prompts.

## Done when
A scenario walks the party (`move`, no click) into a DS1 exit and one into a DS2 exit and each gets its exit prompt or travels; a No does not reopen the prompt; and the click scenarios (`yes_no_exit`, `exit_side_effects`, `ds2_exit_d2rg01`) still pass.
