"""Quest journal: key DS1 flag writes add a GemRB journal entry, as BG2 does (task journal-quest-tracking).

DS1 has no journal. The text below is new content, not DS1's; it goes into strings.tra like any
translated string. GemRB's global script (bafbuild.REST_SCRIPT, BALDUR.BCS) runs every AI update, so one
block per entry there watches the flag, wherever it is set (a dialog, an area script, a handler):

    IF Global(<var>,"GLOBAL",<value>)  !Global(<seen>,"GLOBAL",1)
    THEN AddJournalEntry(<strref>,<section>)  SetGlobal(<seen>,"GLOBAL",1)  Continue()

Game::AddJournalEntry ignores an entry already in that section, but the seen flag keeps the block from
firing every update. Sections (Game.h JournalSection): 0 main, 1 quest (unsolved), 2 done (solved).
An entry with `solves` also moves the earlier entry (key) to the done section (SetQuestDone).

Flag meanings come from the translated dialogs (work/ds1/src/dlg/*.d): check the text around the
SetGlobal before adding an entry."""

SECTIONS = {'main': 0, 'quest': 1, 'done': 2}

# key: stable id (the seen flag is JQ<key>); var/value: the DS flag write that adds the entry, or
# trigger: a list of BAF triggers used instead (e.g. PartyHasItem for an item, which no flag marks)
# solves: a key or a list of keys whose entries move to the done section.
# GF005 is not a quest flag: many unrelated dialogs use it as a scratch value (0/1).
ENTRIES = [
    {'key': 'ESC1', 'var': 'GF548', 'value': 1, 'section': 'quest',
     # G1430349 (Mirlon, slave pens, region 29) s60 @4334: "Escape? ... first we will need money."
     'text': 'Escape from the Slave Pens\n\nMirlon, a slave held in the pens below the arena, will try to '
             'escape with us. First he needs something valuable to bribe the guards with.'},
    {'key': 'ESC2',
     'trigger': ['OR(2)', 'Global("DS_AREA","GLOBAL",1008)', 'Global("DS_AREA","GLOBAL",1010)'],
     'section': 'done', 'solves': 'ESC1',
     # D1RG26 (sewers below Draj) exits only to D1RG08 (S0604F3C, DS_AREA=1008) or D1RG0A (S060D9F1, DS_AREA=1010).
     'text': 'Escaped from Draj\n\nWe have made it out of the slave pens and the sewers beneath Draj into the '
             'open desert.'},
    {'key': 'GEM1', 'var': 'GF028', 'value': 1, 'section': 'quest',
     # G00503A3 (arena prisoner 318, region 2A) s13/s19: "Where is the gem?" -> @13
     'text': 'The Hidden Gem\n\nSemyon, a prisoner tied up in the arena, says a gem is hidden in one of the '
             'grain pots: in the kitchen, in the storage room, or near the fountain.'},
    {'key': 'GEM2', 'var': 'GF512', 'value': 1, 'section': 'done', 'solves': 'GEM1',
     # G1430349 (Mirlon) s50 @4345, after "Give the gem to Mirlon? Yes": his patron bribed the guard captain
     'text': 'The Gem for Mirlon\n\nWe gave the gem to Mirlon. A secret patron of his in the city has bribed '
             'the guard captain; now we only have to get past the guards.'},
    {'key': 'TQZ1', 'var': 'GF650', 'value': 1, 'section': 'quest',
     # S1839CCC/S183B0BE (Chahl's council, Teaquetzl, region 0B) and G1830001: "Excellent! ... Make sure you
     # visit the visionary." The visionary (G1860001) then asks for the hearts of the standing stones.
     'text': 'The Prophecy of Teaquetzl\n\nChahl, leader of the free village of Teaquetzl, believes we are the '
             'heroes of the visionary\'s prophecy: an army is coming to destroy the village, and we are to save '
             'it. Chahl asks us to visit the visionary first.'},
    {'key': 'WAR1', 'var': 'GF278', 'value': 1, 'section': 'quest',
     # S1849244 (Teaquetzl council) @5349: "the Drajian army is on the march ... Chahl will brief you."
     'text': 'The Drajian Army\n\nThe army of Draj is on the march against Teaquetzl. Chahl will brief us on '
             'the plan: the warriors of Teaquetzl and our allies must meet it in the field.'},
    {'key': 'WAR2', 'var': 'GF631', 'value': 1, 'section': 'done', 'solves': ['TQZ1', 'WAR1'],
     # G1760001 (Teaquetzl, region 0B): "If you had not turned back the Drajian army, all the slave villages..."
     'text': 'Victory over Draj\n\nThe Drajian army has been turned back. Teaquetzl and the free villages '
             'honor us as the heroes the visionary foretold.'},
    # Visionary's standing stones (task journal-escape-stones-ends): GF655 is set only by the visionary (G1860001 /
    # S186*, region 0B) when giving the teleportation rod DI30114; GF343..GF348 are set only by the six standing-stone
    # USEWITH handlers (GPL 83@0x0001: D1RG0B04, D1RG1F06, D1RG030A, D1RG1A05, D1RG0704, D1RG2603).
    {'key': 'STN1', 'var': 'GF655', 'value': 1, 'section': 'quest',
     'text': 'The Hearts of the Standing Stones\n\nThe visionary of Teaquetzl gave us a magical rod that can '
             'carry us between the ancient standing stones once their sparkling crystal hearts are restored. '
             'Teaquetzl\'s own heart was cast down its well.'},
    {'key': 'STN2',
     'trigger': ['Global("GF343","GLOBAL",1)', 'Global("GF344","GLOBAL",1)',
                 'Global("GF345","GLOBAL",1)', 'Global("GF346","GLOBAL",1)',
                 'Global("GF347","GLOBAL",1)', 'Global("GF348","GLOBAL",1)'],
     'section': 'done', 'solves': 'STN1',
     'text': 'The Standing Stones Restored\n\nWe have returned all six crystal hearts to the standing stones '
             'across the Tablelands. Every stone now answers the visionary\'s rod.'},
    # Allies against Draj (task journal-alliance-quests): an entry when the party meets each leader, moved to
    # done when that ally joins. No flag marks a final refusal (Chaya's @3200 sets none).
    {'key': 'CED1', 'var': 'GF192', 'value': 1, 'section': 'quest',
     # G0390001 (Chaya, region 1F) @3174 "I am Chaya, the village leader... Are you oppressors, like the bandits?"
     'text': 'The Warriors of Cedrilte\n\nChaya leads the village of Cedrilte, which suffers from bandit raids. '
             'If she can be won over, her warriors could stand with Teaquetzl against Draj.'},
    {'key': 'CED2', 'var': 'GF136', 'value': 1, 'section': 'done', 'solves': 'CED1',
     # G0390001 @3196 "we gladly agree to your alliance! We will send our warriors" (or @3199, reluctantly)
     'text': 'Cedrilte Joins the Alliance\n\nChaya has agreed to join the alliance against Draj. Her warriors, '
             'led by Uskuye, will march to Teaquetzl.'},
    {'key': 'HES1', 'var': 'GF177', 'value': 1, 'section': 'quest',
     # G0350001 (Hesutu, region 1A) @2312 "City troops killed my tribe", @2320 "left me without a focus in life"
     'text': 'The Last of Rukdrahch\'s Tribe\n\nHesutu is the last of Rukdrahch\'s tribe, which the city troops wiped out. He has lost '
             'his purpose in life; perhaps he could still help the free villages against Draj.'},
    {'key': 'HES2', 'var': 'GF178', 'value': 1, 'section': 'done', 'solves': 'HES1',
     # G0350001 @2343 "Will you supply weapons to Teaquetzl?" -> @2345 "Yes, I will do so... a new tribe!"
     'text': 'Weapons for Teaquetzl\n\nHesutu will supply weapons to Teaquetzl. He means to found a new tribe '
             'that carries on Rukdrahch\'s purpose, and ours.'},
    {'key': 'KAL1', 'var': 'GF719', 'value': 1, 'section': 'quest',
     # G20809E0 (Kalinin, region 08) @724 "I am Kalinin. I speak for all in this group."; set on every exit
     'text': 'A Band of Travelers\n\nKalinin speaks for a group of travelers with wagons and children. They might '
             'join our alliance against Draj.'},
    {'key': 'KAL2', 'var': 'GF268', 'value': 1, 'section': 'done', 'solves': 'KAL1',
     # G20809E0 @731 "we'll gladly join your alliance... Where shall we meet you?" @732 "Meet me at Teaquetzl." @733
     'text': 'Kalinin Joins the Alliance\n\nKalinin\'s people will hide their wagons and children in a village, '
             'then meet us at Teaquetzl to fight Draj.'},
    {'key': 'RAID', 'var': 'GF134', 'value': 1, 'section': 'main',
     # GF134 = the Mageran raiders stop raiding the caravans (task journal-raiders-truce). Set by G2150001 (region
     # 0E) @1572 "Of course, we agree. No more raids." (GPL 215@0x187c), by GPL 215@0x1a81, and on entering
     # region 1A once gflag 34/45 is set (GPL 28@0x0292). The caravan master (GPL 27@0x1a18) then names only
     # the wyvern riders (GF065) as raiders left; GPL 62 counts GF134/GF268/GF065 as allies who divert the
     # templars at the battle, and resets them (GPL 62@0x0192) only when the battle is replayed (gflag 269).
     'text': 'The Raids End\n\nThe Mageran raiders have promised to stop raiding the caravans. With the roads '
             'safer, our allies can turn their strength against Draj.'},
]

# DS2 (task ds2-journal): the main quest, from the DS2 Stage A dialogs (work/ds2/src/dlg). Keys start with D2 so a
# seen flag never means a DS1 entry. Each var is set only by the dialogs named below (no scratch use).
DS2_ENTRIES = [
    {'key': 'D2LW1', 'var': 'GF332', 'value': 1, 'section': 'quest',
     # G1280001 (Tyr, region 32; also its handlers S1287AF9/S128BC1E/S128FB08) s219 @718-@721: "the Lord Warrior
     # ... is a kaisharga ... That's why he's in Tyr ... He's going to awaken the tarrasque!"
     'text': 'The Lord Warrior\n\nThe Lord Warrior, supreme commander of the Dragon Warriors of Ur Draxa, is a '
             'kaisharga. He has come to Tyr in defiance of the dragon, and he means to awaken the tarrasque. If he '
             'succeeds, all of Athas will be at his mercy.'},
    {'key': 'D2VA1', 'var': 'GF343', 'value': 1, 'section': 'quest',
     # G1720001 (Matthias, Veiled Alliance headquarters, region 33) s18 @1656: "The Veiled Alliance welcomes you
     # into our fold. I am Matthias Morthen, the leader of the cells here in Tyr."
     'text': 'The Veiled Alliance\n\nThe Veiled Alliance of Tyr has welcomed us into its fold. Matthias Morthen, '
             'the leader of its cells in Tyr, is researching how the Lord Warrior can be stopped.'},
    {'key': 'D2URN1', 'var': 'GF400', 'value': 1, 'section': 'quest',
     # G1720001 s9 @1650 "I have discovered the secret of the Urn of Utatci"; @1687 "take all four of the relics
     # with you"; @1991 names them: the Fire Ruby, the Lyre of the Winds, Promere's Hammer, the Cup of Life
     'text': 'The Urn of Utatci\n\nMatthias has discovered the secret of the Urn of Utatci, in which the essence '
             'of the tarrasque is imprisoned. The Lord Warrior will use it to awaken the beast. We must gather the '
             'four relics of the elements, the Fire Ruby, the Lyre of the Winds, Promere\'s Hammer and the Cup of '
             'Life, and take them into the Lord Warrior\'s crypt to stop the ritual.'},
    # The relics (task ds2-journal-relics-ending) are items (item_records.json rdff 30000-30003 -> DI3000x), so no
    # flag marks one found: the trigger is PartyHasItem. Section main: a step of D2URN1, not a quest of its own.
    {'key': 'D2RUBY', 'trigger': ['PartyHasItem("DI30001")'], 'section': 'main',
     'text': 'The Fire Ruby\n\nWe have found the Fire Ruby, the relic of the sphere of fire and the first of the four '
             'relics Matthias told us of.'},
    {'key': 'D2LYRE', 'trigger': ['PartyHasItem("DI30003")'], 'section': 'main',
     'text': 'The Lyre of the Winds\n\nWe have found the Lyre of the Winds, the relic of the sphere of air.'},
    {'key': 'D2HAMR', 'trigger': ['PartyHasItem("DI30000")'], 'section': 'main',
     # GF216: Wren (G084006F/S084F64F, region 38) identifies Promere's Hammer, but many states set it
     'text': 'Promere\'s Hammer\n\nWe have found Promere\'s Hammer, the relic of the sphere of earth.'},
    {'key': 'D2CUP', 'trigger': ['PartyHasItem("DI30002")'], 'section': 'main',
     'text': 'The Cup of Life\n\nWe have found the Cup of Life, the relic of the sphere of water.'},
    # The Temple of the Cosmos is region 44 (D2RG44): its area script sets DS_AREA to bafbuild.area_value(0x44)
    # on every entry. Aravinda (G1270001 s0 @7553, the pyreen there) sets no GF flag. Her @7583: each of the
    # temple's four statues needs the relic of its sphere.
    {'key': 'D2TMP1', 'var': 'DS_AREA', 'value': 1000 + 0x44, 'section': 'quest',
     'text': 'The Temple of the Cosmos\n\nWe have reached the Temple of the Cosmos, where the Lord Warrior means to '
             'awaken the tarrasque. Aravinda, a dying pyreen, told us to defeat the kaisharga and seal the tarrasque '
             'in the Urn: each of the four statues at the temple\'s center needs the relic of its sphere.'},
    # The Lord Warrior (D1C00003, script name DS3, placed in D2RG44; its death var is SPRITE_IS_DEADDS3) dies in
    # the temple. While he (or 548) is in the area the statues refuse the relics (GPL 124@0x046d).
    {'key': 'D2END1', 'trigger': ['GlobalGT("SPRITE_IS_DEADDS3","GLOBAL",0)', 'Global("DS_AREA","GLOBAL",1068)'],
     'section': 'done', 'solves': ['D2LW1', 'D2VA1'],
     'text': 'The Lord Warrior Destroyed\n\nThe Lord Warrior is destroyed in the Temple of the Cosmos, and the Urn of '
             'Utatci is out of his hands.'},
    # The urn sealed: each relic used on its statue (objects 3093-3096, USEWITH handlers GPL 124@0x02c1) takes the
    # relic and counts gnum[77] (GN077); the fourth (gnum[77] > 3) starts the ending (TN1318, GPL 126@0x026a).
    {'key': 'D2SEAL', 'trigger': ['GlobalGT("GN077","GLOBAL",3)'],
     'section': 'done', 'solves': ['D2URN1', 'D2TMP1'],
     'text': 'The Urn Sealed\n\nWe placed the four relics on the statues of their spheres in the Temple of the '
             'Cosmos, and the tarrasque is sealed in the Urn of Utatci. It will not walk Athas again.'},
    # Side quests (task ds2-journal-side-quests).
    # Sultan's request (GPL 69) and Magnolia's rescue (30/40). Her later investigation
    # has its own acceptance (64, @8635) and two outcomes (@8607/@8651 or @8615).
    # Village talks restore GF100/GF101 from field 25 even outside these events.
    {'key': 'D2MAG1', 'var': 'GN041', 'value': 1, 'section': 'quest',
     'text': "The Sultan's Daughter\n\nMagnolia is missing. The Sultan of the jann has asked us to find "
             "his daughter and bring her home."},
    {'key': 'D2MAG2', 'trigger': ['OR(2)', 'Global("GN041","GLOBAL",10)', 'Global("GN041","GLOBAL",11)'],
     'section': 'done', 'solves': 'D2MAG1',
     'text': "Magnolia Freed\n\nWe freed Magnolia from Ptar."},
    {'key': 'D2ASIM1', 'var': 'GN041', 'value': 21, 'section': 'quest',
     'text': "Asim Drac\n\nMagnolia says Asim Drac is helping the Draxans. We agreed to find proof for "
             "the Sultan. She suggested we wear Draxan clothes and wait for Asim in their camp."},
    {'key': 'D2ASIM2', 'trigger': ['OR(2)', 'Global("GN041","GLOBAL",22)', 'Global("GN041","GLOBAL",30)'],
     'section': 'done', 'solves': 'D2ASIM1',
     'text': "Asim Exposed\n\nMagnolia knows what we have done to stop Asim. We should speak to the Sultan."},
    # Humbleton (region 01): the leader (GPL 50@0x136c) asks the party to find the Pool of Heroism or the lost
    # villagers; accepting sets bit 64 of gnum[42] (GPL 50@0x2117 friends, @0x220d pool; the dying elder, GPL
    # 49@0x0c06 "Save Humbleton", sets it too). Any of the three deeds below also opens the quest, in case the
    # party did one before it was asked. gnum[42] is a bit field, so BitCheck.
    {'key': 'D2HUM1', 'trigger': ['OR(4)', 'BitCheck("GN042","GLOBAL",64)', 'Global("GF136","GLOBAL",1)',
                                  'Global("GF137","GLOBAL",1)', 'Global("GF138","GLOBAL",1)'],
     'section': 'quest',
     'text': 'Humbleton\n\nThe halflings of Humbleton are being hunted down one by one. Their leader asked us to '
             'find the Pool of Heroism, which may lie in the tunnels beneath the jungle, or to bring back their '
             'lost brethren.'},
    # GF136: S241B8D4 (GPL 241, the pool in region 36) "fills the flask with the heady liquid", only writer
    {'key': 'D2HUMP', 'var': 'GF136', 'value': 1, 'section': 'main',
     'text': 'The Pool of Heroism\n\nWe found the Pool of Heroism and filled the special flask with its water.'},
    # GF137: the captives in the tunnels (region 36) get out: GPL 236@0x0b79, each of 97/98/99 as it leaves
    # (S2361F56 "Another halfling escapes the tunnels."), and GPL 244@0x06c0, which sends the rest (95, 94, 186,
    # 97, 98) home to region 01 after gflag 536 (GPL 237@0x0152)
    {'key': 'D2HUMR', 'var': 'GF137', 'value': 1, 'section': 'main',
     'text': 'The Captives in the Tunnels\n\nThe halflings held captive in the tunnels beneath the jungle are '
             'escaping home to Humbleton.'},
    # GF138: GPL 245@0x066a "While you distract the yuan-ti, the halfling prisoners escape!"; only GPL 245/254/256
    {'key': 'D2HUMY', 'var': 'GF138', 'value': 1, 'section': 'main',
     'text': 'The Yuan-ti\'s Prisoners\n\nThe halflings held prisoner by the yuan-ti have escaped.'},
    # GF134: GPL 48@0x0350 (D2RG01.baf), set on entering Humbleton once GF136, GF137 and GF138 are all set
    {'key': 'D2HUM2', 'var': 'GF134', 'value': 1, 'section': 'done', 'solves': 'D2HUM1',
     'text': 'Humbleton Saved\n\nWith the water of the Pool of Heroism and its lost villagers home again, '
             'Humbleton may yet survive.'},
    # The iron mines (Ringing Mountains, GPL 157@0x0afa): the foreman (object 74, GPL 77) takes the party for the
    # troubleshooting team Boric hired from Urik; agreeing to help sets gnum[59] = 1 (GPL 77@0x01fb/@0x17d3, the
    # only writers of 1). GF126: the foreman's greeting when the party comes back from the mind flayers' nest
    # (GPL 291@0x0004/@0x0cca, armed by MAS 57 once gflag 605 is set); GPL 78@0x0195 reads it as "you stop the
    # mind flayers".
    {'key': 'D2MINE1', 'var': 'GN059', 'value': 1, 'section': 'quest',
     'text': 'The Iron Mines\n\nThe foreman of the iron mines took us for the troubleshooting team Boric hired from '
             'Urik. Miners are vanishing in the crawls, and he wants us to find out what is taking them.'},
    {'key': 'D2MINE2', 'var': 'GF126', 'value': 1, 'section': 'done', 'solves': 'D2MINE1',
     'text': 'The Mind Flayers\n\nWhat took the miners was a nest of mind flayers. We stopped them, and the mines '
             'are safe again.'},
]


def seen_var(e):
    return f'JQ{e["key"]}'


def blocks(ctx, entries=ENTRIES):
    """BAF text of the journal blocks for the global script; registers each text in ctx.tra
    (call before strings.tra is written)."""
    by_key = {e['key']: e for e in entries}
    out = [f'// Quest journal: {len(entries)} entries (translate/journal.py)\n']
    for e in entries:
        acts = [f'AddJournalEntry({ctx.string_ref(e["text"])},{SECTIONS[e["section"]]})']
        solves = e.get('solves') or []
        for key in [solves] if isinstance(solves, str) else solves:
            acts.append(f'SetQuestDone({ctx.string_ref(by_key[key]["text"])})')
        acts += [f'SetGlobal("{seen_var(e)}","GLOBAL",1)', 'Continue()']
        trig = e.get('trigger') or [f'Global("{e["var"]}","GLOBAL",{e["value"]})']
        out.append('IF\n' + ''.join(f'  {t}\n' for t in trig) + f'  !Global("{seen_var(e)}","GLOBAL",1)\n'
                   f'THEN\n  RESPONSE #100\n' + ''.join(f'    {a}\n' for a in acts) + 'END\n')
    return '\n'.join(out)
