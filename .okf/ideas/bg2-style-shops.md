---
type: idea
title: 'BG2-style shops'
description: 'Shops should use a UI like Baldur''s Gate 2 shops.'
status: draft
idea_state: accepted
tasks: [/tasks/shops-to-sto.md, /tasks/store-window.md, /tasks/store-window-ds1-capture.md, /tasks/store-service-screens.md, /tasks/tavern-drinks-rumors.md, /tasks/tavern-rooms.md, /tasks/temple-services.md, /tasks/item-identification.md]
tags: [ui]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-11-24T07:51:15Z
sources:
  - id: features-md
    resource: git:77ea09f:FEATURES.md
    title: 'FEATURES.md (removed; ideas moved here)'
---

# BG2-style shops

Shops should use a UI like Baldur's Gate 2 shops.

## Tasks
- [Merchants as STO stores](/tasks/shops-to-sto.md)
- [Store window (BG2-style shop UI)](/tasks/store-window.md)
- [Store window: item info on right-click](/tasks/store-item-info.md)
- [Store window: Dark Sun look](/tasks/store-window-look.md)
- [Store window: compare with the DS and BG2 captures](/tasks/store-window-ds1-capture.md)

## Services like BG2 (user, 2026-12-02)
With five BG2 screenshots (`ref\captures\bg2*.PNG` in the main checkout): BG2 "has the superior interfaces. Ours should be a mix of the two." All of these "should be used in the port, and should be useable like BG2 with the visual font of Dark Sun":
- **Shop** (`bg2shop`): the buy/sell screen.
- **Drinks** (`bg2drinks`), net new: talk to tavern owners, pay for drinks, get rumors in return: "references to the nearby land, lore, random goings-on, and quest seeds." [tavern-drinks-rumors](/tasks/tavern-drinks-rumors.md)
- **Identify** (`bg2identify`), offered at temples. "All items come stock identified in Dark Sun, which really doesn't make sense"; unidentified items should work as their base item without the bonuses until identified. [item-identification](/tasks/item-identification.md)
- **Rooms** (`bg2tavern`): rent rooms, "with different bonuses for different types. Some rooms are only offered in nice places." [tavern-rooms](/tasks/tavern-rooms.md)
- **Temple** (`bg2temple`): healing, cure disease and other cleric spells for money. [temple-services](/tasks/temple-services.md). The service replies (`stores.scribe_replies`) carry `!Allegiance(Myself,ENEMY)`: a click on an enemy attacks, but the Talk button still opens its dialog. Linara's story endings need no gate: @188/@190 ("village decimated", by the party's attack) go only to @196 (she leaves, SetDialog G0681290); after @189 (Wyrmias did it) she is still the village healer, so that menu keeps the reply ([linara-healing-story-gating](/tasks/linara-healing-story-gating.md), scenario `linara_hostile_no_healing`).
- The shared frame for these screens: [store-service-screens](/tasks/store-service-screens.md).
