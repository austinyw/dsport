---
type: task
title: 'Linara''s healing reply: check it fits every story state'
description: 'The healing reply is added to every "What do you say?" menu of Linara''s dialog; check none comes after the village falls or she turns hostile.'
status: draft
task_state: proposed
parent: temple-services
priority: 5
size: S
touches: [tools/translate/stores.py]
tags: [shops, dialog]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-06T12:00:00Z
---

# Linara's healing reply: check it fits every story state

## Goal
Linara (Gedron) sells healing through her store ST000118 (task temple-services): `translate/stores.HEALERS` adds "Can you tend to our wounds and ills?" to all 82 "What do you say?" (@6) states of G0680001. Check in play that those menus only come up while she is alive, friendly and in the village, and add a trigger (e.g. a story global) where one does not fit (after "You have destroyed this village", @196).

## Done when
The reply shows only where Linara would plausibly heal; a scenario covers one excluded state if any.
