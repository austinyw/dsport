---
type: task
title: 'DS1: when the defiler wins the first (off-screen) arena bout, the party is sent in instead of the next wave against him'
description: 'In the opening arena, the defiler fights waves of monsters until he dies; in the port, once he wins the first bout the party is sent into the arena instead.'
status: draft
task_state: open
priority: 2
size: M
depends_on: []
touches: [tools/translate/bafbuild.py, tests/scenarios]
tags: [ds1]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-19T05:00:00Z
---

# DS1: when the defiler wins the first (off-screen) arena bout, the party is sent in instead of the next wave against him

**User report (2026-12-19):** "when the first arena fight happens offscreen, when the defiler wins it doesn't send another set of monsters against him. it instead sends the player party into the arena. in ds1 he fights waves until he dies."

**Likely related:** [handler-1297-compare-cases](/tasks/handler-1297-compare-cases.md) (open): D1RG0A's handler 3 of object 1297 (GPL 62@0x00ef) tests `GN049` only for 0 and 1; case 2 (0x111c) is the arena's second wave (CLONE 272/271/295/258, CREATE_ATTACK_TRIGGER) and is missing from the build. With it missing, the flow may fall through to the party's bout. Earlier arena work: [bout-pacing-celgor-dies](/tasks/bout-pacing-celgor-dies.md), [arena-bout-sligs](/tasks/arena-bout-sligs.md), scenario `bout_pacing`.

## Do
- Trace the original's sequence in GPL 62 (and the handlers it calls): how a won bout leads to the next wave, and what ends the series (Celgor's death) before the party is called. Do it on top of, or together with, handler-1297-compare-cases if that is the cause.
- Check against the original's behaviour (DOSBox capture or the GPL).

## Done when
- A scenario: Celgor wins the first bout, a second wave is created and attacks him, the series continues until he dies, and only then is the party sent in; passes. `bout_pacing` still passes.
