---
type: task
title: 'Rest only at DS1 fire rings, with DS1''s healing'
description: 'DS1 rests only at a fire ring, and its rest casts the party''s cure spells rather than healing everyone to full. The port lets the party rest in every area, and GemRB''s rest heals to full.'
status: draft
task_state: open
priority: 3
size: M
parent: rules-ds-vs-bg2-audit
depends_on: []
touches: [tools/ie/formats.py, gemrb/GUIScripts/darksun, tests/scenarios]
tags: [rules, rest, ds1, lethality]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-05T18:00:00Z
---

# Rest only at DS1 fire rings, with DS1's healing

**Opened (agent, 2026-12-05):** found by [rules-ds-vs-bg2-audit](/tasks/rules-ds-vs-bg2-audit.md); see the row in [Dark Sun way or GemRB way](/decisions/ds-vs-gemrb.md).

## DS1 (sources)
- Manual PDF p5: "Safe places to rest are depicted by a fire ring. To camp, move the Look icon over the fire ring and left-click. As you rest, characters with cure spells automatically cast them on wounded characters. Psionic Strength Points are fully restored, as well as all the spells that spellcasters can cast."
- Cluebook PDF p12 (slave pens): "Use this campfire ring to rest, heal, and regain your spells. If you rest twice, it will be time for you to fight in the Arena. Remember that every time you rest, eight hours pass." PDF p14 and other areas: "A fire ring lies on the floor. The party can rest here."
- The fire rings are item 1307 "Rest icon" (opends `world-dump-ds1.md`).
- Not decoded: whether a DS1 rest heals HP beyond the cure spells it casts. Find the rest handler in DSUN.EXE before choosing the heal amount.

## Port now
`tools/ie/formats.py` gives every area `area_type` 0x80 (can rest), and GemRB's rest heals to full (`Game::RestParty` with hp 0).

## Do
- Rest only at a fire ring: clicking the ring rests (its USE handler), and the Rest button refuses elsewhere (area flag or a GUIScript check).
- Heal as DS1 does: the party's cure spells cast on rest (GemRB `splspec.2da` flag 16) plus the decoded natural healing, not a full heal.
- Coordinate with [rules-lethality-pass](/tasks/rules-lethality-pass.md) ("easy resting") and [tavern-rooms](/tasks/tavern-rooms.md).

## Done when
A scenario rests at a fire ring (spells back, HP as in DS1) and cannot rest away from one.

## Decision (user, 2026-12-06)
No resting anywhere: the party rests only at DS1 fire rings and in taverns. The user did not decide the healing half (DS1's rest casts the party's cure spells instead of healing to full); keep GemRB's rest healing until asked, and note the question in the result.
