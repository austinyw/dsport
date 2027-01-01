"""Region objects -> GemRB actors (CRE + animation BAMs + avatars.2da rows).

CRE names go through strings.tra: build() writes the CRE with no name, name_source() turns the names into
<src>/creatures/names.yaml (@ids), and set_names() writes their strrefs into the CREs in Stage B."""
import json, os, re, struct, sys
import numpy as np
sys.path.insert(0, os.path.dirname(__file__))
import creature_spells, difficulty, doors, dscombat, gpl, items, objid, readahead, rules, sight, spells, sprites, paths
from ie import formats as F
from vendor.ds1_parsers import ds2_base_ac, ds2_character, rdff_entries
from translate.actions import mind_script     # the AI script for the DS mind (combat record +0x1E)
from translate.actions import allegiance_ea   # DS2: the record's allegiance -> the CRE's EA
from translate.core import KIND_MARKS, ds2_specific     # CRE SPECIFIC: DS1 copy marks, DS2 factions

ACTOR_TRIGGERS = ('CREATE_TALKTO_TRIGGER', 'CREATE_ATTACK_TRIGGER')
PC_SPACE = 2                # avatars.2da SPACE of the party figures (= the demo's 0xC800)
PC_SPEED = 9                # their moverate.2da speed (build_game.py; = the demo's 0xC800 walk frames)
TOGGLE_ANIM_STEP = 0x8000   # a toggled actor's second animation: its id + this (build_toggled)
ANIM_BASE = 0x7000          # our animation IDs: 0x7000 + n (TYPE 3 or 21 rows appended to avatars.2da)
CREATURE_TYPE = 21          # avatars.2da TYPE of sprites.creature_bam's G1/G2 files (IE_ANI_TWO_FILES_5)


def trigger_ids(gpldata, rid):
    """Object ids registered with talk/attack triggers in the region's MAS script."""
    ids = set()
    if rid not in gpldata.types.get('MAS ', {}):
        return ids
    for ins in gpl.disasm(gpldata, 'MAS ', rid):
        if ins['op'] in ACTOR_TRIGGERS:
            ids.update(int(m) for m in re.findall(r'name\(-(\d+)', ins['args']))
    return ids


def called_talk_ids(gpldata, rid, etab):
    """Ids placed in a region (its ETAB) whose talk handler a GPL that the region's MAS calls registers, not the MAS
    itself (DS2's D2RG3C: Asquire 225, Ludwig 226, 279, 280, GPL 100). Without it a static one is baked into the
    background as scenery, where nobody can talk to it."""
    import gplir
    if rid not in gpldata.types.get('MAS ', {}):
        return set()
    ft = gpl.field_types(gpldata)
    calls = {i.args[1][1] for i in gplir.decode(gpl.chunk(gpldata, 'MAS ', rid), ft)
             if i.name == 'CALL_GLOBAL' and i.args[1][0] == 'num'}
    placed = {abs(e[4]) for e in etab}
    return {i.args[2][1] for ch in sorted(calls) if ch in gpldata.types['GPL ']
            for i in gplir.decode(gpl.chunk(gpldata, 'GPL ', ch), ft)
            if i.name == 'CREATE_TALKTO_TRIGGER' and i.args[2][0] == 'name' and i.args[2][1] in placed}


def instance_name(oid, k):
    """Script name of the k-th placement (1-based) of object `oid` in an area: DS<oid>, DS<oid>_2, ..."""
    return f'DS{oid}' if k == 1 else f'DS{oid}_{k}'


def instance_counts(areas):
    """{oid: most placements of oid in one area} for objects placed more than once."""
    out = {}
    for a in areas:
        c = {}
        for oid, *_ in a.placements:
            c[oid] = c.get(oid, 0) + 1
        for oid, n in c.items():
            if n > 1:
                out[oid] = max(out.get(oid, 0), n)
    return out


# the slot table the game runs with: ours (gemrb/override, the demo's rows plus master's SAVEORDER column), which
# Stage B copies over the demo's; reading it here rather than the GemRB install keeps Stage A install-independent
SLOTTYPE = os.path.join(paths.SRC, 'override', 'slottype.2da')


def backpack_words(path=None):
    """Slot-table word indexes of the backpack slots: CRE word i is the slot of slottype.2da row i + 1 (the fist,
    row 0, is not saved; CREImporter::ReadInventory), and backpack rows have SLOTTYPE -1."""
    path = path or SLOTTYPE
    rows = [ln.split() for ln in open(path, encoding='utf-8').read().splitlines()[3:] if ln.strip()]
    return [i - 1 for i, r in enumerate(rows) if i > 0 and len(r) > 1 and r[1] == '-1']


def slot_words_by_type(path=None):
    """{SLOTTYPE bit: [CRE slot words]} for the equipment rows of slottype.2da (word i = row i + 1, as above)."""
    path = path or SLOTTYPE
    rows = [ln.split() for ln in open(path, encoding='utf-8').read().splitlines()[3:] if ln.strip()]
    out = {}
    for i, r in enumerate(rows):
        if i > 0 and len(r) > 1 and int(r[1]) > 0:
            for bit in (1, 2, 4, 8, 16, 32, 64, 128, 256, 512, 1024):
                if int(r[1]) & bit and not (bit == 256 and int(r[1]) & 4):   # the shield row also takes weapons
                    out.setdefault(bit, []).append(i - 1)
    return out


# A worn item's IT1R placement (+9) -> SLOTTYPE bit. The worn item goes by its placement, not its slot number:
# the one worn item in the shipped data (Arant's Grey's Scale, legs) sits in slot 0. Legs (10) have no IE slot: a
# worn leg piece stays in the pack and its armour class goes into the creature's base AC instead. Hand weapons
# (5) are handled by the re-equip rule; a shield (equip bit 4) is worn in the shield slot.
PLACEMENT_SLOT = {1: 2, 2: 64, 3: 8, 4: 128, 6: 1, 7: 32, 8: 1024, 9: 16, 11: 512, 12: 256}


# DS2: a dead mind flayer (race 16) leaves the body 5152 with all it carried (GPL 80@0x00bf in region 38, GPL 93@0x0544 in
# region 3A), and that body holds flayer ichor of its own (3139, translate.actions.CONTENTS). GemRB lays a dead creature's
# items down itself, so the ichor is among them. The ids are those a script brings into play; not 528, whose fight
# (gnum[70] = 11) leaves no such bodies.
BODY_ITEMS = dict.fromkeys((55, 416, 439, 527, 531, 533, 534, 537, 538, 542, 544), (3139,))


def carried_items(builder, oid):
    """What a creature's RDFF carries, as DSUN.EXE uses it. Returns (worn, pack, ac_off): worn [(DI<rdff> resref,
    charges, CRE slot word)], pack [(resref, charges)] in DS order, the AC that worn pieces without an IE slot
    take off, and the proficiency stats of the weapons carried ([wielded or None, others...]). Worn items (slot < 14) stay worn; the AI's re-equip (turn flag 0x40, set at every round start,
    612E:0252) puts the best melee weapon it carries in its hand (slot 3), so that one is worn in weapon word 9.
    The same re-equip (6466:0854) puts a missile weapon in slot 2 and ammo in slot 1, and the AI shoots with them when
    no enemy is in reach (612E:11A7): the best one that can fire is worn in LAUNCHER_WORD or THROWN_WORD, its ammo in
    QUIVER_WORDS, for DSCOMBAT to equip (creatures-use-missile-weapons)."""
    entries = []
    for it in builder.monsters.get(oid, {}).get('carried', []):
        rid = it['rdff_id']
        if rid not in builder.items:
            continue
        rec = builder.item_recs.get(rid, {})
        bt = builder.types[rec['item_index']] if 0 <= rec.get('item_index', -1) < len(builder.types) else None
        entries.append([items.itm_name(rid), items.made_count(builder.types, rec), it.get('slot', 255), bt, rec])
    melee = [e for e in entries if e[3] is not None and items.is_melee(e[3])]
    best = max(melee, key=lambda e: items.melee_score(e[3], e[4])) if melee else None
    # proficiency stats of the weapons carried, the wielded one first (None if it has none), then in DS order
    stat = lambda e: items.PROF_STAT.get(items.item_type(e[3], e[4].get('name') or e[4].get('base_name') or ''))
    profs = [stat(best) if best else None]
    for e in entries:
        if e[3] is not None and e[3].is_weapon and stat(e) and stat(e) not in profs:
            profs.append(stat(e))
    # the ammo by launcher number; a launcher without any never shoots
    ammo = [(items.launcher_of(items.item_type(e[3], e[4].get('name') or e[4].get('base_name') or '')), e)
            for e in entries if e[3] is not None and e[3].placement == 11]
    fires = lambda e: [a for n, a in ammo if n == items.launcher_of(
        items.item_type(e[3], e[4].get('name') or e[4].get('base_name') or ''))]
    missiles = [e for e in entries if e[3] is not None and items.is_missile(e[3])
                and (not items.uses_ammo(e[3]) or fires(e))]
    shot = max(missiles, key=lambda e: items.missile_score(e[3], e[4])) if missiles else None
    ready = []                                               # [(entry, slot word)]
    if shot and items.uses_ammo(shot[3]):
        # one stack: all it has of its best ammo
        first = max(fires(shot), key=lambda e: e[4].get('bonus', 0))
        same = [e for e in entries if e[0] == first[0]]
        entries = [e for e in entries if e is first or e[0] != first[0]]
        first[1] = sum(e[1] for e in same)
        ready = [(shot, items.LAUNCHER_WORD), (first, items.QUIVER_WORDS[0])]
    elif shot:
        ready = [(shot, items.THROWN_WORD)]
    worn, pack, ac_off, used = [], [], 0, {w for _e, w in ready} | ({items.WEAPON_WORD} if best else set())
    for e in entries:
        res, n, slot, bt, rec = e
        word = None
        if e is best:
            word = items.WEAPON_WORD
        elif any(e is r for r, _w in ready):
            word = next(w for r, w in ready if r is e)
        elif slot < 14 and bt is not None and not items.is_melee(bt):   # an old hand weapon goes back to the pack
            bit = 4 if bt.equip & 0x04 else PLACEMENT_SLOT.get(bt.placement)
            word = next((w for w in builder.slot_types.get(bit, []) if w not in used), None)
            if word is None:
                ac_off += items.armour_ac(bt, rec)
        if word is not None:
            used.add(word)
            worn.append((res, n, word))
        else:
            pack.append((res, n))
    if getattr(builder.g, 'ds2', False):
        pack += [(items.itm_name(i), 0) for i in BODY_ITEMS.get(oid, ()) if i in builder.items]
    return worn, pack, ac_off, profs


# DS class id (monster records) -> rules.PROF_SLOTS key: defilers count as preservers, templars as clerics
DS_PROF_CLASS = {**{i: 'cleric' for i in (1, 2, 3, 4)}, **{i: 'druid' for i in (5, 6, 7, 8)}, 9: 'fighter',
                 10: 'fighter', 11: 'preserver', 12: 'psionicist', **{i: 'ranger' for i in (13, 14, 15, 16)},
                 17: 'thief', 18: 'preserver', 19: 'cleric'}


def monster_stars(classes, profs):
    """Stars per proficiency stat for a monster with DS classes [(class id, level)] carrying weapons of `profs`
    ([wielded or None, others...]). The 2e/BG2 rules of the PCs (rules.PROF_SLOTS, as profs.2da and profsmax.2da give them):
    the initial slots give 1 star per weapon while they last, then the wielded weapon up to 2 stars (profsmax at
    level 1); each later slot (level // rate) adds a star to it up to the class cap. Best initial slots, later slots
    and cap over the classes. A weapon left without a slot gets 0 (-4 when used).
    Classless monsters get 1 star per weapon. DSUN.EXE itself has no proficiencies."""
    keys = [(DS_PROF_CLASS[c], lv) for c, lv in classes or [] if c in DS_PROF_CLASS]
    if not keys:
        return {st: 1 for st in profs if st}
    slots = max(rules.PROF_SLOTS[k][0] for k, _lv in keys)
    later = max(lv // rules.PROF_SLOTS[k][1] for k, lv in keys)
    cap = max(rules.PROF_SLOTS[k][2] for k, _lv in keys)
    stars = {}
    for st in profs:
        if st and slots:
            stars[st], slots = 1, slots - 1
    w = profs[0]
    if w in stars:
        stars[w] += min(slots, min(2, cap) - 1)
        stars[w] = min(cap, stars[w] + later)
    if any(c == 10 for c, _lv in classes):           # gladiators: proficient with every weapon (rules.GLAD_ABILITIES)
        stars.update({st: 1 for st in profs if st and not stars.get(st)})
    return stars


# Backstab immunity (2e PHB p87-88: the victim must be generally humanoid and have a definable back), per
# .okf/reference/2e-dark-sun/monster-defenses.md "DS1 creatures" / "DS2 creatures" (Backstab column "no").
# DS1: by creature type (combat record +0x16, special_atk), plus the type-0/31 kinds by name.
BACKSTAB_IMMUNE_DS1_TYPES = {
    1, 5,                # dark spiders, spider mage, the -tunk! spiders
    4, 6, 9, 12, 14,     # bulette, dune reaper, fire eel, rampager, sand howler
    7, 8, 32, 33,        # elementals
    11,                  # mastyrials
    13, 15,              # shadows
    21, 22, 23,          # animated statue, slimes, psurlons
    26, 27,              # wyvern, xorn
}
BACKSTAB_IMMUNE_DS1_NAMES = {'Dust Devil', 'Insect Swarm', 'Otyugh', 'Silt Horror', 'Screamer Beetle',
                             "Evard's Tentacle"}
# DS2: by name (the special-defense codes mix kinds: code 5 is the tarrasques, Traxiss and a giant snake)
BACKSTAB_IMMUNE_DS2_NAMES = {
    'Air Elemental', 'Earth Elemental', 'Fire Elemental', 'Water Elemental',
    'Gr. Fire Elem', 'Grt Air Elem', 'Grt Earth Elem', 'Grt Fire Elem', 'Grtr Water Elem',
    'Air Drake', 'Earth Drake', 'Fire Drake', 'Obsidian Golem', 'Magma Golem', 'Tarrasque', "Bit o'Tarrasque",
    'Shambling Mound', 'Aurumvorax', 'Giant Skeleton', 'SkeletonWarrior', 'Lord Warrior',
    'Revenant', 'Shadow', 'Soulshard', 'Int. Devourer', 'Int.Devourer', 'Umber Hulk', 'Giant Snake',
    'Great Feyr', 'Greater Feyr', 'Beasthead Giant',   # a giant: only from a height (PHB p88), never in the port
    'Dust devil', 'Sundew', 'Psurlon',
}


def backstab_immune(m, ds2):
    """True when the monster record `m` takes no backstab (opcode 0x124) by the tables above."""
    if not m:
        return False
    name = (m.get('name') or '').rstrip('\x04').strip()
    if ds2:
        return name in BACKSTAB_IMMUNE_DS2_NAMES
    return m.get('special_atk') in BACKSTAB_IMMUNE_DS1_TYPES or name in BACKSTAB_IMMUNE_DS1_NAMES


# DS1 creature defenses by type (combat +0x16, special_atk): DSUN.EXE's resistance rows (3E45:00A8 -> 3E45:00D2) and
# ability masks (3E45:0000), as decoded in yuan-ti CreatureRules.cs. A row's "physical 0 %, magic/+N 100 %" is
# "+1 weapon to hit" (opcode 0x78, P1 0); "physical and +1 at 0 %" is "+2" (P1 1). Negative-energy entries
# (types 2, 10, 12, 15, 23) have no GemRB mechanism; their psionic entries do (PSI_IMMUNE_DS1_TYPES). Fire
# elementals: DS1's rows for 32 and 33 are the wrong way round (lesser needs +2, greater +1); fixed as yuan-ti's FireElementalResistances: 32 +2, 33 +1, both fire-immune.
# .okf/reference/2e-dark-sun/monster-defenses.md "DS1 creatures".
_PHYS_50 = {F.RES_SLASH: 50, F.RES_CRUSH: 50, F.RES_PIERCE: 50, F.RES_MISSILE: 50}
_FIRE = {F.RES_FIRE: 100, F.RES_MFIRE: 100}
_COLD = {F.RES_COLD: 100, F.RES_MCOLD: 100}
DS1_TYPE_DEFENSES = {   # type: (highest enchantment it ignores or None, resist bytes, immune to poison)
    3: (0, {}, False),                    # babau
    5: (None, {}, True),                  # spiders
    7: (1, {}, False),                    # air/earth/water elementals
    8: (0, {}, False),                    # lesser elementals
    11: (None, {F.RES_CRUSH: 100}, False),            # mastyrials
    12: (None, _PHYS_50, False),          # rampager: unmagical blows half (a magic weapon full in DS1: not expressible)
    13: (0, {}, False),                   # shadows
    15: (0, {}, True),                    # shadow
    17: (0, {}, False), 18: (0, {}, False),           # blue slaad, 18
    19: (None, {F.RES_FIRE: 50, F.RES_MFIRE: 50}, False),   # ssurrans, tribesmen
    21: (None, {**_FIRE, **_COLD}, False),            # animated statue
    22: (None, {**_FIRE, F.RES_ACID: 100, F.RES_CRUSH: 100, F.RES_PIERCE: 100, F.RES_MISSILE: 100}, False),  # slimes
    23: (0, {}, True),                    # psurlons
    25: (1, {}, False),                   # vrock
    27: (None, {**_FIRE, **_COLD, F.RES_ELEC: 50}, False),  # xorn
    32: (1, _FIRE, False),                # fire elemental (fixed, see above)
    33: (0, _FIRE, False),                # lesser fire elemental (fixed)
    35: (1, {}, False), 36: (0, {}, False), 37: (1, {}, False), 38: (0, {}, False),
}
DS1_TYPE_BITS = [   # ability mask per type (3E45:0000); bit 5 no charm/hold, 9 can't be Stuck, 17 regenerates
    [], [5, 7, 17], [], [10, 22, 24], [0], [7, 13, 28], [0], [11], [10], [0, 20, 28],
    [5, 19, 28], [14, 17], [0, 16, 29], [3, 5, 9, 10], [18], [2, 5, 9, 10], [17, 21, 28], [10, 25, 28],
    [10, 26, 27, 28, 29], [], [19], [28, 31], [4, 12, 28], [5, 7, 10], [5, 7], [1, 11, 28], [1, 15],
    [0, 9, 28], [10, 27, 28, 29], [28], [6], [7], [1, 11], [1, 10], [5, 11, 17, 24, 27, 28],
    [1, 11], [1, 10], [0, 9, 11], [0, 9, 10], [5, 23], [5], [],
]
OP_CHARM, OP_HOLD, OP_HOLD2, OP_SLEEP, OP_FEAR, OP_POISON, OP_STUCK, OP_DRAIN = 5, 109, 175, 39, 24, 25, 176, 216
# Psionic immunity (task monster-psionic-immunity): DS1 types whose resistance row has a psionic entry and DS2 codes
# whose immunity word has the psionic element bit 0x400 (2 giant skeleton, 3 magma golem, 11 obsidian golem /
# devourer, 17 none in the data). GemRB has no psionic element: 0xCD Protection:SecondaryType blocks every SPL of the
# port's psionic sectype (spells.PSI_SECTYPE) cast by someone else. The rampager (12) resists 50 % in DS1; a
# protection is all or nothing, so it is immune as in the 2e book ("immune to psionics", MC p85).
PSI_IMMUNE_DS1_TYPES = {2, 10, 12, 15, 23}
PSI_IMMUNE_DS2_CODES = {2, 3, 11, 17}
# The tarrasques are psionic-immune in the 2e book only ("immune to ... all psionics", MM p1907); DS2.EXE's code 5
# word has no psionic bit and also covers Traxiss and the Giant Snake, so by name (monster-psionic-immunity-books,
# the user's call, 2026-12-11). MC p46 gives the Beasthead Giant a save vs spells against each psionic attack.
# GemRB lacks that per-attack protection, so use full immunity (user decision 2026-12-24).
PSI_IMMUNE_DS2_NAMES = {'Tarrasque', "Bit o'Tarrasque", 'Beasthead Giant'}
_PSI_IMMUNE_FX = F.eff_v1(F.FX_PROT_SECTYPE, 0, creature_spells.spells.PSI_SECTYPE)
# DS2: a scripted missile's area takes creatures only (DSUN.EXE ovr4+0x39e2: kind 2), so an object's actor (the rubble
# GPL 89 lays where its Fireball struck) and the port's own helpers are immune to it (ds2-missile-harm)
MISSILE_IMMUNE_FX = F.eff_v1(F.FX_PROT_SECTYPE, 0, creature_spells.spells.MISSILE_SECTYPE)


def missile_immune(ds2):
    """the effects of an actor that no scripted missile hits: DS2 has them, DS1 has no such missile."""
    return [MISSILE_IMMUNE_FX] if ds2 else []
UNDEAD_RACE = 9     # DS1 race 9 (80F5:3280): immune to mind effects, negative energy and poison


def ds1_defenses(m):
    """(CRE resist bytes, EFF v1 blocks) for DS1 monster record `m` from the tables above and its magic resistance."""
    if not m:
        return {}, []
    t = m.get('special_atk') or 0
    plus, resists, poison = DS1_TYPE_DEFENSES.get(t, (None, {}, False))
    resists = dict(resists)
    if m.get('magic_resist'):
        resists[F.RES_MAGIC] = m['magic_resist']
    bits = DS1_TYPE_BITS[t] if 0 <= t < len(DS1_TYPE_BITS) else []
    undead = m.get('race') == UNDEAD_RACE
    ops = set()
    if 5 in bits or undead:
        ops |= {OP_CHARM, OP_HOLD, OP_HOLD2}
    if undead:
        ops |= {OP_SLEEP, OP_FEAR, OP_DRAIN}
    if poison or undead:
        ops.add(OP_POISON)
    if 9 in bits:
        ops.add(OP_STUCK)
    fx = [F.eff_v1(F.FX_PROT_OPCODE, 0, op) for op in sorted(ops)]
    if plus is not None:
        fx.append(F.eff_v1(F.FX_PROT_WEAPONS, plus, 0))
    if 17 in bits:
        fx.append(F.eff_v1(F.FX_REGENERATE, 2, 3))    # 1 hp every 2 s = 3 a round (8053:0163)
    if t in PSI_IMMUNE_DS1_TYPES:
        fx.append(_PSI_IMMUNE_FX)
    return resists, fx


# DS2 creature defenses by special-defense code (combat +0xF, special_def): DS2.EXE's immunity word I and halving word
# H (ovr28+0x1C52, DS:0x2588 / DS:0x25AC) as decoded in .okf/reference/2e-dark-sun/monster-defenses.md "DS2 codes in
# DS2.EXE". Physical bits of I protect only with plus bits (9: +1 to hit, 10 and 12: +2, 16: +3; opcode 0x78 P1 =
# the highest enchantment it ignores); H halves. Negative, death and "magic" element bits have no GemRB mechanism;
# psionic: PSI_IMMUNE_DS2_CODES. Fire/cold also set magic fire/cold, piercing also missile (as ds1_defenses).
_HALF_FIRE = {F.RES_FIRE: 50, F.RES_MFIRE: 50}
DS2_CODE_DEFENSES = {   # code: (highest enchantment it ignores or None, resist bytes, immune to poison)
    1: (None, {**_HALF_FIRE, F.RES_CRUSH: 50}, True),                                  # aurumvorax
    2: (None, {**_FIRE, **_COLD, F.RES_ACID: 100, F.RES_ELEC: 100, F.RES_SLASH: 50}, True),  # giant skeleton
    3: (None, {**_FIRE, **_COLD, F.RES_ELEC: 50}, True),                               # magma golem
    4: (None, {**_FIRE, F.RES_SLASH: 50, F.RES_PIERCE: 50, F.RES_MISSILE: 50}, False),  # shambling mound
    5: (None, _FIRE, False),                                                           # tarrasques, Traxiss, snake
    6: (None, {**_HALF_FIRE, F.RES_COLD: 50, F.RES_MCOLD: 50, F.RES_ELEC: 50}, False),  # kartang
    7: (None, _COLD, True),                                                            # skeleton warrior
    9: (0, {}, False),                                                                 # lesser elementals
    10: (1, {}, False),                                                                # greater elementals
    11: (None, {}, True),                                                              # obsidian golem, devourer
    12: (1, _FIRE, False),                                                             # int.devourer, scout
    13: (None, {**_COLD, F.RES_ELEC: 100}, True),                                      # lord warrior
    15: (None, _FIRE, False),                                                          # fire drake
    16: (2, {**_FIRE, **_COLD, F.RES_ELEC: 100, F.RES_ACID: 100}, True),               # rybochka
}
DS2_UNDEAD_RACE = 9   # 2e undead (MM skeleton/zombie): immune to sleep, charm, hold; the DS1 race-9 list


def ds2_defenses(m):
    """(CRE resist bytes, EFF v1 blocks) for DS2 monster record `m` from DS2_CODE_DEFENSES and its magic resistance."""
    if not m:
        return {}, []
    code = m.get('special_def') or 0
    plus, resists, poison = DS2_CODE_DEFENSES.get(code, (None, {}, False))
    resists = dict(resists)
    if m.get('magic_resist'):
        resists[F.RES_MAGIC] = m['magic_resist']
    undead = m.get('race') == DS2_UNDEAD_RACE
    ops = {OP_CHARM, OP_HOLD, OP_HOLD2, OP_SLEEP, OP_FEAR, OP_DRAIN} if undead else set()
    if poison or undead:
        ops.add(OP_POISON)
    fx = [F.eff_v1(F.FX_PROT_OPCODE, 0, op) for op in sorted(ops)]
    if plus is not None:
        fx.append(F.eff_v1(F.FX_PROT_WEAPONS, plus, 0))
    if code in PSI_IMMUNE_DS2_CODES or (m.get('name') or '').rstrip('\x04').strip() in PSI_IMMUNE_DS2_NAMES:
        fx.append(_PSI_IMMUNE_FX)
    return resists, fx


def mons_powers(m):
    """CRE innate list for make_cre: a DS2 monster's mode-0 power (spells.MONS_OWN by special-attack code, combat
    +0xE), one memorised copy that DSCOMBAT's DS2 power block casts once (task ds2-monster-attack-powers)."""
    pid = spells.MONS_OWN.get(m.get('special_atk') or 0) if m else None
    return [(spells.mons_resref(pid), 2, 0, 1)] if pid else []


def on_hit_effects(m):
    """(tag, names, packed effects) for the natural weapon of a DS2 monster whose special-attack code has on-hit
    powers (spells.MONS_ON_HIT), or None. DS2 picks the power by attack index (the first: mode 1, the last:
    mode 2, the others: mode 3); the port's one natural weapon gives each power the share of attacks of its
    indices (their halves), as a probability range of each hit."""
    code = (m or {}).get('special_atk') or 0
    modes = spells.MONS_ON_HIT.get(code)
    atk = [a for a in (m or {}).get('natural_attacks') or [] if a['halves'] and a['dice'] and a['sides']]
    if not modes or not atk:
        return None
    total = sum(a['halves'] for a in atk)
    share = {}
    for i, a in enumerate(atk):
        pid = modes.get(1 if i == 0 else 2 if i == len(atk) - 1 else 3)
        if pid:
            share[pid] = share.get(pid, 0) + a['halves']
    fx, names, lo = [], [], 0
    for pid, h in share.items():
        hi = lo + round(100 * h / total) - 1
        name, _kind, level, *_r, effects = spells.MONS[pid]
        names.append(name)
        fx += [spells.feature(dict(e, prob=(min(hi, 99), lo)), level) for e in effects(1)]
        lo = hi + 1
    return '0123456789ABCDEFGHIJK'[code], names, fx


GEN_HUMANOID, GEN_UNDEAD, GEN_MONSTER = 1, 4, 255   # GemRB general.ids HUMANOID / UNDEAD / MONSTER (CRE 0x271,
# effect match type 3)
# a "person" for Charm Person and Hold Person: Dark Sun boxed set (tsr02400, PDF p92 Charm Person, p97 Hold Person)
# "all PC races except thri-kreen" (plus belgoi, aarakocra, anakore, gith: none in DS1), the DS PC race codes 1-7
# (human .. mul; 8 thri-kreen). DS1's own filter 80F5:1CF7 takes the same races.
PERSON_RACES = range(1, 8)
# DS1 race-12 ("other") records that are people by their dialogue (task ds1-race12-persons): DS1 draws them all with
# the magera body (BMP 48, 809, 815), but the Blind One "was made a slave" and had his tongue cut out (strings @1849),
# the slaves and workers are "he" and mute like him (G2160001), the Slave Leaders are the defiler Balkazar's overseers
# (G2150001, region 0E), the wagon guards are the pilgrims' "men" the magera killed (@1158). DS1's own filter keeps
# race 12 out of Hold Person; the book rule takes them. Not people: Magera 71/146/252, the Drummers 322-325 ("the
# brutes", the drummer is "it") and Guard 248 (region 02, beside the drummers and their captive, @163), the ssurran
# lizard men (Ssurran, Tribesman, Laussa, Ssovan, Shaman Follower: MC2 p104), First Folk/Outcast/Undermt Folk, Styr.
PERSON_OIDS = frozenset({12, 140,                                  # Blind One
                         67, 68, 80, 129, 130, 138, 139, 141, 69,  # Slave, Slave Leaders
                         137, 251, 94})                            # Worker, Wagon Guard
# DS1 race-1 records that are not people (task ds1-rogue-shaman-ssurran): the Rogue Shaman 77 is "the shaman of the
# Tribe of the Chipped Fang" (@2060), placed among his ten ssurran Shaman Followers 133 in region 0F, guarding the
# ruins whose treasure the oasis druid places with "the tribe of ssurrans" in the painted badlands (@3724). DS1 draws
# him with the ssurran figure (BMP 280) and gives him the ssurran creature type 19: a ssurran (MC2 p104), not a person.
NON_PERSON_OIDS = frozenset({77})                                  # Rogue Shaman
# DS2 race-0 and race-12 records that are people by figure and dialogue (task ds2-race12-persons; table there). Not
# people: every race-12 "Guard", "Farmer", "Speaker" and named NPC of the fire temple (creature type 15) is a verini,
# "a race of intelligent amphibians" (strings @386), the race-0 villagers (Kiril, Davin, Gilad, Velden, Danya, Helmine)
# and Melantha are silt giants (@7827, @8135), the race-0 guards, Alhena, Masina, Jerrid and Asim Drac are jann, Aravinda
# is a pyreen (@8271), Ptar a beasthead giant, Garzak a psurlon, the Lord Warrior a kaisharga.
DS2_PERSON_OIDS = frozenset({167, 170,                             # VA Member (Veiled Alliance; race-1 figures)
                             309,                                  # Female Hlfgnt (half-giant)
                             456})                                 # Scout (halfling, @2673)
# DS2 race 1-7 records that are not people (task ds2-race1-7-non-persons): Magnolia 4 (race 6) is a jann, "daughter of
# the Sultan of all the jann" (@1554); Bit o'Tarrasque 14 (race 1, own tiny figure 1736) is one of "the pieces of the
# tarrasque" drawn to the urn (@12086); the Zombies 479-481 (races 1, 6, 7) are undead by name. The Zombies stay
# GENERAL MONSTER, not UNDEAD: DS2 gives them human figures and stats, none of race 9's immunities, and they live only
# inside one response of the region-01 dialogue S03054E0 (created and destroyed there), so nothing marks them undead.
# Still people: Dream 498 (citizen figure, "busy mumbling gibberish to himself", @2373); Brainsniffer 499 is unplaced.
DS2_NON_PERSON_OIDS = frozenset({4,                                # Magnolia (jann)
                                 14,                               # Bit o'Tarrasque
                                 479, 480, 481})                   # Zombie


def cre_general(m, ds2=False):
    """CRE GENERAL byte for monster record `m`: UNDEAD for race 9 (DS1 `IsUndead`, yuan-ti Combatant.cs), so DS1's
    Hold Undead (spells.py, opcode 185 matching GENERAL 4) takes only them; HUMANOID for a person (PERSON_RACES, and
    DS1's PERSON_OIDS, less DS1's NON_PERSON_OIDS; DS2's DS2_PERSON_OIDS less DS2_NON_PERSON_OIDS), so Hold Person (opcode 185 matching GENERAL 1) takes only them; no record: None keeps the
    template's (rabbit.cre: 0). Any other monster is MONSTER, not 0: GemRB's opcode 100 Protection:Creature takes a source
    stat of 0 as matching any value (EffectQueue::HasOpcodeWithParamPair), so with GENERAL 0 every animal and monster
    would lose sight of a creature under Invisibility to Undead (GENERAL 4; ds1-level1-priest-spell-effects)."""
    race = m.get('race') if m else None
    if race == UNDEAD_RACE:
        return GEN_UNDEAD
    oid = m.get('rdff_id') if m else None
    if ds2:
        person = (race in PERSON_RACES and oid not in DS2_NON_PERSON_OIDS) or (race in (0, 12) and oid in DS2_PERSON_OIDS)
    else:
        person = (race in PERSON_RACES and oid not in NON_PERSON_OIDS) or (race == 12 and oid in PERSON_OIDS)
    return GEN_HUMANOID if person else GEN_MONSTER if m else None


def ds_ac(ac):
    """The combat record's AC is a signed byte; records dumped before the ds1_parsers fix (combat-pacing) read it
    unsigned, so AC -4 came out as 252 and GemRB's attackers hit the creature every time."""
    return ac - 256 if ac > 127 else ac


def ds_alignment(a):
    """DS alignment 1-9 (LG LN LE NG N NE CG CN CE; 3, 6, 9 evil) -> alignmen.ids value (0x11 ... 0x33); 0: none."""
    if not a or not 1 <= a <= 9:
        return 0
    return ((a - 1) // 3 + 1) << 4 | ((a - 1) % 3 + 1)


# DS2 objects drawn with another's anchor, as their own is (0, 0), an item's: the tapestry 1923 takes the place of 1924
# on the wall (GPL 163@0x034d, both 64x64) and would lie on the floor below it (task ds2-switch-3312-transform)
ANCHOR_OF = {1923: 1924}
# DS1 creatures that a script creates but the game's data lacks, so the original could never show them:
# object -> (name, party figure it is drawn as, object whose character record it borrows). Alhena, who thanks the
# party at the elven caravan's fire after the victory, has no OJFF and no record: she gets the human woman's party
# figure and the record of the caravan's human Visitor (ds1-alhena-campfire-on-foot).
STAND_INS = {212: ('Alhena', rules.pc_figure(1, True), 206)}
# DS2 creatures whose record is hostile (7) but that stand calm until a script starts the fight (task
# ds2-yuanti-brawl-turns-temple-hostile). DS runs the AI in combat mode only, so a placed 7 alone attacks nobody;
# here an ENEMY attacks on sight, and a sight handler does not run on one (bafbuild.dispatch_guard). They start
# NEUTRAL; the handler's SET_ALLEGIANCE (AL<oid>) makes them ENEMY. Their SPECIFIC keeps the record's faction.
# 467, the yuan-ti temple's guard: GPL 251@0x0060 gives it the sight handler 245@0x0322 ("Go forward. Speak to the
# great Tantris." or "Intruders!", allegiance 7, FIGHT), MAS 55 the attack handler 246@0x081e (allegiance 7).
# The others (task ds2-placed-hostiles-with-sight-scene; the creatures looked at and left out are listed there):
# 404, umber hulks of D2RG39: 265@0x0214 sends them back to their hole at (43, 44), where they dig themselves away.
# 405, umber hulks of the mine: 265@0x0380, one near a hole 5179 digs himself away there, the others HUNT
#   (actions.CALM_HUNTS makes those ENEMY: the script counts on the record's 7).
# 436, Solurnis: 252@0x0001 and @0x0e3d are his talk; he only comes by CLONE, with no allegiance given.
# 523, shambling mounds of D2RG44: 123@0x0033 also wakes the skeletons and elementals around the party.
# 525, the devourer at the flayers' game: 94@0x07bb "You disssturb our game?!" turns the table hostile, him too.
DS2_CALM = {404, 405, 436, 467, 523, 525}


def door_host_spots(area):
    """{oid: (x, y)}: where the actors of a door's leaves stand (door-object-attack-dropped). A closed door's cells block
    sight, the cell under the actor too, so GemRB's Attack never got there (AttackCore tests IsVisibleLOS up to the
    target's own spot). So the actors stand on the floor beside the door: the first leaf's south or east of it, the
    second leaf's (same handlers) on the other side, so it can be attacked from both. A leaf keeps its own spot when that
    side has no open floor within 3 cells of the door."""
    placed = {oid: (x, y) for oid, x, y, _m in area.placements}
    shut = {c for _w, grp, _t in area.door_groups for d in grp for c in d.cells}
    gmap, x0, y0, x1, y1 = area.region.gmap, *area.crop
    floor = lambda c: (c not in shut and x0 <= c[0] * 16 < x1 and y0 <= c[1] * 16 < y1
                       and not gmap[c[1] * doors.W + c[0]] & 0xC0)     # neither wall nor sight blocker (search map 1)
    out = {}
    for _wed, grp, _tiles in area.door_groups:
        cells = [c for d in grp for c in d.cells]
        if not cells or grp[0].scenery:
            continue
        south = grp[0].size < 10                                 # a door along x: its sides are south and north
        for d, side in zip(grp, (1, -1)):
            if d.oid not in placed:
                continue
            mid = d.cells[len(d.cells) // 2] if d.cells else cells[0]
            near = [(k, abs(cx - mid[0]) + abs(cy - mid[1]), spot) for cx, cy in cells for k in (1, 2, 3)
                    for spot in [(cx, cy + side * k) if south else (cx + side * k, cy)] if floor(spot)]
            if near:
                cx, cy = min(near)[2]
                out[d.oid] = area.proj.to_px(cx * 16 + 8, cy * 16 + 8)
    return out


def door_hosts(areas, subs, bino):
    """Write d_hosts.2da: per area the doors whose leaves are actors, their boxes open and closed (area px) and the leaves'
    ids. GUIScripts/darksun/DSDoorAttack.py turns an attack click on the door's picture into one on a leaf's actor (task
    door-picture-attack-click). areas: {region: area}; subs: the areas cut out of them -> count of doors."""
    box = lambda poly: [f(p[i] for p in poly) for f in (min, max) for i in (0, 1)]
    rows = []
    for a, region in [(a, a) for a in areas.values()] + [(s, areas[int(s.name[2:4], 16)]) for s in subs]:
        placed = {oid for oid, _x, _y, _m in region.placements}
        leaves = {name: [d.oid for d in grp if d.oid in placed] for name, grp, _t in region.door_groups if not grp[0].scenery}
        rows += [[a.name, d['name'], *box(d['open']), *box(d['closed']), '.'.join(map(str, leaves[d['wed']]))]
                 for d in a.doors if leaves.get(d['wed'])]
    with open(os.path.join(bino, 'd_hosts.2da'), 'w', encoding='ascii', newline='\n') as f:
        f.write('2DA V1.0\n0\n    AREA DOOR OX0 OY0 OX1 OY1 CX0 CY0 CX1 CY1 LEAVES\n'
                + ''.join(f'{i} {" ".join(map(str, r))}\n' for i, r in enumerate(rows)))
    return len(rows)


class ActorBuilder:
    def __init__(self, game, records_dir, out_dir, strref, avatars_rows, ea_from_records=False):
        """ea_from_records: the CRE takes its EA from the record's allegiance (DS2: a creature's side is its
        allegiance alone and many placed hostiles have no script that sets it); DS1 builds every CRE NEUTRAL
        and its scripts' SET_ALLEGIANCE give the sides."""
        self.g, self.out = game, out_dir
        self.ea_from_records = ea_from_records
        self.strref = strref                         # text -> TLK strref (natural-attack ITMs)
        self.cre_names = {}                          # cre resref -> name text (see name_source)
        self.avatars = avatars_rows                  # list of 2DA row strings, appended to
        self.names = {}
        recs = items.load_records(os.path.join(records_dir, 'item_records.json'), game)
        for m in recs:
            if m.get('name'):
                self.names[m['rdff']] = m['name']
        self.item_recs = {r['rdff']: r for r in recs}
        self.types = items.base_types(game)
        self.items = items.converted_ids(self.types, recs)     # rdff ids that become DI<rdff>.ITM
        self.backpack = backpack_words()
        self.slot_types = slot_words_by_type()
        self.monsters = {m['rdff_id']: m for m in json.load(open(os.path.join(records_dir, 'monsters.json'), encoding='utf-8'))}
        if getattr(game, 'ds2', False):
            # Older DS2 extracts omit base_ac. Read the same field as a fresh dump.
            for i, m in self.monsters.items():
                if 'base_ac' not in m:
                    m['base_ac'] = ds2_base_ac(ds2_character(game.objex.get('RDFF', i)))
        for i, cls in creature_spells.port_classes(getattr(game, 'ds2', False)).items():   # port decision: classes DS2 lacks
            if i in self.monsters:
                self.monsters[i] = {**self.monsters[i], 'classes': cls}
        self.art = {}                                # oid -> the party figure it is drawn as (STAND_INS)
        for i, (name, art, record) in ({} if getattr(game, 'ds2', False) else STAND_INS).items():
            self.art[i] = art
            self.monsters[i] = {**self.monsters[record], 'rdff_id': i, 'name': name, 'carried': []}
        # DS1 GPL 15@0bcb and 14@0702 give Castle Guards (55) identity 261.
        # Direct CLONEs of 261 need the same gear and art, but their own script and id.
        self.clone_templates = {} if game.ds2 else {261: 55}
        for i, template in self.clone_templates.items():
            self.monsters[i] = {**self.monsters[template], 'rdff_id': i}
        for i, m in self.monsters.items():
            self.names[i] = m['name'].split('\x04')[0]
        self.done = {}                               # oid -> cre resref
        self.dialogs = {}                            # oid -> talk dialog of a script-created creature (CRE field)
        self.statics = {}                            # oid -> (animation id, anchor) of a static_bam actor
        self.template = open(os.path.join(paths.DEMO, 'override', 'rabbit.cre'), 'rb').read()
        self.pal = game.world_pal                    # PCs, script-created creatures: no region known
        self.done_pal = {}                           # oid -> (palette, cycle ranges) its BAM was written with
        self.pal_clash = set()                       # oids placed in regions whose palettes differ
        self.naturals = {}                           # natural-attack ITM resref -> (dice, sides, bonus)
        self.invisible = set()                       # door leaves drawn by their ARE door (no sprite)
        # DSUN.EXE spell sets and slot rows (memorised spells), DS1 and DS2
        self.casts = creature_spells.CastRules(game)
        self.psi_scripts = {}                        # DS1 psionic pool init scripts: name -> BAF (write_psi_scripts)

    def psi_script(self, m):
        """GENERAL-slot script of a monster with a psionic set: the first pass sets LOCALS DSPSET (the set) and
        DSPSP (the record's PSP, the monster pool: psionics.md "Monster pool"), which DSCOMBAT's psionic blocks
        read and spend; Continue() lets DSCOMBAT (DEFAULT slot) run in the same pass. It waits while the creature walks
        with no enemy about (sight.SPARE_WALK). Named by set and PSP."""
        s, psp = m['psionic_set'], m['psp']
        name = f'DSPI{s}{psp:03d}'
        assert 0 < s < 10 and 0 < psp < 1000, (s, psp)
        spare_walk = '\n  '.join(sight.SPARE_WALK)
        self.psi_scripts[name] = (
            f'// {"DS2" if self.g.ds2 else "DS1"} psionic pool init (tools/actors.py psi_script; DSCOMBAT spends it, tools/dscombat.py)\n'
            f'IF\n  Global("DSPSET","LOCALS",0)\n  {spare_walk}\nTHEN\n  RESPONSE #100\n    SetGlobal("DSPSET","LOCALS",{s})\n'
            f'    SetGlobal("DSPSP","LOCALS",{psp})\n    Continue()\nEND\n'
            '// the power check of the power DSCOMBAT drew (dscombat.psi_check_blocks)\n'
            + '\n'.join(dscombat.psi_check_blocks(s, self.g.ds2)))
        return name

    def write_psi_scripts(self, baf_dir):
        """Stage A: the psionic pool init scripts (psi_script) into <src>/baf."""
        for name, text in sorted(self.psi_scripts.items()):
            open(os.path.join(baf_dir, name + '.baf'), 'w', encoding='utf-8', newline='\n').write(text)
        return len(self.psi_scripts)

    def build_toggled(self, oid):
        """The toggled picture of static actor `oid` (GPL REQUEST 5, translate.actions): an animation
        TOGGLE_ANIM_STEP above its own, showing the resting frame of its SCMD toggle sequence
        (doors.scenery_frames). GemRB masks the animation id to 16 bits, so the script's ChangeStat adds
        -TOGGLE_ANIM_STEP to flip it and back (the stat goes negative, so it is never clamped). -> True when written (an actor built as a static sprite)."""
        if oid not in self.statics:
            return False
        anim_id, (xo, yo) = self.statics[oid]
        prefix = f'X{anim_id - ANIM_BASE:04X}'            # 5 chars like D<n>: files X0000G1 / X0000G1E
        # the toggled frame keeps the rest frame's place: its SCMD hot spot moves the anchor as DS draws it
        pal, cycles = self.done_pal[oid]                  # build() wrote the resting BAM with these
        if self.g.ds2 and oid == 5505:
            # Both SCMD sequences stop on the same image. Only the transition matters.
            bam = sprites.crack_bam(self.g.objex, pal)
        else:
            frames = doors.scenery_frames(self.g, oid)
            if frames is None:
                return False
            bmp, (_rf, rhx, rhy), (tf, thx, thy) = frames
            bam = sprites.static_bam(self.g.objex.get('BMP ', bmp), pal,
                                     anchor=(xo - rhx + thx, yo - rhy + thy), frame=tf, cycle=cycles)
        for suf in ('G1', 'G1E'):
            open(os.path.join(self.out, prefix + suf + '.BAM'), 'wb').write(bam)
        self.avatars.append(f'0x{anim_id + TOGGLE_ANIM_STEP:04x}     {prefix:<10} {prefix:<10} {prefix:<10} {prefix:<10} 3          1          1          *')
        return True

    def candidates(self, region):
        ids = trigger_ids(self.g.gpldata, region.id)
        if self.g.ds2:
            ids |= doors.SLEEPERS.get(region.id, set())
            if region.id == 1:
                ids.add(3510)  # Ptar's second rock must disappear on TRANSFORM (GPL 46@0x052e)
            # DS1's only such creatures (0B's 110, 113, 220) are actors already
            ids |= called_talk_ids(self.g.gpldata, region.id, region.etab)
        o = self.g.objex
        for x, y, z, fl, oid in region.etab:
            i = abs(oid)
            if i not in o.types['OJFF']:
                continue
            scmd, = struct.unpack_from('<H', o.get('OJFF', i), 14)
            if scmd == 2 or i in self.monsters or (self.g.ds2 and sprites.creature_scmd(o, i, True) is not None):
                ids.add(i)
        # door leaves and toggled scenery are drawn by their ARE door (doors.region_doors)
        self.invisible.update(i for i in ids if doors.is_door(self.g, i) or doors.is_toggle_scenery(self.g, i, region))
        return ids

    def name_source(self, tra, path):
        """Stage A: write <src>/creatures/names.yaml, one `CRE: "@id"` line per built CRE (names to `tra`)."""
        os.makedirs(os.path.dirname(path), exist_ok=True)
        lines = ['# CRE names (tools/actors.py): @ids in text/strings.tra']
        lines += [f'{cre}: "@{tra.ref(name)}"' for cre, name in sorted(self.cre_names.items())]
        open(path, 'w', encoding='utf-8', newline='\n').write('\n'.join(lines) + '\n')

    def pc_figures(self):
        """Writes the party figures (sprites.PC_FIGURE_OJFF..) as files DPCnn{G1,G2} and their avatars.2da rows
        (animation rules.PC_ANIM_BASE + n; DS1's half-elves reuse the humans' files); returns the count.
        DS1 and DS2 both keep them at OJFF 300-313; DS2's SCMD is the one numbered like the BMP (sprites.py)."""
        o, pal, by_bmp = self.g.objex, self.g.world_pal, {}
        for n in range(sprites.PC_FIGURES):
            oj = o.get('OJFF', sprites.PC_FIGURE_OJFF + n)
            bmp, sc = struct.unpack_from('<HH', oj, 12)
            sc = sc or bmp                                  # DS2: OJFF +14 is 0, SCMD n belongs to BMP n
            if bmp not in by_bmp:
                by_bmp[bmp] = prefix = f'DPC{n:02d}'
                bams = sprites.creature_bam(o.get('BMP ', bmp), pal, sprites.combat_chunk(o, bmp), o.get('SCMD', sc),
                                            poses=not self.g.ds2, fall=self.g.ds2,   # DS2: CBMP's toppling frame
                                            hot_y=self.g.ds2, party=True)
                for suf, bam in zip(('G1', 'G2'), bams):
                    open(os.path.join(self.out, prefix + suf + '.BAM'), 'wb').write(bam)
            p = by_bmp[bmp]
            # SPACE (circle size) 2 like the demo's PC animation 0xC800: it sets the PCs' personal space and reach
            self.avatars.append(f'0x{rules.PC_ANIM_BASE + n:04x}     {p:<10} {p:<10} {p:<10} {p:<10} {CREATURE_TYPE:<10} {PC_SPACE}          1          *')
        return sprites.PC_FIGURES

    def animation(self, oid, pal, cycles, anim_id, prefix, *, variant=False):
        """Write the BAMs and avatar row without allocating another CRE or changing its toggle target."""
        o = self.g.objex
        figure = self.art.get(oid)
        art = self.clone_templates.get(oid, oid) if figure is None else sprites.PC_FIGURE_OJFF + figure
        oj = o.get('OJFF', art)
        xo, yo = struct.unpack_from('<hh', oj, 2)    # OJFF +2/+4 anchor (+0 is the flags word)
        if self.g.ds2 and oid in ANCHOR_OF:
            xo, yo = struct.unpack_from('<hh', o.get('OJFF', ANCHOR_OF[oid]), 2)
        bmp, _scmd = struct.unpack_from('<HH', oj, 12)
        scmd = sprites.creature_scmd(o, art, self.g.ds2)
        chunk = o.get('BMP ', bmp)
        if oid in self.invisible:
            # a door leaf that hosts scripts: the ARE door draws it; the actor only keeps its clickable feet circle
            bam = F.write_bam([(np.zeros((1, 1), np.uint8), 0, 0)], [[0]] * 48, pal)
        elif scmd is not None:
            bam = None
            bams = sprites.creature_bam(chunk, pal, sprites.combat_chunk(o, bmp), o.get('SCMD', scmd),
                                        hot_y=self.g.ds2, cycles=() if self.g.ds2 else cycles)
            for suf, b in zip(('G1', 'G2'), bams):
                open(os.path.join(self.out, prefix + suf + '.BAM'), 'wb').write(b)
        else:
            # Empty pedestal and unpulled lever. Other objects (e.g. fan 1302)
            # can use frame zero for animation even with two SCMD states.
            pics = doors.scenery_frames(self.g, oid) if self.g.ds2 and oid in (3220, 5878) else None
            rest, rhx, rhy = pics[1] if pics else (0, xo, yo)
            if rest:
                xo, yo = rhx, rhy
            bam = sprites.static_bam(chunk, pal, anchor=(xo, yo), frame=rest, cycle=cycles)
            if not variant:
                self.statics[oid] = (anim_id, (xo, yo))
        atype = 3
        if bam is None:
            atype = CREATURE_TYPE
        else:
            for suf in ('G1', 'G1E'):
                open(os.path.join(self.out, prefix + suf + '.BAM'), 'wb').write(bam)
        self.avatars.append(f'0x{anim_id:04x}     {prefix:<10} {prefix:<10} {prefix:<10} {prefix:<10} {atype:<10} 1          1          *')

    def build(self, oid, pal=None, cycles=None):
        """pal: the palette of the region the object is placed in (None: the world palette, self.pal).
        cycles: that region's palette-cycling ranges (area.cycles; None: the game's boot ranges)."""
        if oid in self.done:
            return self.done[oid]
        pal = self.pal if pal is None else pal
        if cycles is None:
            cycles = list(sprites.DS2_BOOT_CYCLES if self.g.ds2 else sprites.BOOT_CYCLES)
        self.done_pal[oid] = (pal, list(cycles))
        n = len(self.done)
        anim_id = ANIM_BASE + n
        self.animation(oid, pal, cycles, anim_id, f'D{n:04X}')
        figure = self.art.get(oid)
        if figure is not None:                       # the party's own animation: its speed (moverate.2da) and cadence
            anim_id = rules.PC_ANIM_BASE + figure
        if self.g.ds2 and oid == 5505:
            self.build_toggled(oid)
        m = self.monsters.get(oid, {})
        name = self.names.get(oid, f'Object {oid}')
        cre_ref = f'D1C{oid:05d}'                      # = translate.core.cre_name
        stats, atk = None, None
        if m:
            stats = [max(1, min(25, m.get(k) or 10)) for k in ('str', 'int', 'wis', 'dex', 'con', 'cha')]
            atk = items.natural_attack(m.get('natural_attacks') or [])
        worn, pack, ac_off, profs = carried_items(self, oid)
        armed = any(w == items.WEAPON_WORD for _r, _n, w in worn)
        stars = monster_stars(m.get('classes'), profs)
        # the wielded weapon's star to-hit bonus raises THAC0 (user decision): it hits as often as in DS1
        hit_bonus = rules.WSPECIAL[stars.get(profs[0], 0)][0] if armed else 0
        weapon = None
        if atk and not armed and oid not in self.invisible:
            weapon = (items.natural_weapon(self.out, self.strref, *atk[:3], self.naturals,
                                           on_hit_effects(m) if self.g.ds2 else None), items.WEAPON_WORD)
        # with a weapon, the character record's attacks per round (+0x2A); with none, the natural attacks' halves
        halves = (m.get('attacks_halves') if armed else (atk[3] if atk else 0)) or m.get('attacks_halves') or 2
        self.cre_names[cre_ref] = name
        # A special attack is independent of the psionic set and spends no PSP.
        psi = creature_spells.psionic_powers(m, self.g.ds2) if m and oid not in self.invisible else []
        psi_init = self.psi_script(m) if psi else ''
        if self.g.ds2 and oid not in self.invisible:
            psi += mons_powers(m)
        resists, defenses = ({}, []) if oid in self.invisible else (ds2_defenses if self.g.ds2 else ds1_defenses)(m)
        kind = None if self.g.ds2 else KIND_MARKS.get(oid)         # DS1: its copies' mark (translate.core.other_copy)
        cre = F.make_cre(self.template, -1, anim_id,                 # name strref: set_names (Stage B)
                         hp=max(1, m.get('hp', 10) or 10), xp=m.get('xp_value', 0) or 0,
                         ea=allegiance_ea(m['allegiance'], 'ds2')
                         if self.ea_from_records and m.get('allegiance') is not None and oid not in DS2_CALM else 0x80,
                         specific=ds2_specific(m['allegiance'])     # DS2 faction mark (DSCOMBAT faction blocks)
                         if self.ea_from_records and m.get('allegiance') is not None else kind,
                         # Both games start with character AC. GemRB applies DEX via dexmod.2da.
                         ac=ds_ac(m.get('base_ac', 10)) - ac_off, thac0=(m.get('thac0', 20) or 20) + hit_bonus, stats=stats,
                         script_name=f'DS{oid}',
                         # a door leaf's actor stands in the doorway: keep it off the search map
                         effects=[F.eff_v1(F.FX_SET_STAT, F.DNJ_UNHINDERED, (1 << 16) | F.IE_DONOTJUMP)]
                         + missile_immune(self.g.ds2)
                         # Archery target: DS checks each hit against 250 (IT1R 103, 612E:1A96).
                         # Contest shots cannot break it. Give the scenery proxy minimum HP 1.
                         + ([F.eff_v1(208, 1, 1, timing=9)] if not self.g.ds2 and oid == 1314 else [])
                         if oid in self.invisible else [F.eff_v1(F.FX_PROFICIENCY, n, st) for st, n in stars.items() if n]
                         + ([F.eff_v1(F.FX_NO_BACKSTAB, 0, 1)] if backstab_immune(m, self.g.ds2) else []) + defenses
                         + missile_immune(self.g.ds2 and not m) + [objid.effect(oid)],                          # its DS id, for scripts (tools/objid.py)
                         resists=resists, items=pack, slot_words=self.backpack, worn=worn,
                         default_script='' if oid in self.invisible else mind_script(m.get('mind', 2)),
                         race_script='' if oid in self.invisible else difficulty.SCRIPT,
                         attacks=F.apr_code(halves), saves=m.get('saves') or (),
                         levels=[lv for _c, lv in m.get('classes') or []], alignment=ds_alignment(m.get('alignment')),
                         weapon=weapon, general_script=psi_init, general=cre_general(m, self.g.ds2),
                         dialog=self.dialogs.get(oid, ''),     # script-created talkers (build_game.unplaced_talk_dialogs)
                         spells=(self.casts.memorised(m) if m and self.casts else []) + psi)
        open(os.path.join(self.out, cre_ref + '.CRE'), 'wb').write(cre)
        if self.g.ds2 and oid == 5870:
            # GPL 313 transforms 5869 into a seventh grate. It shares the
            # placed grates' dispatch script but needs its own death variable.
            replacement = bytearray(cre)
            replacement[0x248:0x250] = F.resref('DS5870')
            replacement[0x280:0x2A0] = instance_name(oid, 7).encode('ascii').ljust(32, b'\0')
            self.cre_names['D2G05870'] = name
            with open(os.path.join(self.out, 'D2G05870.CRE'), 'wb') as f:
                f.write(replacement)
        self.done[oid] = cre_ref
        return cre_ref

    def add_to_area(self, area, pal=None):
        """pal: the region's palette. DS draws a region's sprites with the region's VGA palette, so its
        tinted (80-127, 224-239) and cycling (240-252) entries differ by region; a sprite placed in several
        regions keeps the palette and the cycling ranges (area.cycles) of the first one built (one BAM per
        object; see self.pal_clash)."""
        seen = {}
        cycles = getattr(area, 'cycles', None)
        spots = door_host_spots(area)
        for oid, x, y, mirror in area.placements:
            x, y = spots.get(oid, (x, y))
            if pal is not None and oid in self.done and self.done_pal.get(oid) != (pal, list(cycles or [])):
                self.pal_clash.add(oid)
            cre = self.build(oid, pal, cycles)
            k = seen[oid] = seen.get(oid, 0) + 1
            act = {'oid': oid, 'name': self.names.get(oid, cre), 'x': x, 'y': y, 'cre': cre,
                   'orient': 12 if mirror else 0}
            if k > 1:                     # DS names every copy alike; GemRB needs one script name each
                act['script_name'] = instance_name(oid, k)
            area.actors.append(act)


def speaker_portraits(speakers, pics, root_pics):
    """{oid: PORT id} for speakers: dlgportraits.default_pic of their talk dialogs (SHOW_PIC).
    speakers: {dialog: {oid}}; pics: {dialog: {PORT id: count}}; root_pics: {dialog: root_counts}. Returns (chosen, {oid: {id: count}})."""
    from translate.dlgportraits import default_pic, may_open
    seen, roots = {}, {}
    for dlg, oids in sorted(speakers.items()):
        for oid in oids:
            first = [(pid, n) for (pid, who), n in root_pics.get(dlg, {}).items() if may_open(oid, who)]
            for items, out in ((pics.get(dlg, {}).items(), seen), (first, roots)):
                for pid, n in items:
                    d = out.setdefault(oid, {})
                    d[pid] = d.get(pid, 0) + n
    chosen = {oid: default_pic(d, roots.get(oid, {})) for oid, d in seen.items()}
    return chosen, seen


def write_portrait_report(path, ctx, chosen, starts):
    """What tools/portrait_gaps.py lists: talk speakers {oid: {dialogs, portrait}} and script-started dialogs
    {dialog: {hosts, pics}} (pics: the PORT ids the dialog shows, `starts` of its first page included; none = DS shows
    no face)."""
    import json
    talk = {}
    for dlg, oids in ctx.speakers.items():
        for oid in oids:
            t = talk.setdefault(str(oid), {'dialogs': [], 'portrait': chosen.get(oid)})
            t['dialogs'] = sorted(set(t['dialogs']) | {dlg})
    script = {dlg: {'hosts': sorted([list(h) for h in hs], key=repr), 'pics': sorted({*ctx.pics.get(dlg, {}), *starts.get(dlg, ())} - {0})}
              for dlg, hs in ctx.dialog_hosts.items()}
    with open(path, 'w', encoding='utf-8', newline='\n') as f:
        json.dump({'talk': dict(sorted(talk.items(), key=lambda kv: int(kv[0]))),
                   'script': dict(sorted(script.items()))}, f, indent=1)


def set_portraits(out_dir, chosen, prefix='D1P'):
    """Small and large portrait (CRE 0x34, 0x3C) of each speaker's D1C CRE -> <prefix><id>L, the 3x image
    (the dialog panel is 3x). GemRB's DialogHandler draws the speaker's small portrait. Returns the count."""
    n = 0
    for oid, pid in sorted(chosen.items()):
        p, img = os.path.join(out_dir, f'D1C{oid:05d}.CRE'), f'{prefix}{pid:03d}L'
        if not (os.path.exists(p) and os.path.exists(os.path.join(out_dir, img + '.bmp'))):
            continue
        b = bytearray(open(p, 'rb').read())
        b[0x34:0x3C] = b[0x3C:0x44] = img.encode('ascii').ljust(8, bytes(1))
        open(p, 'wb').write(b); n += 1
    return n


NARRATOR_ANIM = ANIM_BASE - 1   # the helpers' empty sprite (avatars.2da row, files DNARRG1/DNARRG1E)
NARRATOR_SCRIPT = 'DSNARR'
STATE_INVISIBLE = 0x10          # STATE.IDS, CRE 0x20 permanent status: not drawn, not clickable
# a helper leaves once its dialog has ended and its queued dialog actions ran (it runs no script while it is in
# the dialog, Scriptable::ExecuteScript); one never talked to (the dialog did not start) leaves after an hour
NARRATOR_BAF = '''// script-dialog owner helper (actors.write_narrators)
IF
  NumTimesTalkedToGT(0)
  ActionListEmpty()
THEN
  RESPONSE #100
    DestroySelf()
END

IF
  NumTimesTalkedTo(0)
  Global("DSNARW","LOCALS",0)
THEN
  RESPONSE #100
    SetGlobal("DSNARW","LOCALS",1)
    SetGlobalTimer("DSNART","LOCALS",3600)
END

IF
  NumTimesTalkedTo(0)
  Global("DSNARW","LOCALS",1)
  GlobalTimerExpired("DSNART","LOCALS")
THEN
  RESPONSE #100
    DestroySelf()
END
'''


def write_narrators(ab, out_dir, baf_dir, ids, prefix='D1P'):
    """Script-dialog owners (bafbuild.narrator_dialogs): D1NAR<id>.CRE, script name DSNAR<id>, no name (the
    dialog text prints without "Name -"), invisible, off the search map (lands on Player1 exactly), small and
    large portrait <prefix><id>L (none for 000: DialogHandler then draws no picture). Returns the count."""
    bam = F.write_bam([(np.zeros((1, 1), np.uint8), 0, 0)], [[0]] * 48, ab.pal)
    for suf in ('G1', 'G1E'):
        open(os.path.join(out_dir, 'DNARR' + suf + '.BAM'), 'wb').write(bam)
    ab.avatars.append(f'0x{NARRATOR_ANIM:04x}     {"DNARR":<10} {"DNARR":<10} {"DNARR":<10} {"DNARR":<10} 3          1          1          *')
    open(os.path.join(baf_dir, NARRATOR_SCRIPT + '.baf'), 'w', encoding='utf-8', newline='\n').write(NARRATOR_BAF)
    for pid in sorted(ids):
        b = bytearray(F.make_cre(ab.template, -1, NARRATOR_ANIM, script_name=f'DSNAR{pid:03d}',
                                 script_override=NARRATOR_SCRIPT,
                                 effects=[F.eff_v1(F.FX_SET_STAT, F.DNJ_UNHINDERED, (1 << 16) | F.IE_DONOTJUMP)]
                                 + missile_immune(ab.g.ds2)))
        struct.pack_into('<I', b, 0x20, struct.unpack_from('<I', b, 0x20)[0] | STATE_INVISIBLE)
        b[0x34:0x3C] = b[0x3C:0x44] = (f'{prefix}{pid:03d}L' if pid else '').encode('ascii').ljust(8, bytes(1))
        open(os.path.join(out_dir, f'D1NAR{pid:03d}.CRE'), 'wb').write(b)
    return len(ids)


ITEM_DROP_SCRIPT = 'DSIDROP'
ITEM_DROP_BAF = '''// A script made a new item (CLONE/TRANSFORM of a carryable object): this helper lays it on the ground.
IF
  Global("DSIDROP","LOCALS",0)
THEN
  RESPONSE #100
    SetGlobal("DSIDROP","LOCALS",1)
    DropInventory()
%sEND
'''


# A drop can join an existing named ARE pile. Probe the actual square with PickUpItem
# (scrinst.ids), returning the item in the same pass if it was still there.
ITEM_MARK_BAF = ITEM_DROP_BAF % '' + '''
IF
  ActionListEmpty()
THEN
  RESPONSE #100
    PickUpItem("%s")
    Continue()
END

IF
  HasItem("%s",Myself)
THEN
  RESPONSE #100
    DropInventory()
END

IF
  ActionListEmpty()
THEN
  RESPONSE #100
    DestroySelf()
END
'''


def write_item_drops(ab, out_dir, baf_dir, ids):
    """Helpers that lay a new item on the ground (Ctx.creature of a carryable object): D1I<oid>.CRE, script name
    DS<oid>, no name, the empty NARRATOR_ANIM sprite, off the search map, the item in its pack. It drops the item
    and goes; when a script or dialog in `baf_dir`/../dlg refers to "DS<oid>" (Range to a bag of sand, Exists) it
    stays as the object's place mark instead. Invisible, except for an object a script tests with See(), which
    skips invisible actors. IE_NOCIRCLE lets clicks through to the pile under the mark: GemRB offers a click to
    hidden actors too before it looks for a container. Returns (count, sorted place marks)."""
    # Only now do we know which objects actually have a drop helper. A converted ITM
    # alone is insufficient (e.g. DS1 30029). Keep pickup adjacent to the final removal.
    drops = set(ids)
    destroy = re.compile(r'(?m)^([ \t]*)ActionOverride\("DS(\d+)",DestroySelf\(\)\)')

    def take(match):
        indent, oid = match.groups()
        if int(oid) not in drops:
            return match[0]
        return f'{indent}ActionOverride("DS{oid}",PickUpItem("{items.itm_name(int(oid))}"))\n' + match[0]

    named, seen = set(), set()
    for d in (baf_dir, os.path.join(baf_dir, os.pardir, 'dlg')):
        for path, t in readahead.texts([os.path.join(d, f) for f in os.listdir(d)], newline=None):
            if ',DestroySelf())' in t:
                updated = destroy.sub(take, t)
                if updated != t:
                    with open(path, 'w', encoding='utf-8', newline='\n') as f:
                        f.write(updated)
            named.update(map(int, re.findall(r'"DS(\d+)"', t)))
            seen.update(map(int, re.findall(r'See(?<=\bSee)\("DS(\d+)"', t)))
    with open(os.path.join(baf_dir, ITEM_DROP_SCRIPT + '.baf'), 'w', encoding='utf-8', newline='\n') as f:
        f.write(ITEM_DROP_BAF % '    DestroySelf()\n')
    for oid in ids:
        script = ITEM_DROP_SCRIPT
        if oid in named:
            script = f'D1I{oid:05d}'
            with open(os.path.join(baf_dir, script + '.baf'), 'w', encoding='utf-8', newline='\n') as f:
                f.write(ITEM_MARK_BAF % (items.itm_name(oid), items.itm_name(oid)))
        rec = ab.item_recs.get(oid, {})
        n = items.made_count(ab.types, rec)
        b = bytearray(F.make_cre(ab.template, -1, NARRATOR_ANIM, script_name=f'DS{oid}',
                                 script_override=script,
                                 items=[(items.itm_name(oid), n)], slot_words=ab.backpack,
                                 effects=[F.eff_v1(F.FX_SET_STAT, F.DNJ_UNHINDERED, (1 << 16) | F.IE_DONOTJUMP),
                                          F.eff_v1(F.FX_SET_STAT, 1, (1 << 16) | F.IE_NOCIRCLE)]
                                 + missile_immune(ab.g.ds2)))
        if oid not in seen:
            struct.pack_into('<I', b, 0x20, struct.unpack_from('<I', b, 0x20)[0] | STATE_INVISIBLE)
        open(os.path.join(out_dir, f'D1I{oid:05d}.CRE'), 'wb').write(b)              # translate.core.drop_name
    return len(ids), sorted(named & drops)


ITEM_ROLL_BAF = '''// A search finds one of the items %d-%d (core.roll_name): this helper makes it and lays it on the ground.
IF
  Global("DSIDROP","LOCALS",0)
THEN
%sEND

IF
  Global("DSIDROP","LOCALS",1)
THEN
  RESPONSE #100
    SetGlobal("DSIDROP","LOCALS",2)
    DropInventory()
    DestroySelf()
END
'''


def write_item_rolls(ab, out_dir, baf_dir, texts=()):
    """The helpers `core.roll_name(lo, n)` that the scripts in `baf_dir`, or the action strings among `texts`
    (translate/runtime.py's calls), create: DR....CRE and its script, whose
    responses, all of one weight, each make another item of the range. A number without an item gives nothing, as
    DSUN.EXE's GIVE. Returns their names."""
    rolls = set()
    for f in os.listdir(baf_dir):
        t = open(os.path.join(baf_dir, f), encoding='utf-8').read()
        rolls.update((f'DR{lo}{n}', int(lo), int(n)) for lo, n in re.findall(r'"DR(\d{4})(\d\d)"', t))
        rolls.update((f'DR{oid}', int(oid), 1) for oid in re.findall(r'"DR(\d{5})"', t))
    for t in texts:
        rolls.update((f'DR{oid}', int(oid), 1) for oid in re.findall(r'"DR(\d{5})"', t))
    for name, lo, n in sorted(rolls):
        responses = ''
        for oid in range(lo, lo + n):
            rec = ab.item_recs.get(oid, {})
            q = items.made_count(ab.types, rec)
            make = f'    CreateItem("{items.itm_name(oid)}",{q},0,0)\n' if oid in ab.items else ''
            responses += f'  RESPONSE #1\n    SetGlobal("DSIDROP","LOCALS",1)\n{make}'
        with open(os.path.join(baf_dir, name + '.baf'), 'w', encoding='utf-8', newline='\n') as f:
            f.write(ITEM_ROLL_BAF % (lo, lo + n - 1, responses))
        b = bytearray(F.make_cre(ab.template, -1, NARRATOR_ANIM, script_name=name, script_override=name,
                                 effects=[F.eff_v1(F.FX_SET_STAT, F.DNJ_UNHINDERED, (1 << 16) | F.IE_DONOTJUMP)]
                                 + missile_immune(ab.g.ds2)))
        struct.pack_into('<I', b, 0x20, struct.unpack_from('<I', b, 0x20)[0] | STATE_INVISIBLE)
        open(os.path.join(out_dir, name + '.CRE'), 'wb').write(b)
    return [name for name, _lo, _n in sorted(rolls)]


def set_names(path, out_dir, strref):
    """Stage B: names.yaml -> the name strrefs (0x08, 0x0C) of <out_dir>/<CRE>.CRE; strref: @id -> strref."""
    from plain import areasrc
    names = areasrc.parse(open(path, encoding='utf-8').read(), path)
    for cre, ref in names.items():
        p = os.path.join(out_dir, cre + '.CRE')
        b = bytearray(open(p, 'rb').read())
        struct.pack_into('<ii', b, 0x08, *[strref(int(ref[1:]))] * 2)
        open(p, 'wb').write(b)
    return len(names)
