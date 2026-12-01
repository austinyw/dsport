---
type: task
title: 'SETRECORD .75: the AI disposition of an object'
description: 'About 250 DS1 TODOs "no mapping for SETRECORD", nearly all obj.75 = 2/9/8/1 (what the AI does: 2 = fight). Find what each value means and map it to IE actions.'
status: draft
task_state: done
priority: 2
size: M
depends_on: []
touches: [tools/translate/actions.py, tools/translate/bafbuild.py, tools/translate/dlgbuild.py, tools/actors.py, tools/gen_ids.py, gemrb/override/action.ids, gemrb/baf]
tags: [actions, combat, ai]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-01T03:30:00Z
---

# SETRECORD .75: the AI disposition of an object

## Goal
`SETRECORD obj.75 = v` translates for the values DS uses, so creatures told to fight, flee or stand do so.

Result (2026-12-01): field 75 is DS's "mind": 1 flees, 8 stands by, every other value (0/2/4/9/10) fights (yuan-ti `8053:000E`). The CRE default script follows the record's mind (DSFLEE / none / DSCOMBAT), and `SETRECORD`/`SET` `obj.75 = v` → `ForceAIScript(<script>,<obj>,7)` (action 405). DS1 field-75 TODOs 33 → 5 (four on a computed object, GPL 42's read); SETRECORD TODOs left are fields 72/67/86. Dialog text +1.2 MB (30k action lines, mostly `.75 = 2` in long arena dialogs). Scenario `mind_flee`: the hostile Chaero (mind 1) does not attack; with DSCOMBAT forced back he hits at once (one-off control). Details: [Allegiance and hostility](/gameplay/allegiance-hostility.md) "Mind". Follow-ups: [mind-field-read](/tasks/mind-field-read.md), [mind-all-copies](/tasks/mind-all-copies.md).

## Context
- Counts (stale main build, 2026-12-01): `.75 = 2` 132 + 12 on `obj_special(0x26|0x27)`, `= 9` 79, `= 8` 28 + 3, `= 1` 12; also `.86 = 0` 4, `.74 = 2` 2, `obj_special(0x28).72 = name(-N)` 2 (see [other-id-assignment](/tasks/other-id-assignment.md)).
- Field 75 is the combat record's AI disposition (+0x1E; ref/opends gplx-field-map, yuan-ti dsun-exe-reference line ~588: "`SETRECORD .75 = 2` after `REQUEST(18, …, 2)`: fight"). The other values are not documented there: look in yuan-ti's engine sources and opends object-formats.md (line ~246, "disposition") for 1, 8, 9.
- `.75 = 2` mostly follows `REQUEST(18, x, 2)` + `HUNT(x)`, which already map to `ChangeEnemyAlly` + `Attack(Player1)` (GPL 17@0x03fb, lever 2268): it may be a no-op on top of those. Check where it stands alone.
- Code: `actions.map_action` (SETRECORD has no entry); fields: [Translator internals](/translation/translator-internals.md) "Object fields".

## Done when
The meanings of 1/2/8/9 are recorded in translator-internals, each is mapped (or written down why not), and a scenario shows one standalone `.75` change taking effect.
