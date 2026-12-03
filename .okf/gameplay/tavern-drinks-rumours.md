---
type: concept
title: 'Tavern drinks and rumours'
description: 'BG2-style drinks screen: which DS1 merchants pour drinks, the drink list, the rumour chance and every rumour text (new content, for the user to review).'
status: draft
tags: [shops, ui, content]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-03T20:00:00Z
---

# Tavern drinks and rumours

DS1 has no drinks screen and no tavern you can enter (the Headless Giant Tavern in the main city is only named, in the offer of GPL 145's speaker, `@4999`/`@5001`). So the first "tavern" is **Melkor, merchant of Gedron** (object 233, `ST000233`), who sits at his table at the Gedron carnival: his store gets a Drinks service beside Buy & Sell. Every name, price and text below is new content written by the port (task [tavern-drinks-rumors](/tasks/tavern-drinks-rumors.md)), drawn from DS1's own dialog facts.

## How it works (native engine features)
- `tools/translate/rumours.py`: `TAVERNS[game][oid] = (rumour DLG, drinks)`, `RUMOURS[dlg] = [(trigger, text)]`. `stores.write_sources` calls it: drink names and rumours go into `strings.tra` (as journal texts do), the store YAML gets `drinks:` and `rumours:` (`plain/storesrc.py`), and the rumour DLG is written as `<src>/dlg/<RES>.d`, one root state per rumour.
- The STO carries the drinks (header 0x4C, 20-byte entries: name, price, strength), `STO_DRINK`, and the tavern rumour DLG at 0x44 (`formats.write_sto(drinks=, rumours=)`); GemRB's `GetStore()` then lists the Drinks service.
- `DSStore` drinks view: the drink list in the left pane, the rumours in the right pane, the Buy button as "Drink". Drinking pays the price, adds the strength to the selected character's `IE_INTOXICATION` (no more drinks above 80, as GUISTORE.py) and calls `GemRB.GetRumour(chance, dlg)`, which rolls the chance and picks a random root state whose trigger is true (`Dialog::FindRandomState`: a state **needs** a trigger, `True()` for "any time"). A rumour can therefore wait for a quest flag with a normal trigger (`Global("GF…","GLOBAL",1)`).
- Rumour chance = `min(100, 50 + 2 × strength)` (`DSStore.RumourChance`, a port choice; BG2 passes the strength itself, which would make water useless).
- The panel keeps the newest three rumours.

## Melkor's drinks (ST000233, rumours DSRUMGED)
| Drink | Price | Strength | Rumour chance |
|---|---|---|---|
| Water, a full cup | 4 | 0 | 50 % |
| Kank nectar | 4 | 5 | 60 % |
| Broy | 3 | 15 | 80 % |
| Spiced wine | 8 | 25 | 100 % |

## Rumours (DSRUMGED, all `True()` for now)
1. They say the traveller who took Gedron came in on foot, alone and silent. A day later the mayor spoke with his voice. Mind-benders or worse; I keep my eyes on my cup.
2. Gedron's guards did not die defending it. Wyrmias sold the lot to a Drajian patrol, and they marched off quietly. Somewhere to the north a dwarf commander holds them for sale.
3. That black statue by the well grows a little every few weeks. Wyrmias has people scouring the wastes for the missing pieces. Whatever it is, it is not meant for Gedron.
4. If you need herbs or salves, go southeast to Teaquetzl. Father Garyn the druid makes a pith extract from cactus that will put a raving man to sleep.
5. Linara keeps half this village alive with her healing. Mark my words, the day she breaks, Gedron breaks with her.
6. Kel sells oddities gathered from all over Athas, and he never gives the same name twice. Someone, somewhere, would pay well to know who he really is.
7. Jark swears his obsidian is the best this side of Draj. It is, too. Bone breaks; obsidian only chips.
8. The Drajian army takes slaves the way the wind takes sand. Every caravan through here has lost someone to their pens.
9. Don't trust the silt. Old men on the shore tell of horrors with tentacles that drag whole skimmers under, crew and all.
10. Water is worth more than ceramic out here. A cup of it costs me more than this broy, and it should cost you more too.
11. A defiler's magic leaves the ground grey and dead for years. Watch where Wyrmias walks: nothing grows there again.

Sources: `@140`, `@204`, `@210`, `@226`/`@233`/`@234` (Wyrmias, the statue, the guards sold to Draj), `@173`/`@239` (Father Garyn, Teaquetzl, pith extract), `@242` (Linara), `@2193`/`@2195`/`@2323` (Kel, Jark), `@130` (silt horror). Rumours 1, 2, 3 and 11 describe Wyrmias as still in power: once the quest flag for his death is known they should get `!Global(...)` triggers and after-the-fact variants ([follow-up](/tasks/tavern-rumours-quest-state.md)).
