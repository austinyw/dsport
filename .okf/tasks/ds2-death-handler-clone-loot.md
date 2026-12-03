---
type: task
title: 'DS2: item CLONE and corpse loot in death handlers'
description: 'D2RG44 death handler of object 2976 for object 2 (GPL 123@0x0321/0x032e) CLONEs item 5158 at the dead one''s cell and GIVEs everything the corpse carries into it; both stay TODOs (CLONE of an item, GIVE of all items from gname[6]).'
status: draft
task_state: open
priority: 6
size: S
depends_on: []
touches: [tools/translate/actions.py]
tags: [ds2, translator]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-03T00:00:00Z
---

# DS2: item CLONE and corpse loot in death handlers

**Opened (agent, 2026-12-03):** from [ds2-death-handler-give](/tasks/ds2-death-handler-give.md).

## Context
- D2RG44.baf, "CREATE_USE_TRIGGER handler 1 of object 2976 (DS2: runs when object 2 died)": `// TODO GPL123@0x0321 IF(811) -- condition: comparison (CLONE(name(-5158), 1, gname[1], gname[2], 6, 0) == 0); body skipped` and `// TODO GPL123@0x032e GIVE(32767, 32767, gname[8], gname[6]) -- GIVE of a computed item/count`.
- The original clones item 5158 (a container/pile object?) at the dead creature's cell and moves the corpse's items into it. Look up OBJEX 5158 first.
- GemRB already drops a dead actor's items at its feet (`Actor::CheckOnDeath`), and runs no actions on a corpse (see "DS2 event pseudo-objects" in [Object triggers](/translation/object-triggers.md)), so the GIVE may map to nothing (the items already lie there) and the CLONE to the item on the ground or to Player1, as GPL 123@0x036e does.
- `actions.CLONE` only creates creatures (`_create_at(ctx.creature(oid))`).

## Done when
GPL 123@0x0321/0x032e have no TODO in D2RG44.baf and object 2's death leaves item 5158 (if it is an item) where the party can get it, checked in a DS2 scenario.
