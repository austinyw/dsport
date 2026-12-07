---
type: task
title: 'Linara''s healing reply: check it fits every story state'
description: 'The healing reply is added to every "What do you say?" menu of Linara''s dialog; check none comes after the village falls or she turns hostile.'
status: draft
task_state: done
parent: temple-services
priority: 5
size: S
touches: [tools/translate/stores.py]
verify: [linara_hostile_no_healing, temple_services]
tags: [shops, dialog]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-06T12:00:00Z
---

# Linara's healing reply: check it fits every story state

## Goal
Linara (Gedron) sells healing through her store ST000118 (task temple-services): `translate/stores.HEALERS` adds "Can you tend to our wounds and ills?" to all 82 "What do you say?" (@6) states of G0680001. Check in play that those menus only come up while she is alive, friendly and in the village, and add a trigger (e.g. a story global) where one does not fit (after "You have destroyed this village", @196).

Result (2026-12-06): no story state needed a gate (the "village destroyed" openings end at @196 and switch her dialog); the hostile case did, so the service replies now carry `!Allegiance(Myself,ENEMY)` (scenario `linara_hostile_no_healing`).

## Done when
The reply shows only where Linara would plausibly heal; a scenario covers one excluded state if any.

## Findings (2026-12-06)
Reachability over the built G0680001 (every root state, following GOTOs): the openings fall into 8 groups by text.
- @188 ("You should not have attacked Wyrmias!") and @190 ("by your own hand!") reach only @196, which ends the talk with `SetDialog("G0681290")` and `RunAwayFrom`: she never shows the menu again. No @6 state shares a path with @196.
- @189 ("How could Wyrmias be so cruel?", the village fell, not by the party) reaches the menu. She is alive, friendly and in the village, and the village needs a healer more than ever, so the reply stays.
- @192, @194, @195 reach the menu (friendly states). @191 and @193 reach no menu at all.
- Hostility: `DS116.baf` turns DS118 into an enemy (`ChangeEnemyAlly("DS118",255)`) when the party attacks the villagers. A click on an enemy attacks (`GameControl.cpp:2563`), but `TargetMode::Talk` (the Talk button) still opens her dialog, and its menu offered the healing store. Fix: `stores.scribe_replies` gives the service replies (healer and scribe) `!Allegiance(Myself,ENEMY)`. Scenario `linara_hostile_no_healing` covers it; `temple_services` covers the friendly menu.
