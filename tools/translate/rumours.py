"""Tavern drinks and rumours (task tavern-drinks-rumors): new content, DS1 has no such screen.

As in BG2, a store with drinks gets the Drinks service (STO drink list, STO_DRINK flag) and a tavern rumour
DLG (STO header 0x44). DSStore's drinks view sells a drink and asks GemRB.GetRumour for a rumour: the engine
picks a random root state of that DLG whose trigger is true (Dialog::FindRandomState), so a rumour can wait
for a quest flag with an ordinary trigger. The texts are written here from DS1's own dialog and quest facts
(the land, lore, goings-on and quest seeds the user asked for, 2026-12-02) and listed for review in
.okf/gameplay/tavern-drinks-rumours.md; like the journal (translate/journal.py) they go into strings.tra as new text.

Prices are in ceramic pieces (party gold). Strength raises IE_INTOXICATION like BG2 and sets the rumour
chance (DSStore.RumourChance).
"""
import os

# DS object id of the merchant -> (rumour DLG, [(drink name, price, strength)]). DS1 only.
TAVERNS = {
    'ds1': {
        233: ('DSRUMGED', [("Water, a full cup", 4, 0), ("Kank nectar", 4, 5), ("Broy", 3, 15),
                           ("Spiced wine", 8, 25)]),     # Melkor, merchant of Gedron
        283: ('DSRUMTEA', [("Well water", 2, 0), ("Kank nectar", 4, 5), ("Broy", 3, 15),
                           ("Cactus wine", 7, 25)]),     # the Bowyer of Teaquetzl
        234: ('DSRUMDRJ', [("Lemon water", 3, 0), ("Grape juice", 5, 5), ("Pear cider", 4, 15),
                           ("Field beer", 6, 25)]),      # Serf, selling crops in Draj's fields
    },
}

# Wyrmias no longer rules Gedron once any GN052 bit is set: 16 he released the village (the bargain, GPL 69,
# G0690001 s338 sets 16|32; Melkor's thanks @448 test it), 64 the party beat him (DS32.baf), 128 he left the
# region (S0725C78 @7846, S08009F8; Linara's thanks @109 test 64 or 128). The massacre ending (bits 1|256,
# GF179) kills Melkor too, so his rumours need no state for it.
WYRMIAS_RULES = '\n'.join(f'!BitCheck("GN052","GLOBAL",{b})' for b in (16, 64, 128))   # one trigger a line
WYRMIAS_GONE = '\n'.join(['OR(3)'] + [f'BitCheck("GN052","GLOBAL",{b})' for b in (16, 64, 128)])
# GF631: the Drajian army was turned back at Teaquetzl (G1760001 "If you had not turned back the Drajian army";
# journal WAR2). Before it the army is massing (Teaquetzl) and Draj prepares a campaign (the fields).
ARMY_COMING = '!Global("GF631","GLOBAL",1)'
ARMY_BEATEN = 'Global("GF631","GLOBAL",1)'
# Dagolar has two actors. The organ beam (GPL 49@0x0310) kills DS27 and creates DS26.
# A teleport can remove either actor without killing him, so check deaths, not presence.
_DAGOLAR_DEATHS = [f'GlobalGT("SPRITE_IS_DEADDS{oid}","GLOBAL",0)' for oid in (26, 27)]
DAGOLAR_ALIVE = '\n'.join('!' + trigger for trigger in _DAGOLAR_DEATHS)
DAGOLAR_DEAD = '\n'.join(['OR(2)'] + _DAGOLAR_DEATHS)
# Tectuktitlay stays withdrawn through all of DS1 (@2623, @2472), so his rumour needs no state.

# rumour DLG -> [(trigger, text)]; trigger 'True()' = any time
RUMOURS = {
    'DSRUMGED': [
        (WYRMIAS_RULES, "They say the traveller who took Gedron came in on foot, alone and silent. A day later "
                        "the mayor spoke with his voice. Mind-benders or worse; I keep my eyes on my cup."),
        (WYRMIAS_RULES, "Gedron's guards did not die defending it. Wyrmias sold the lot to a Drajian patrol, "
                        "and they marched off quietly. Somewhere to the north a dwarf commander holds them for "
                        "sale."),
        (WYRMIAS_RULES, "That black statue by the well grows a little every few weeks. Wyrmias has people "
                        "scouring the wastes for the missing pieces. Whatever it is, it is not meant for "
                        "Gedron."),
        ('True()', "If you need herbs or salves, go southeast to Teaquetzl. Father Garyn the druid makes a "
                   "pith extract from cactus that will put a raving man to sleep."),
        ('True()', "Linara keeps half this village alive with her healing. Mark my words, the day she "
                   "breaks, Gedron breaks with her."),
        ('True()', "Kel sells oddities gathered from all over Athas, and he never gives the same name twice. "
                   "Someone, somewhere, would pay well to know who he really is."),
        ('True()', "Jark swears his obsidian is the best this side of Draj. It is, too. Bone breaks; "
                   "obsidian only chips."),
        ('True()', "The Drajian army takes slaves the way the wind takes sand. Every caravan through here "
                   "has lost someone to their pens."),
        ('True()', "Don't trust the silt. Old men on the shore tell of horrors with tentacles that drag "
                   "whole skimmers under, crew and all."),
        ('True()', "Water is worth more than ceramic out here. A cup of it costs me more than this broy, and "
                   "it should cost you more too."),
        (WYRMIAS_RULES, "A defiler's magic leaves the ground grey and dead for years. Watch where Wyrmias "
                        "walks: nothing grows there again."),
        # after his fall (any of the three endings above, so no word on how he went)
        (WYRMIAS_GONE, "Wyrmias is gone, and Gedron breathes again. The mayor speaks with his own voice now, "
                       "though he still flinches when a stranger walks in on foot."),
        (WYRMIAS_GONE, "That black statue by the well stands unfinished. Nobody will touch it, and nobody "
                       "stands near it after dark. I would sooner see it sunk in the silt."),
        (WYRMIAS_GONE, "Strangers broke Wyrmias' hold on Gedron. Linara tells anyone who will listen that "
                       "the village owes them more than it can ever pay."),
        (WYRMIAS_GONE, "The ground where Wyrmias walked is still grey and dead. A defiler's mark outlasts "
                       "the defiler; it will be years before anything grows there."),
    ],
    # Teaquetzl: @1212-@1262 (Chahl, Kwerin, Katura, the visionary, Dominy's well, the war with Draj),
    # @1311/@1314 (Chahl's past), @1606-@1632 (the Bowyer, quirri arrows, the council, the forge)
    'DSRUMTEA': [
        ('True()', "Chahl founded this village. He broke his chains in Nibenay and crossed the Silt Sea on "
                   "foot to get here. Slow of speech, they say, but nobody says it twice to his face."),
        ('True()', "Kwerin came here a few years back, and folk like him well enough. Watch him at council, "
                   "though. A man who smiles that much is counting the chairs."),
        ('True()', "Katura is not Chahl's own blood; a mul has no children. He took her in, and he would "
                   "tear down Draj with his hands for her. She goes wandering all the same."),
        ('True()', "Chahl found the visionary stumbling through the desert, a halfling half dead from sun. "
                   "Now he shouts that war will swallow every village. Most laugh. I am fletching arrows."),
        ('True()', "Dominy built our well when Teaquetzl was founded, and it has never once run dry. That is "
                   "why my water is cheap here. Ask him about it and he will talk until the moons rise."),
        ('True()', "The armorer is not allowed to sell to strangers, and neither am I, by the council's word. "
                   "Bring a nod from Chahl, or keep your voice down when you buy."),
        (ARMY_COMING, "The Drajian army is massing. If the other slave villages do not stand with us, our "
                      "bones will be bleaching in the sun before the season turns."),
        (WYRMIAS_RULES, "We sent word to Gedron for warriors, and heard nothing back. Something is wrong there. "
                        "Free folk do not go quiet all at once."),
        ('True()', "Quirri feathers make the truest fletching on Athas. The birds nest out on the scrub; I pay "
                   "well for the long tail feathers, if you happen to shoot one."),
        ('True()', "The forge is open to anyone who needs it. Our smith has no time to make anything for you; "
                   "every hand in the village is beating out armor for the war."),
        ('True()', "Old Nibenay still wants its slaves back, they say, and its templars have long memories. "
                   "Chahl took something from a templar there when he ran, and it was not gold."),
        # after the battle, and after Gedron was freed
        (ARMY_BEATEN, "The Drajian army broke against us and ran for home. I have more arrows than I can sell "
                      "now, and I have never been so glad of it."),
        (ARMY_BEATEN, "Chahl says the free villages stood together, and that is the only reason we are alive. "
                      "Even Kwerin cheered, and I think he meant it."),
        (WYRMIAS_GONE, "Word came from Gedron at last. A defiler held the village in his fist until strangers "
                       "broke his grip. Free folk do not stay quiet forever."),
    ],
    # Draj's fields: @3966-@4032 (the fields, Old One-Eye, the guards, the bone-wall, the stone thing and its
    # stolen gem, the campaign, Serf's crops), @177/@4043-@4078 (Dagolar), @2425/@2570/@2576 (Tectuktitlay)
    'DSRUMDRJ': [
        ('True()', "Don't look at the guards, and they won't look at you. Every cup I pour, I'm stealing from "
                   "some noble's table. That's the best taste of all."),
        (ARMY_COMING, "More guards on the gates every day. They're getting ready for a big campaign, but nobody "
                   "tells us who it's against. Some slave village out in the desert, I'd wager."),
        ('True()', "Old One-Eye is the wisest of us. He keeps to the middle of the field. He lost the eye to a "
                   "sink worm on the scrub plains, and he will tell you the desert is worse than the whip."),
        ('True()', "That stone thing in the field was here before the city was built. There was a great gem "
                   "set in it once. Somebody pried it out years ago, and nobody has seen it since."),
        ('True()', "The bone-wall to the east has a weak spot. I'm not saying I know where. I'm saying a "
                   "strong arm and a heavy hammer might find it."),
        ('True()', "Tectuktitlay has not been seen in a long while. The templars squabble and panic like "
                   "kanks without a queen. Good. Let them eat each other."),
        (DAGOLAR_ALIVE, "Someone called Dagolar lives near the city. You can get into his domain through the "
                        "sewers, they say. Nobody who went in has come out."),
        (DAGOLAR_ALIVE, "A templar once followed Dagolar to see what he was about. Now he's part of a statue "
                        "down in the dark, they say, still alive and screaming. Curiosity is a poor trade."),
        ('True()', "The old slaves tend the crops. The strong ones go to the pits or the pyramid. Pray you "
                   "never get strong enough to be worth the trouble."),
        ('True()', "Escaped slaves build villages out in the waste. Most dry up within a year, and their "
                   "people come crawling back. Water is the real master out there."),
        ('True()', "Psionicists from the institute in Draj wander off sometimes, chasing some old path in "
                   "the sand. One of them forgot his own name doing it, or so he wishes."),
        # after the battle at Teaquetzl, and after Dagolar's death
        (ARMY_BEATEN, "The army marched out to crush a slave village and came back half its size. The templars "
                      "blame each other. Nobody blames the slaves, not out loud."),
        (DAGOLAR_DEAD, "Dagolar is dead, they say. Strangers went down through the sewers and came back up "
                       "again. Nobody knows who, and nobody is asking too loudly."),
        (DAGOLAR_DEAD, "The things in Dagolar's tunnels have gone quiet. Maybe even the statues get to die now. "
                       "I hope so; nobody deserves what he made of them."),
    ],
}


def write(ctx, dlg_dir):
    """Register the drink names and rumours in ctx.tra, write each rumour DLG as <dlg_dir>/<RES>.d
    (plain/dsrc), and return {merchant oid: (rumour DLG, [(drink '@id', price, strength)])}."""
    out = {}
    for oid, (res, drinks) in TAVERNS.get(getattr(ctx, 'game', 'ds1') or 'ds1', {}).items():
        out[oid] = (res, [(ctx.string_ref(n), p, s) for n, p, s in drinks])
    for res in sorted({r for r, _d in out.values()}):
        os.makedirs(dlg_dir, exist_ok=True)
        lines = [f'// {res}: tavern rumours (tools/translate/rumours.py; GemRB.GetRumour picks a true root)',
                 f'BEGIN ~{res}~', '']
        for i, (trig, text) in enumerate(RUMOURS[res]):
            lines += [f'IF ~{trig}~ THEN BEGIN r{i}', f'  SAY {ctx.string_ref(text)}', '  IF ~~ THEN EXIT',
                      'END', '']
        open(os.path.join(dlg_dir, res + '.d'), 'w', encoding='utf-8', newline='\n').write('\n'.join(lines))
    return out
