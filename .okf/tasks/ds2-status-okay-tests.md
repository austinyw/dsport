---
type: task
title: 'DS2 build: translate status "Okay" tests (status != 1, == 1, > 1)'
description: 'DS2 scripts test their own object''s status against 1 (Okay) 215 times; core.field_formula only knows DS1''s `> 2` = down or dead, so `!= 1` / `== 1` / `> 1` stay untranslatable.'
status: draft
task_state: in-progress
priority: 5
size: S
depends_on: [ds2-field-codes.md]
touches: [tools/translate/core.py]
tags: [ds2]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-03T00:00:00Z
---

# DS2 build: translate status "Okay" tests

**Opened (agent, 2026-12-03):** follow-up of [ds2-field-codes](/tasks/ds2-field-codes.md), which mapped DS2 status
(field 22) to DS1's 73; see [DS2 field map](/reference/ds2-field-map.md).

## Goal
DS2's `obj_special(0x27).22 != 1` (188 assumed true, 27 bodies skipped), `== 1` (5) and `obj_special(0x2C).22 > 1`
(28) translate instead of staying TODOs in the DS2 Stage A.

**Result (2026-12-03):** `core.status_formula` splits status tests at 3 (down or dead: `HPLT(o,1)`) or at 2 (not
Okay: `OR(HPLT(o,1), StateCheck(o,STATE_STUNNED))`, negated for Okay); New counts as Okay. DS2 Stage A `status test`
TODO lines 27727 -> 0 (e.g. D2RG0121.baf: `HPLT("DS445",1) | StateCheck("DS445",8)`); DS1's one `< 2` (DS232)
translates too. No scenario: the tests guard handler bodies of stunnable creatures that no DS2 scenario reaches yet.

## Do
- Status codes (DSUN.EXE condition names): 0 New, 1 Okay, 2 Stunned, > 2 down or dead. `!= 1` = not Okay: stunned,
  down or dead (or New). Pick the GemRB test: e.g. `OR(HPLT(o,1), StateCheck(o,STATE_STUNNED))`, or treat
  special 0x27 in a handler as the running object (alive while its script runs) and check what the handlers do.
- Check whether DS1 scripts use the same forms (DS1 TODO files) and share the fix.

## Done when
The DS2 Stage A TODO count for `status test` drops, checked on one DS2 script that tests `.22 != 1`.
