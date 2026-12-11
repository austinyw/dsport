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

DS1 has no drinks screen and no tavern you can enter (the Headless Giant Tavern in the main city is only named, in the offer of GPL 145's speaker, `@4999`/`@5001`). So the first "tavern" is **Melkor, merchant of Gedron** (object 233, `ST000233`), who sits at his table at the Gedron carnival: his store gets a Drinks service beside Buy & Sell. Two more keepers followed (task tavern-rumours-more-regions): the Bowyer of Teaquetzl (object 283) and Serf, who sells crops on the sly in Draj's fields (object 234). Every name, price and text below is new content written by the port (task [tavern-drinks-rumors](/tasks/tavern-drinks-rumors.md)), drawn from DS1's own dialog facts.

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

## Rumours (DSRUMGED, by Wyrmias' state)
Rumours 1, 2, 3 and 11 are told only while Wyrmias rules Gedron, 12-15 only after; the rest are `True()` (task [tavern-rumours-quest-state](/tasks/tavern-rumours-quest-state.md), 2026-12-06). "Rules" means none of these `GN052` bits is set (`rumours.WYRMIAS_RULES` / `WYRMIAS_GONE`):
- **16** he released the village (the bargain, GPL 69, `G0690001` s338 sets 16|32); Melkor's own thanks (`@448`, `G0710001` s24) test this bit.
- **64** the party beat him (`DS32.baf`, his HP below 1).
- **128** he left the region (`S0725C78` "Wyrmias leaves the region", `@7846`; `S08009F8`). Linara's thanks (`@109`, `G0760063` s2) test 64 or 128.
- The massacre ending (bits 1|256, `GF179`) kills Melkor too, so it needs no rumour state. (`GF277`, `GF308` and the `L0xxF` flags are not this: spell-book reward, "thanked already" and per-dialog reply flags.)

The `.d` trigger of a rumour is one trigger a line (`plain/dsrc` splits on newlines).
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
12. (after) Wyrmias is gone, and Gedron breathes again. The mayor speaks with his own voice now, though he still flinches when a stranger walks in on foot.
13. (after) That black statue by the well stands unfinished. Nobody will touch it, and nobody stands near it after dark. I would sooner see it sunk in the silt.
14. (after) Strangers broke Wyrmias' hold on Gedron. Linara tells anyone who will listen that the village owes them more than it can ever pay.
15. (after) The ground where Wyrmias walked is still grey and dead. A defiler's mark outlasts the defiler; it will be years before anything grows there.

The after-the-fact rumours say nothing of how he went, since all three endings count. Sources: `@140`, `@204`, `@210`, `@226`/`@233`/`@234` (Wyrmias, the statue, the guards sold to Draj), `@173`/`@239` (Father Garyn, Teaquetzl, pith extract), `@242` (Linara), `@2193`/`@2195`/`@2323` (Kel, Jark), `@130` (silt horror). Checked by scenario `tavern_drinks`: 300 draws for each `GN052` value (0, 16, 64, 128, 0) see exactly the expected 11 rumours, and a real Drink press after the bargain tells no ruling rumour.

## The Bowyer of Teaquetzl (ST000283, rumours DSRUMTEA)
| Drink | Price | Strength | Rumour chance |
|---|---|---|---|
| Well water | 2 | 0 | 50 % |
| Kank nectar | 4 | 5 | 60 % |
| Broy | 3 | 15 | 80 % |
| Cactus wine | 7 | 25 | 100 % |

Rumours (DSRUMTEA; `True()` unless marked: 7 only before the battle, `!Global("GF631")`; 8 only while Wyrmias rules Gedron, `WYRMIAS_RULES`):
1. Chahl founded this village. He broke his chains in Nibenay and crossed the Silt Sea on foot to get here. Slow of speech, they say, but nobody says it twice to his face.
2. Kwerin came here a few years back, and folk like him well enough. Watch him at council, though. A man who smiles that much is counting the chairs.
3. Katura is not Chahl's own blood; a mul has no children. He took her in, and he would tear down Draj with his hands for her. She goes wandering all the same.
4. Chahl found the visionary stumbling through the desert, a halfling half dead from sun. Now he shouts that war will swallow every village. Most laugh. I am fletching arrows.
5. Dominy built our well when Teaquetzl was founded, and it has never once run dry. That is why my water is cheap here. Ask him about it and he will talk until the moons rise.
6. The armorer is not allowed to sell to strangers, and neither am I, by the council's word. Bring a nod from Chahl, or keep your voice down when you buy.
7. The Drajian army is massing. If the other slave villages do not stand with us, our bones will be bleaching in the sun before the season turns.
8. We sent word to Gedron for warriors, and heard nothing back. Something is wrong there. Free folk do not go quiet all at once.
9. Quirri feathers make the truest fletching on Athas. The birds nest out on the scrub; I pay well for the long tail feathers, if you happen to shoot one.
10. The forge is open to anyone who needs it. Our smith has no time to make anything for you; every hand in the village is beating out armor for the war.
11. Old Nibenay still wants its slaves back, they say, and its templars have long memories. Chahl took something from a templar there when he ran, and it was not gold.
12. (GF631, the Drajian army turned back) The Drajian army broke against us and ran for home. I have more arrows than I can sell now, and I have never been so glad of it.
13. (GF631) Chahl says the free villages stood together, and that is the only reason we are alive. Even Kwerin cheered, and I think he meant it.
14. (`WYRMIAS_GONE`) Word came from Gedron at last. A defiler held the village in his fist until strangers broke his grip. Free folk do not stay quiet forever.

Sources: `@1212`-`@1262` (Chahl, Kwerin, Katura, the visionary, Dominy's well, the war), `@1311`/`@1314` (Chahl's past), `@1606`-`@1632` (the Bowyer, quirri arrows, the council's ban, the forge).

## Serf, in Draj's fields (ST000234, rumours DSRUMDRJ)
| Drink | Price | Strength | Rumour chance |
|---|---|---|---|
| Lemon water | 3 | 0 | 50 % |
| Grape juice | 5 | 5 | 60 % |
| Pear cider | 4 | 15 | 80 % |
| Field beer | 6 | 25 | 100 % |

Rumours (DSRUMDRJ; `True()` unless marked: 2 only before the battle, `!Global("GF631")`; 7 and 8 only while Dagolar lives, `!GlobalGT("SPRITE_IS_DEADDS26")`; 6 stays `True()`, as Tectuktitlay stays withdrawn through all of DS1, `@2623`):
1. Don't look at the guards, and they won't look at you. Every cup I pour, I'm stealing from some noble's table. That's the best taste of all.
2. More guards on the gates every day. They're getting ready for a big campaign, but nobody tells us who it's against. Some slave village out in the desert, I'd wager.
3. Old One-Eye is the wisest of us. He keeps to the middle of the field. He lost the eye to a sink worm on the scrub plains, and he will tell you the desert is worse than the whip.
4. That stone thing in the field was here before the city was built. There was a great gem set in it once. Somebody pried it out years ago, and nobody has seen it since.
5. The bone-wall to the east has a weak spot. I'm not saying I know where. I'm saying a strong arm and a heavy hammer might find it.
6. Tectuktitlay has not been seen in a long while. The templars squabble and panic like kanks without a queen. Good. Let them eat each other.
7. Someone called Dagolar lives near the city. You can get into his domain through the sewers, they say. Nobody who went in has come out.
8. A templar once followed Dagolar to see what he was about. Now he's part of a statue down in the dark, they say, still alive and screaming. Curiosity is a poor trade.
9. The old slaves tend the crops. The strong ones go to the pits or the pyramid. Pray you never get strong enough to be worth the trouble.
10. Escaped slaves build villages out in the waste. Most dry up within a year, and their people come crawling back. Water is the real master out there.
11. Psionicists from the institute in Draj wander off sometimes, chasing some old path in the sand. One of them forgot his own name doing it, or so he wishes.
12. (GF631) The army marched out to crush a slave village and came back half its size. The templars blame each other. Nobody blames the slaves, not out loud.
13. (`SPRITE_IS_DEADDS26` > 0) Dagolar is dead, they say. Strangers went down through the sewers and came back up again. Nobody knows who, and nobody is asking too loudly.
14. (`SPRITE_IS_DEADDS26` > 0) The things in Dagolar's tunnels have gone quiet. Maybe even the statues get to die now. I hope so; nobody deserves what he made of them.

Sources: `@3966`-`@4032` (the fields, Old One-Eye, the guards, the bone-wall, the stone thing and its stolen gem, the campaign, Serf's secret crops), `@177`/`@4043`-`@4078` (Dagolar), `@2425`/`@2570`/`@2576` (Tectuktitlay), `@3771` (Maris).

Teaquetzl is checked by scenario `tavern_drinks_teaquetzl` (Gedron by `tavern_drinks`). Teaquetzl's well water is the cheapest drink in DS1 because its well has never failed (`@1249`); Serf pours fruit drinks from the crops he steals. Rumours that state the situation before the party acts follow the quest state ([tavern-rumours-quest-state-more](/tasks/tavern-rumours-quest-state-more.md), 2026-12-10; `rumours.ARMY_COMING`/`ARMY_BEATEN`, `DAGOLAR_ALIVE`/`DAGOLAR_DEAD`), checked by `tavern_drinks_teaquetzl` (it draws DSRUMDRJ too, from Teaquetzl). Dagolar (object 26, script name DS26) sets no DS flag when he dies, so the death var counts only his combat death: the Device of Tectuktitlay dissolves him with `DestroySelf` (S049B0C1 `@7335`), which sets none, and the rumours then still call him alive ([follow-up](/tasks/dagolar-device-death-var.md)).
