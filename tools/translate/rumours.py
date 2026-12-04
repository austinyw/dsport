"""Tavern drinks and rumours (task tavern-drinks-rumors): new content, DS1 has no such screen.

As in BG2, a store with drinks gets the Drinks service (STO drink list, STO_DRINK flag) and a tavern rumour
DLG (STO header 0x44). DSStore's drinks view sells a drink and asks GemRB.GetRumour for a rumour: the engine
picks a random root state of that DLG whose trigger is true (Dialog::FindRandomState), so a rumour can wait
for a quest flag with an ordinary trigger. The texts are written here from DS1's own dialog and quest facts
(the land, lore, goings-on and quest seeds the user asked for, 2026-12-02) and listed for review in
.okf/content/tavern-rumours.md; like the journal (translate/journal.py) they go into strings.tra as new text.

Prices are in ceramic pieces (party gold). Strength raises IE_INTOXICATION like BG2 and sets the rumour
chance (DSStore.RumourChance).
"""
import os

# DS object id of the merchant -> (rumour DLG, [(drink name, price, strength)]). DS1 only.
TAVERNS = {
    'ds1': {
        233: ('DSRUMGED', [("Water, a full cup", 4, 0), ("Kank nectar", 4, 5), ("Broy", 3, 15),
                           ("Spiced wine", 8, 25)]),     # Melkor, merchant of Gedron
    },
}

# rumour DLG -> [(trigger, text)]; trigger 'True()' = any time
RUMOURS = {
    'DSRUMGED': [
        ('True()', "They say the traveller who took Gedron came in on foot, alone and silent. A day later the "
                   "mayor spoke with his voice. Mind-benders or worse; I keep my eyes on my cup."),
        ('True()', "Gedron's guards did not die defending it. Wyrmias sold the lot to a Drajian patrol, and "
                   "they marched off quietly. Somewhere to the north a dwarf commander holds them for sale."),
        ('True()', "That black statue by the well grows a little every few weeks. Wyrmias has people "
                   "scouring the wastes for the missing pieces. Whatever it is, it is not meant for Gedron."),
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
        ('True()', "A defiler's magic leaves the ground grey and dead for years. Watch where Wyrmias walks: "
                   "nothing grows there again."),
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
