"""DS1 item records -> GemRB ITM files + inventory icon BAMs (+ dsitems.2da sidecar).

Every RDFF item record (extract/ds1/records/item_records.json) becomes DI<rdff 5 digits>.ITM, keeping
the Dark Sun stats of its IT1R base type (GPLDATA.GFF, 20-byte rows, see
.okf/reference/dark-sun-data-formats.md "Items"). Scenery records (doors, chests, curtains, floor safes,
eye stalks: IT1R placement 0 and weight >= 30 lb) get no ITM.

Icon: the item's world sprite (OJFF bmp_id, frame 0, default palette, index 0 transparent) scaled by
the largest whole factor (<= 4) that fits 32x32, centred; one BAM per sprite id (DIB<bmp>) as
inventory and description icon, and the same picture anchored at its centre as ground icon (DIG<bmp>): GemRB draws
a pile's icon at its Pos with the frame's anchor, and the click box is the 16x12 cell around Pos.

Items with a gear model (items3d-icons; DS2 too, items3d-icons-ds2) take its renders instead (art/items3d, tools/blender/render_items.py):
the 32x32 three-quarter icon as inventory and description icon (DIX<code><look>), the item lying at the area
camera as ground icon (DIY<code><look>), in the metal-role colour gear_colours gives its overlay. Items without a
model keep the DS icon; build_game lists them (<src>/todo/item_icons.json).

Design and the item-type mapping: .okf/conversion/item-conversion.md.
"""
import json, os, struct, sys
import numpy as np
sys.path.insert(0, os.path.dirname(__file__))
import dsimg
import missilerange
import paths
import rules
import spells
import sprite3d
from ie import formats as F

# IE item types (itemtype.2da rows)
MISC, AMULET, ARMOR, BELT, BOOT, ARROW, BRACER, HELMET, RING, SHIELD = 0, 1, 2, 3, 4, 5, 6, 7, 10, 12
BULLET, BOW, DAGGER, MACE, SLING, SMSWORD, BGSWORD, DART, AXE, STAFF = 14, 15, 16, 17, 18, 19, 20, 24, 25, 26
XBOW, SPEAR, POLEARM, BOLT, CLOAK, WAND, SCROLL, BAG, LEGS = 27, 29, 30, 31, 32, 35, 11, 36, 39

# weapon item type -> BG2 proficiency stat (ITM 0x31; weapprof.2da IDs, tools/rules.py WEAPON_PROFS)
PROF_STAT = {BGSWORD: 90, SMSWORD: 91, AXE: 92, DAGGER: 96, SPEAR: 98, POLEARM: 99, MACE: 101, STAFF: 102,
             XBOW: 103, BOW: 104, DART: 106, SLING: 107}

# item type -> ITM animation code (0x22): the equipment overlay a TYPE 6 (IE_ANI_TWENTYTWO) figure draws,
# WP<size><code><stance> (sprite3d.GEAR renders S1 AX D3 H1; a code without BAMs draws nothing). BG1's codes,
# so other games' overlays line up; DS animations of other types ignore it.
ANIM_CODE = {BGSWORD: 'S1', SMSWORD: 'SS', AXE: 'AX', MACE: 'MC', DAGGER: 'DD', SPEAR: 'SP', POLEARM: 'HB',
             STAFF: 'QS', BOW: 'BW', XBOW: 'CB', SLING: 'SL', SHIELD: 'D3', HELMET: 'H1',
             DART: 'CK'}   # CK: the chatkcha (no BG code; sprite3d-thrikreen-gear)
# Armour gets '1A': Inventory::EquipItem reads the first character as the body's armour level (avatars.2da
# AT_1..AT_4); '1A' is armour level 0, the level a figure has without armour, and every DS avatars.2da row has the
# same prefix in all four AT_ columns. The other worn items (gloves, rings, amulet, belt, boots, cloak, legs) keep a
# blank code as in BG/IWD (items-worn-code-blank): 0.9.5 EquipItem passed any non-armour-level code to
# UpdateShieldAnimation and blanked the shield overlay (sprite3d-armour-clears-shield), but GemRB #2639 (our minimum
# GemRB, ship-merged-upstream-fixes-1206) skips blank codes. Not a gear overlay: gear_colours skips it (ANIM_CODE only).
WORN_CODE = '1A'
ITM_CODE = {ARMOR: WORN_CODE, **ANIM_CODE}

# Gear colours (sprite3d-gear-colours). A TYPE 6 figure (avatars.2da PALETTE 0) colours each overlay from one byte
# of the 7 colour stats (SetupPaperdollColours: weapon byte 1, offhand 2, helmet 3); a PC sets only byte 0, so the
# item sets its part's bytes with equip effects, as BG's do: opcode 7 (Set character colour), p1 = pal16.bmp row,
# p2 = location: high nibble the part (0x10 weapon, 0x20 offhand, 0x30 helmet; GemRB's HackColorEffects moves a
# weapon in the shield slot to 0x20), low nibble the role (0 metal, 4 leather; the gear renders use only these).
# Rows of the shipped pal16 (GemRB demo override; only rows 0-7 are natural ramps): 1 grey steel, 3 tan bone,
# 4 dark brown wood/leather.
# Needs GemRB #2649 (upstream-gear-palette-shift, merged 2026-12-07; part of our minimum GemRB): before it, every
# gear part read only bit 31 of each stat (pal16 row 0 or 1), and 0.9.5 shows all gear pale. The 0.9.5 bit-31
# workaround (STEEL_FLAG) is gone (sprite3d-gear-steel-flag-drop): with the fix its helmet byte read row 0x81 (row 0).
GEAR_PART = {SHIELD: 0x20, HELMET: 0x30}            # every other ANIM_CODE type is a weapon (0x10)
STEEL, BONE, WOOD = 1, 3, 4
METAL_ROLE, LEATHER_ROLE = 0, 4
# (lower-case) name fragment -> the metal role's row, first match wins; else STEEL (DS names seldom say)
GEAR_MATERIAL = [('bone', BONE), ('tooth', BONE), ('horn', BONE), ('staff', WOOD), ('club', WOOD),
                 ('shillelagh', WOOD), ('bow', WOOD)]

# IT1R placement (+9) -> item type for non-weapons
PLACEMENT_TYPE = {1: ARMOR, 2: BELT, 3: BRACER, 4: BOOT, 6: HELMET, 7: AMULET, 8: CLOAK, 9: RING, 10: LEGS}

# hand weapons by (lower-case) name fragment, first match wins (both games' names); item_type decides the others, the
# named blades, from their base row (items-type-by-base-row)
# A glove fights hand to hand (FIST: always proficient, no overlay). A pick is a hafted head, so the axe is its
# nearest type. Soulcrusher is the Axe's IT1R row 22 with the Great Axe's sprite. DS2's trikal (three blades on a long
# haft) and lotulis (a two-handed shaft with a head at each end, as the gythka) are polearms. A rock is a blunt weapon.
FIST = 28                                          # itemtype.2da row FIST (weapon slot)
WEAPON_NAMES = [('dagger', DAGGER), ('pick', AXE), ('glove', FIST), ('soulcrusher', AXE),
                ('mace', MACE), ('club', MACE), ('hammer', MACE), ('shillelagh', MACE), ('broken', MACE),
                ('rock', MACE), ('axe', AXE), ('staff', STAFF), ('gythka', POLEARM), ('cahulak', POLEARM),
                ('polearm', POLEARM), ('trikal', POLEARM), ('lotulis', POLEARM), ('spear', SPEAR), ('sword', BGSWORD)]
LONG_SWORD_DAMAGE = 8                              # highest roll of the long sword rows (1d8); short blades roll 1d4

# Weapon name fragments whose type has a gear model that is a different object (items3d-wrong-gear-model): they keep
# the DS icon until they get a model. In hand, the hook and Striker (DS's Mace and Club rows) and the pick show their
# type's overlay as a stand-in; a broken weapon shows none (a whole mace would look unbroken). DS2 (items-type-by-
# base-row): the lotulis (a short double-headed shaft) and Life Stealer (the Longsword's row, but DS2 draws a scourge)
# keep their type's overlay too; javelins, darts, nets and the rock show none (a thrown weapon's is the chatkcha).
NO_OVERLAY = ('broken', 'javelin', 'darts', 'net', 'rock')
NO_MODEL = NO_OVERLAY + ('pick', 'hook', 'striker', 'lotulis', 'life stealer')

# DS2 items whose OBJEX.GFF has no OJFF record, so nothing names their sprite -> the BMP that is theirs: no OJFF uses
# it and it stands in the weapons' sprite series (plain 2075-2086, +1 2307-2327). The +1 Net has only the plain one.
# The thrown Daggers (707, 731, 745; BMP 2083, 2310, 1167) have no OJFF either, but take the dagger render.
DS2_SPRITES = {703: 2086, 732: 2311, 708: 2085, 735: 2085}

# DS damage-type bits (+2) -> IE damage type (0x1C of the extended header)
DS_BLUNT, DS_SLASH, DS_PIERCE = 0x08, 0x10, 0x20
IE_DAMAGE = {DS_PIERCE: 1, DS_BLUNT: 2, DS_SLASH: 3, DS_PIERCE | DS_BLUNT: 6, DS_PIERCE | DS_SLASH: 7,
             DS_SLASH | DS_BLUNT: 8, DS_PIERCE | DS_SLASH | DS_BLUNT: 7}
DAMAGE_WORD = {1: 'piercing', 2: 'crushing', 3: 'slashing', 6: 'piercing/crushing', 7: 'piercing/slashing',
               8: 'slashing/crushing'}

PRICELESS = (9999, 65000)                       # DS value for quest/plot items
# Identification (task item-identification): DS shows every item identified; the port hides what an enchantment
# adds (the +N, the only property the ITMs carry beyond the base item) until a store identifies it. LoreToID per
# plus, BG2-like; DS characters have no lore (IE_LORE stays 0: CRE base lore 0, an empty lorebon.2da), so only a
# store's Identify service (or a future spell) reveals them. Bonus-0 items keep LoreToID 0 and GemRB identifies
# them on creation. Equipped, an unidentified item gives its full bonuses (GemRB, as BG2: Inventory equip effects
# ignore the flag; only an ability header's IDReq needs it, and ours set none).
LORE_PER_PLUS = 25
# DS1 wizard scrolls (task ds1-scroll-learning-int): IT1R row 96; the RDFF record's quantity is the DS1 spell id
# (19 records 1400-1418, matching the cluebook's scroll list, p124). DS1 rule (manual p14, cluebook p124): only
# preservers use scrolls; clicking the spell icon adds the spell to the spellbook, or casts it if already known.
WIZARD_SCROLL = 96

# DS2 OBJEX row 77, RDFF 31000..31199. Names from SPIN for books still lacking a SPL.
DS2_BOOK_NAMES = {
    48: "Otiluke's Resilient Sphere", 49: "Psionic Damper", 78: "Reincarnation",
    81: "Tenser's Transformation", 87: "Mass Invisibility", 89: "Mordenkainen's Sword",
}
# DS1 psionic power items (task psionics-power-items; psionics.md "Items", 91F7:03D0): IT1R row 99, special 6, the
# quantity is the power's SPIN id (11 records 1419-1430). Read, one teaches its power at rank 1 or raises a known one
# a rank, and is used up. The port types them as potions (POTION, so the inventory offers Use) and lists them in
# DSPSITEM.2DA, which GUIINV.py's Use reads (DSPsionics.StudyItem). DS2 has none.
POWER_ITEM, POTION, POWER_TABLE = 99, 9, 'dspsitem'
PSI_IDS = range(139, 173)
# Fruit and potions (tasks difficulty-smarter-enemies-more-build, fruit-potion-other-spells): a one-charge item of the
# fruit/potion base type (DS1 IT1R row 60, DS2 'ALL ' row 9) casts the spell whose id is its record's quantity on its
# user, whatever the spell (spells.ITEM_SPELLS has the exe's rule; the guava's Poison poisons its eater). HEAL_SPELLS
# are the ones the Hideous enemies use (dscombat.HEAL_ITEMS). The prices follow the spell level in both games: DS1
# Pears 400 / 800 (Cure Light / Serious); DS2 400 / 800 / 1200 / 1400 (Cure Light / Serious / Critical, Heal).
FRUIT_ROW = {False: 60, True: 9}                # by "is DS2"
FRUIT_RDFF = {False: range(31017, 31041), True: range(31900, 32000)}   # the exe's own test
HEAL_SPELLS = {False: (72, 113), True: (118, 171, 195, 211)}
FULL_HEAL_FRUIT = {False: 249, True: 326}  # ITEM_SPELLS, no spell level or regular heal_text
# what the description says of the other spells (their effects at spells.ITEM_LEVEL), by spell name
USE_TEXT = {
    'Strength': '+1 to +6 Strength for 6 hours',
    'Bless': '+1 to hit and saves for 6 rounds',
    'Invisibility to Undead': 'undead cannot see the user for 6 rounds',
    'Aid': '+1 to hit and saves for 7 rounds, and 1 to 8 extra hit points',
    'Barkskin': 'Armor Class 5 and +1 to saves for 10 rounds',
    'Cure Blindness': 'ends blindness',
    'Cure Disease': 'ends disease',
    'Dispel Magic': 'ends the magic on the user',
    'Prayer': '+1 to hit and saves for 6 rounds',
    'Neutralize Poison': 'ends poison',
    'Poison': 'poisons the user, who dies in 10 rounds without a save or a cure',
    'Ironskin': 'stops the next 1 to 6 physical blows',
    'Restore hit points': 'heals all hit points',
    'Remove Fear': 'ends fear',
    'Find Traps': 'finds the traps nearby for 3 turns',
    'Magic Vestment': 'Armor Class 5 for 30 rounds',
    'Protection from Fire': 'half damage from fire for 6 turns',
    'Remove Paralysis': 'ends paralysis, holding and slowness',
    'Cloak of Bravery': 'ends fear and keeps it off',
    'Free Action': 'ends paralysis, holding and slowness and keeps them off for 6 turns',
    'Protection from Lightning': 'half damage from electricity for 6 turns',
    'Iron Skin': 'stops the next 21 physical blows',
}
# Charged items (task charged-magic-items): wands, rods, one-use scrolls, a necklace, three weapons. USE casts the spell
# whose id is the instance's effect byte (DS1 +0x0F `flags`, DS2 word +0x10 `mirror`; mostly the quantity too) at caster
# level 6 and takes a charge: DS1 91F7:03D0, DS2 file 0x99C0C-0x99DE7: target 0 or 7 lands on the user, any other is
# aimed; the item goes at 0. The exe offers USE (DS1 91F7:0000, DS2 0x99760-0x99834) for RDFF 30000-30999 (DS1
# 30029-30999) always, else for an id in the power table (DS1 <= 196, DS2 <= 328) and not on an item worn in the hands
# or as ammo or missile weapon (placement 5, 11, 12), nor on a worn one whose power helps. A weapon stays as a plain
# weapon at 0 charges (the port's choice: players report its loss as a bug, OpenDS known-bugs 2.3).
# CHARGE_TABLE tells GUIINV.py's Use the header: rows ITM -> HEADER (its index), KEEP (the charges it cannot use):
# 1 for a weapon, since GemRB refills a header found at 0 charges when a save loads (Interface::SanitizeCharges), so a
# weapon's header has one charge more than it can cast. DS2 317-320 are innate powers without a port (320, one past the
# catalogue, is the last record); the records of 321-328 are text behind the table; 329 gets no USE.
CHARGE_TABLE = 'dscharge'
CHARGE_ALWAYS = {False: range(30029, 31000), True: range(30000, 31000)}   # by "is DS2"
CHARGE_LAST = {False: 196, True: 328}
CHARGE_NOT_PLACED = (5, 11, 12)
FULL_HEAL = {False: 249, True: 326}                # not a spell: the user's hit points become the maximum
# Weapon effect ids (task missile-item-effect-ids). After each hit DSUN.EXE's hit routine casts the attack item's
# effect id - 1 (a castable: spell, psionic or innate power) at the creature hit, caster level 6, through the
# castable router: DS1 file 0x58B63 reads instance byte +0x0F (0x598:0x89, ids < 0xC4), DS2 file 0x5D20D the word
# +0x10 (0x608:0x89, ids < 0x148). Only powers with ai type 1 (data0 & 3, beneficial) also need a negative
# byte +0x14 / +0x16; none of these is. Nothing is spent: 0x580:0xDE afterwards copies byte +0x0F back into the
# quantity (rows without flag 0x02), which is why those records' quantity is the id. DS2's +1 Chatchka holds 199
# (Flame Strike) as quantity but 175 at +0x10, which the exe reads. game -> {id: (name, effects at caster level 6,
# the spell's level)}; ids that are not ported spells follow the DS text and the power record's damage word on the
# creature hit (an area spell's area is not kept).
# Melee weapons too (task weapon-effect-ids-melee): the damage routine (DS2 0x5CE80) reads the id from its item
# argument, the attack item 0x5D73B picked from the hand slots (the same item 0x98:0x3B1 takes the to-hit from), so
# every hand weapon, gloves included, but never the ammo: a bow's shot casts the bow's id, an arrow's id is never
# read. Not ported: DS2 168 Cloak of Bravery and 164 Strength of One are ai type 1, so they fire only from a
# weapon with a negative enchantment (+0x16), never from the +3 Jasmine and +3 Promere hammer; DS2 323 and 327 lie
# past the power table (RESOURCE.GFF 0x120E8 holds text there); DS1 ids >= 0xC4 are a no-op in the router
# (+1 Draketooth 250, +3 Dag's Dagger 255).
EFFECT_LEVEL = 6


def _cast(table, sid):
    """(name, effects(), level) of a ported castable `sid` of `table`, cast at EFFECT_LEVEL."""
    name, _kind, level, _rng, _levelled, effects = table[sid]
    return name, lambda: effects(EFFECT_LEVEL), level


def _vampiric():
    # IWDOpcodes VampiricTouch, mode 0. DamageFlags on opcode 12 require EE and add caster-level dice.
    return 'Vampiric Touch', lambda: [dict(op=0x1B3, p1=0, p2=0, n=EFFECT_LEVEL // 2, sides=6,
                                           timing=1, dur=0)], 3


def _weapon_sound(name, sound):
    # DS2 0x7E49B plays record +0x0F. No dice, condition or special handler for records 314-316
    # (0x656D6 and 0x66A41). Heartseeker (315) is ammo, so its power never fires.
    return name, lambda: [dict(op=174, p1=0, p2=0, timing=1, dur=0, res=sound, resist=0)], 0


def _burning_hands():   # 1d3 + 2 a level, fire, save vs spells for half (record 020903a1)
    return 'Burning Hands', lambda: [spells.dmg(1, 3, 2 * EFFECT_LEVEL, 'fire', 'spells')], 1


def _shocking_grasp():   # 1d8 + 1 a level, electricity, no save (record 010908a0)
    return 'Shocking Grasp', lambda: [spells.dmg(1, 8, EFFECT_LEVEL, 'electricity')], 1


WEAPON_EFFECTS = {
    'ds1': {121: ('Produce Fire', lambda: [spells.dmg(1, 4, 1, kind='fire')], 4),            # "2 to 5 pts"
            2: _burning_hands(), 11: _shocking_grasp(), 19: _cast(spells.SPELLS, 19),
            # DI30004 keeps its original Slow without DS2 condition 91's attack penalty.
            38: ('Slow', lambda: [spells.cond(40, (3 + EFFECT_LEVEL) * spells.ROUND)], 3),
            40: _vampiric(),           # Storm Ring's 46 (a ring) never hits
            73: _cast(spells.SPELLS, 73), 96: _cast(spells.SPELLS, 96), 120: _cast(spells.SPELLS, 120),
            139: _cast(spells.PSIONICS, 139)},
    'ds2': {19: _cast(spells.SPELLS, 19),  # Melf's Acid Arrow, same as DS1
            316: _weapon_sound('Rainbow sound', 'D2S013'), 317: _weapon_sound('Magma sound', 'D2S006'),
            33: _cast(spells.DS2_SPELLS, 33), 137: _cast(spells.DS2_SPELLS, 137),
            175: ('Focus Heat', lambda: [spells.dmg(2, 6, EFFECT_LEVEL, kind='fire')], 2),   # 2-12 + 1 a level
            2: _burning_hands(), 11: _shocking_grasp(), 37: _cast(spells.DS2_SPELLS, 37), 39: _vampiric(),
            64: _cast(spells.DS2_SPELLS, 64), 132: _cast(spells.DS2_SPELLS, 132),
            148: _cast(spells.DS2_SPELLS, 148), 180: _cast(spells.SPELLS, 120),              # Poison, as DS1's
            236: _cast(spells.PSIONICS, 139),                                                 # Detonate, as DS1's
            237: ('Disintegrate', lambda: spells.PSIONICS[140][5](EFFECT_LEVEL), 6)},  # as DS1's psionic: save
}                                                                                         # vs poison or 10 000
DS_CLASSES = ['Air Cleric', 'Earth Cleric', 'Fire Cleric', 'Water Cleric', 'Air Druid', 'Earth Druid',
              'Fire Druid', 'Water Druid', 'Fighter', 'Gladiator', 'Preserver', 'Psionicist', 'Ranger',
              'Thief', 'Defiler', 'Templar']    # legal_class bit order is unverified: kept raw in dsitems.2da


def itm_name(rdff):
    return f'DI{rdff:05d}'


def bam_name(bmp):
    return f'DIB{bmp}'


def ground_name(bmp):
    return f'DIG{bmp}'


class BaseType:
    """One IT1R row."""
    def __init__(self, idx, b):
        self.idx = idx
        self.equip, self.dmg_bits = b[0], b[2]
        self.weight10, = struct.unpack_from('<H', b, 4)
        self.material, self.placement, self.range, self.attacks = b[8], b[9], b[10], b[11]
        self.sides, self.dice = b[12], b[13]
        self.mod = struct.unpack_from('<b', b, 14)[0]
        self.flags = b[15]
        self.legal_class, = struct.unpack_from('<H', b, 16)
        self.base_ac = b[18]

    @property
    def scenery(self):
        return self.placement == 0 and self.weight10 >= 300

    @property
    def is_weapon(self):
        return bool(self.equip & 0x13) and self.dice > 0 and self.sides > 0


class DS2BaseType(BaseType):
    """One DS2 base type: a 15-byte row of OBJEX.GFF 'ALL ' 4 (ref/opends object-formats.md 4.3), the IT1R fields
    without the never-read ones: +0 equip, +1 damage bits, +2 weight (u8, tenths of a pound, mostly 0), +3 breakage
    threshold (255 unbreakable), +4 material, +5 placement, +6 range, +7 attacks, +8 sides, +9 dice, +10 bonus,
    +11 flags, +12 u16 legal class, +14 base AC."""
    def __init__(self, idx, b):
        self.idx = idx
        self.equip, self.dmg_bits, self.weight10, self.breakage = b[0], b[1], b[2], b[3]
        self.material, self.placement, self.range, self.attacks = b[4], b[5], b[6], b[7]
        self.sides, self.dice = b[8], b[9]
        self.mod = struct.unpack_from('<b', b, 10)[0]
        self.flags = b[11]
        self.legal_class, = struct.unpack_from('<H', b, 12)
        self.base_ac = struct.unpack_from('<b', b, 14)[0]

    @property
    def scenery(self):
        """DS2 weights are mostly 0, so DS1's weight rule cannot work. Unequippable rows that are furniture
        (material bit 0x20: door, bed, cabinet, shutters) or unbreakable containers (flag 0x08 and breakage 255:
        chest; the bag breaks, so it stays an item). Read off the 87 used rows (2026-12-03)."""
        return self.placement == 0 and bool(self.material & 0x20 or (self.flags & 0x08 and self.breakage == 0xFF))


def read_it1r(gpldata):
    d = gpldata.get('IT1R', 1)
    return [BaseType(i, d[i * 20:i * 20 + 20]) for i in range(len(d) // 20)]


def base_types(game):
    """The item base types: DS1 IT1R (GPLDATA.GFF), DS2 'ALL ' 4 (OBJEX.GFF; DS2 has no IT1R)."""
    if not getattr(game, 'ds2', False):
        return read_it1r(game.gpldata)
    d = game.objex.get('ALL ', 4)
    return [DS2BaseType(i, d[i * 15:i * 15 + 15]) for i in range(len(d) // 15)]


def load_records(path, game):
    """item_records.json. DS2: the 23-byte record's last byte (`flags`) is the enchantment, so it becomes `bonus`
    and the name gets the plus, as DS2 shows it (only special classes 5/6 carry 1-4; the default party's
    CHARSAVE.GFF items are +1 Longsword, +1 Gythka, +4 Dragonsbane..., ds2-captures.md "Default party",
    task ds2-default-party-start-state)."""
    import json
    recs = json.load(open(path, encoding='utf-8'))
    if getattr(game, 'ds2', False):
        for r in recs:
            r['bonus'] = r.get('flags', 0)
            if r['bonus'] > 0 and r.get('base_name'):
                r['name'] = f"+{r['bonus']} {r['base_name']}"
    return recs


def converted_ids(types, records):
    """Object ids of the item records that become ITMs (the translator's item references); types: base_types(), or
    DS1's GPLDATA.GFF for its IT1R."""
    if not isinstance(types, list):
        types = read_it1r(types)
    return {r['rdff'] for r in records if 0 <= r['item_index'] < len(types) and not types[r['item_index']].scenery}


def item_type(bt, name):
    n = name.lower()
    if bt.equip & 0x04:
        return SHIELD
    if bt.placement == 11:                                   # ammunition
        return BULLET if ('stone' in n or 'bullet' in n) else BOLT if ('bolt' in n or 'quarrel' in n) else ARROW
    if bt.placement == 12:                                   # missile weapon
        if 'dagger' in n:
            return DAGGER                                    # DS2's thrown Dagger
        if bt.dmg_bits & DS_BLUNT:
            return SLING
        # thrown: chatkcha, darts, net; DS2's Javelin and Chatchka rows lack the thrown bit, but every bow is two-handed
        if bt.equip & 0x10 or not bt.flags & 0x40:
            return DART
        return XBOW if 'crossbow' in n else BOW
    if bt.placement in PLACEMENT_TYPE:
        return PLACEMENT_TYPE[bt.placement]
    if bt.is_weapon:
        for frag, t in WEAPON_NAMES:
            if frag in n:
                return t
        if bt.dmg_bits & DS_BLUNT:
            return MACE
        return BGSWORD if bt.dice * bt.sides >= LONG_SWORD_DAMAGE else SMSWORD
    if 'wand' in n or n == 'rod':
        return WAND
    if 'scroll' in n:
        return SCROLL
    if n == 'bag':
        return BAG
    return MISC


def launcher_of(t):
    """The ammo type number of an ammo or launcher item type: 1 arrow (bow), 2 bolt (crossbow), 3 bullet (sling).
    Ammo headers store it as the launcher they need (0x10), and both store it as their arrow/bolt/bullet
    qualifier word (0x32-0x36), which GemRB's FindRangedProjectile matches between launcher and quiver."""
    return {ARROW: 1, BOLT: 2, BULLET: 3, BOW: 1, XBOW: 2, SLING: 3}.get(t, 0)


def uses_ammo(bt):
    """A launcher: a missile weapon with the ammo bit (IT1R / 'ALL ' 4 equip 0x08). Only the bows have it, in both
    games; slings (equip 0x02) are self-contained and neither game has bullets or bolts."""
    return bt.placement == 12 and bool(bt.equip & 0x08)


VOUCHER, VOUCHER_STACK = 'DI02960', 9999   # DS2 ore vouchers: Melody pays 10 or 20 a pound (GPL 76), one item there too


def quantity_counts(bt):
    """False for the missile weapons that do not stack: row flag 0x02 marks the ones that do (darts, thrown daggers;
    arrows too). On the others the record's quantity is an effect id, not a count: DS2 Javelin lightning 33 (the
    Lightning Bolt spell), Net 137, +1 Chatchka 199, DS1 +1 Chatkcha 121."""
    return bt.placement != 12 or bool(bt.flags & 0x02)


def made_count(types, rec):
    """The first charge word of an item made from record `rec` (carried, laid on the ground, or by CreateItem): how many
    of a stack (ammunition, darts and thrown daggers: row flag 0x02), else its charges. The quantity of anything else is
    its effect id: a DS2 one-use scroll with quantity 70 and 1 charge works once."""
    i = rec.get('item_index', -1)
    if 0 <= i < len(types) and types[i].placement in (11, 12) and types[i].flags & 0x02 and rec.get('quantity', 0) > 1:
        return rec['quantity']
    return rec.get('charges', 0)


def weapon_effect(bt, rec, ds2):
    """(name, packed on-hit features) of a hand weapon (melee, thrown or self-contained missile weapon, gloves) that
    carries a ported effect id (WEAPON_EFFECTS), or None. Only the launcher counts, never ammo.
    The features target the creature hit (preset target)."""
    if bt.placement == 11 or not (bt.is_weapon or bt.placement == 12):
        return None
    hit = WEAPON_EFFECTS['ds2' if ds2 else 'ds1'].get(effect_id(rec, ds2))
    if hit is None:
        return None
    name, effects, level = hit
    return name, [spells.feature(e, level) for e in effects()]


def launcher_dice(types, records):
    """{ammo number: (sides, dice, damage bits)} of the launchers that fire it. A shot's damage dice are the
    launcher's: DSUN's damage routine (DS2 ovr4 file 0x5CE80) reads sides/dice/bonus from the one item type it is
    given, the attack item, which for a missile attack is the hand item (0x5D73B; DS1 612E:234A), never the ammo.
    GemRB rolls the ammo header's dice, so the ammo header carries the launcher's (every bow is 1d8)."""
    out = {}
    for r in records:
        bt = types[r['item_index']] if 0 <= r['item_index'] < len(types) else None
        if bt is None or bt.scenery or not uses_ammo(bt) or not bt.is_weapon:
            continue
        n = launcher_of(item_type(bt, r['name'] or r['base_name'] or ''))
        out.setdefault(n, (bt.sides, bt.dice, bt.dmg_bits))
        assert out[n][:2] == (bt.sides, bt.dice), f'launchers of ammo {n} differ in dice: {r["name"]}'
    return out


def icon_frame(chunk):
    """World sprite frame 0 -> 32x32 uint8 image, the sprite at its centre."""
    f = dsimg.decode_object(chunk, 0)
    img = np.frombuffer(bytes(f.px), np.uint8).reshape(f.h, f.w)
    big = max(f.w, f.h)
    k = max(1, min(4, 32 // big)) if big else 1
    if big * k > 32:                                         # larger than the slot: nearest downscale
        ys = (np.arange(min(32, f.h * 32 // big)) * big // 32).clip(0, f.h - 1)
        xs = (np.arange(min(32, f.w * 32 // big)) * big // 32).clip(0, f.w - 1)
        img = img[ys][:, xs]
    else:
        img = np.kron(img, np.ones((k, k), np.uint8))
    out = np.zeros((32, 32), np.uint8)
    h, w = img.shape
    y0, x0 = (32 - h) // 2, (32 - w) // 2
    out[y0:y0 + h, x0:x0 + w] = img
    return out


def external_effect(feature):
    """Expand a spells.feature V1 block into a standalone EFF V2 for SetRangedEffect."""
    op, target, power, p1, p2, timing, resist, duration, high, low, res, *tail = struct.unpack(
        '<HBBiiBBIBB8siiiiI', feature)
    data = struct.pack('<8s8sIIIiiIIHH8siiiiI16xI', b'EFF V2.0', b'EFF V2.0', op, target, power,
                       p1, p2, timing, duration, high, low, res, *tail, resist)
    return data.ljust(0x110, b'\0')


def effect(opcode, p1=0, p2=0, timing=2, target=1, duration=0, res=''):
    """Feature block (0x30 bytes): self-targeted, while equipped by default."""
    return struct.pack('<HBBIIBBIBB8sIIII', opcode, target, 0, p1 & 0xFFFFFFFF, p2, timing, 0, duration,
                       100, 0, F.resref(res), 0, 0, 0, 0) + b'\0' * 4


def scroll_spell(game, rec):
    """The DS1 spell id a wizard scroll teaches, or None (DS2, not a wizard scroll, or no converted SPL yet)."""
    if getattr(game, 'ds2', False) or rec['item_index'] != WIZARD_SCROLL:
        return None
    sid = rec['quantity']
    return sid if sid in spells.SPELLS and spells.SPELLS[sid][1] == spells.WIZARD else None


def power_item(game, rec):
    """The DS1 psionic power id a power item teaches, or None."""
    if getattr(game, 'ds2', False) or rec['item_index'] != POWER_ITEM or rec['quantity'] not in PSI_IDS:
        return None
    return rec['quantity']


def power_header(pid, icon):
    """The Use header of a power item: on the user (GUIINV.py handles the inventory's Use itself; a raw use gives
    the power, opcode 171) once, then the item vanishes."""
    use = bytearray(ext_header(3, 3, 1, 0, 0, 0, 0, 0, 0, 0, icon=icon, proj=1))
    use[0x0C] = 5                                            # the user
    struct.pack_into('<HH', use, 0x22, 1, 1)                 # 1 charge, the item vanishes when used
    return bytes(use), [effect(171, 0, 0, timing=1, target=1, res=f'DSPS{pid}')]


def heal_item(rec, ds2):
    """The healing spell id a fruit or potion gives its user, or None."""
    if (rec['item_index'] == FRUIT_ROW[ds2] and rec['charges'] == 1
            and rec['quantity'] in (*HEAL_SPELLS[ds2], FULL_HEAL_FRUIT[ds2])):
        return rec['quantity']
    return None


def heal_spell(sid, ds2):
    """(name, level, effects) of healing spell sid."""
    name, _, level, _, _, effects = spells.GAMES['ds2' if ds2 else 'ds1'][0][sid]
    return name, level, effects(2 * level - 1)


def fruit_spell(rec, ds2):
    """The spell id a fruit or potion casts on its user, or None (not one, or its spell does nothing to the user)."""
    if rec['item_index'] != FRUIT_ROW[ds2] or rec['charges'] != 1 or rec['rdff'] not in FRUIT_RDFF[ds2]:
        return None
    game, sid = 'ds2' if ds2 else 'ds1', rec['quantity']
    if spells.item_spl(sid, game):
        return sid
    assert sid in spells.ITEM_NO_EFFECT[game], f'{game} fruit or potion {rec["rdff"]}: spell {sid} is not ported'
    return None


def fruit_header(sid, ds2, icon):
    """The Use header of a fruit or potion: its spell on the user alone at level 6 (opcode 326 applies the SPL without
    its projectile, so an area spell reaches nobody else, and the header for its power as the level), once, then the
    item vanishes."""
    use = bytearray(ext_header(3, 3, 1, 0, 0, 0, 0, 0, 0, 0, icon=icon, proj=1, charges=1, depletion=1))
    use[0x0C] = 5                                            # the user
    res = spells.item_spl(sid, 'ds2' if ds2 else 'ds1')
    return bytes(use), [spells.feature(spells.apply_if(spells.SPLPROT_ANY, 0, res), spells.ITEM_LEVEL)]


def fruit_text(sid, ds2):
    """The description line of a fruit or potion."""
    game = 'ds2' if ds2 else 'ds1'
    if sid in HEAL_SPELLS[ds2]:
        return heal_text(sid, ds2)
    name = (spells.ITEM_SPELLS[game].get(sid) or spells.GAMES[game][0][sid])[0]
    return f'Use: {USE_TEXT[name]} ({name}); used up'


def effect_id(rec, ds2):
    """The spell or power id of an item instance (what USE and a weapon's hit cast), 0 for none."""
    return rec.get('mirror' if ds2 else 'flags') or 0


def charged_id(bt, rec):
    """The spell id that USE on a charged item casts in the exe, or None (no charges, no USE, or a kind with its own
    rule: DS1's learnt scrolls and power items, fruit and potions)."""
    ds2 = isinstance(bt, DS2BaseType)
    if bt is None or bt.scenery or rec['charges'] <= 0 or rec['item_index'] == FRUIT_ROW[ds2]:
        return None
    if not ds2 and rec['item_index'] in (WIZARD_SCROLL, POWER_ITEM):
        return None
    sid = effect_id(rec, ds2)
    if rec['rdff'] not in CHARGE_ALWAYS[ds2] and (sid > CHARGE_LAST[ds2] or bt.placement in CHARGE_NOT_PLACED):
        return None
    return sid or None


def stays_empty(bt):
    """A charged weapon stays, as a plain weapon, when its charges are gone."""
    return bt.is_weapon or bt.placement == 12


def charged_header(bt, rec, icon):
    """(extended header, [effects]) of a charged item's Use, or None: not one, or the port has no such spell."""
    sid, ds2 = charged_id(bt, rec), isinstance(bt, DS2BaseType)
    if sid is None:
        return None
    keep = stays_empty(bt)
    # depletion 1: the item vanishes with its last charge, which `keep` holds back for a weapon. Not 0 for a weapon:
    # GemRB 0.9.6 (Interface::SanitizeCharges) fills only a depleting header of an item a script gives with 0 charges
    charges, depletion = rec['charges'] + keep, 1
    if sid == FULL_HEAL[ds2]:
        head, fx = fruit_header(sid, ds2, icon)
        return head[:0x22] + struct.pack('<HH', charges, depletion) + head[0x26:], fx
    spell = spells.castable(sid, 'ds2' if ds2 else 'ds1')
    if spell is None:
        return None
    res, target, rng = spell
    if target == 5 and bt.placement:                                  # worn, and its spell helps: no USE
        return None
    head = bytearray(ext_header(3, 3, rng, 0, 0, 0, 0, 0, 0, 0, icon=icon, proj=1, charges=charges,
                                depletion=depletion))
    head[0x0C] = target
    # opcode 146 (148 at a point), mode 2: at once, at caster level param1 (mode 1 would take GemRB's item level, 10)
    return bytes(head), [effect(148 if target == 4 else 146, spells.ITEM_LEVEL, 2, timing=1, target=2, res=res)]


def charged_text(sid, ds2):
    """The description line of a charged item."""
    if sid == FULL_HEAL[ds2]:
        return 'Use: heals all hit points'
    return f'Use: casts {spells.castable_name(sid, "ds2" if ds2 else "ds1")} (caster level {spells.ITEM_LEVEL})'


def heal_text(sid, ds2):
    """The description line of a healing fruit or potion."""
    name, _, fx = heal_spell(sid, ds2)
    n, sides, bonus = next((e['n'], e['sides'], e['p1']) for e in fx if e['op'] == 17)
    amount = f'{n + bonus} to {n * sides + bonus}' if n else 'all'
    return f'Use: heals {amount} hit points ({name}); used up'


def book_headers(sid, icon):
    """Read uses the second header. Leave the first inert so a book cannot cast like a scroll."""
    blank = ext_header(0, 0, 1, 0, 0, 0, 0, 0, 0, 0, icon=icon, proj=1)
    learn = bytearray(ext_header(3, 0, 1, 0, 0, 0, 0, 0, 0, 0, icon=icon, proj=1))
    learn[0x0C] = 5
    return [(blank, []), (bytes(learn), [effect(147, 0, 0, timing=1, target=1, res=spells.resref(sid))])]


def scroll_headers(sid, icon):
    """[cast, learn] extended headers of a wizard scroll. GemRB offers Read (InventoryCommon.ReadItemWindow)
    only when the 2nd header's first effect is opcode 147 (GemRB_GetItem CAN_READ); the 1st casts the spell
    once (opcode 146, or 148 at a point for an area spell) and the scroll vanishes (charges 1, depletion 1)."""
    res = spells.resref(sid)
    area = sid in spells.AREA
    cast = bytearray(ext_header(3, 3, spells.ie_range(sid, 2 * spells.SPELLS[sid][2] - 1), 0, 0, 0, 0, 0, 0, 0,
                                icon=icon, proj=1))
    cast[0x0C] = 4 if area else 5 if sid in spells.SELF else 1   # target: a point, the reader, or a living actor
    struct.pack_into('<HH', cast, 0x22, 1, 1)                # 1 charge, the item vanishes when used
    learn = bytearray(ext_header(3, 0, 1, 0, 0, 0, 0, 0, 0, 0, icon=icon, proj=1))
    learn[0x0C] = 5                                          # caster
    return [(bytes(cast), [effect(148 if area else 146, 0, 1, timing=1, target=2, res=res)]),
            (bytes(learn), [effect(147, 0, 0, timing=1, target=1, res=res)])]


def overlay_code(itype, name):
    """The ITM animation code: its type's, or '' for an item no overlay fits (NO_OVERLAY)."""
    return '' if any(frag in name.lower() for frag in NO_OVERLAY) else ITM_CODE.get(itype, '')


def gear_colours(itype, name):
    """Equip effects colouring the item's overlay part (GEAR_PART): its metal role by material, its leather role
    brown. [] for an item without an animation code."""
    if not overlay_code(itype, name) or itype not in ANIM_CODE:
        return []
    part = GEAR_PART.get(itype, 0x10)
    return [effect(7, metal_row(name), part | METAL_ROLE), effect(7, WOOD, part | LEATHER_ROLE)]


def metal_row(name):
    low = name.lower()
    return next((row for frag, row in GEAR_MATERIAL if frag in low), STEEL)


# Rendered icons (items3d-icons): art/items3d/index.json {gear model: [looks]}; a look is the metal-role colour
# (render_items.VARIANTS) or 'own' for a model without a metal-role material. A build input (buildstamp.INPUTS).
ITEM3D = os.path.join(paths.CHECKOUT, 'art', 'items3d')
CODE_GEAR = {code: gear for gear, code in sprite3d.GEAR.items()}
ROW_LOOK = {STEEL: 'steel', BONE: 'bone', WOOD: 'wood'}
_LOOKS = None


def gear_look(itype, name):
    """(gear model, look) whose renders draw this item, or None (no model, or NO_MODEL: it keeps its DS icon)."""
    global _LOOKS
    if any(frag in name.lower() for frag in NO_MODEL):
        return None
    if _LOOKS is None:
        idx = os.path.join(ITEM3D, 'index.json')
        _LOOKS = json.load(open(idx, encoding='utf-8')) if os.path.isfile(idx) else {}
    gear = CODE_GEAR.get(ANIM_CODE.get(itype))
    looks = _LOOKS.get(gear)
    if not looks:
        return None
    return gear, 'own' if looks == ['own'] else ROW_LOOK[metal_row(name)]


def render_frame(png, centre):
    """A rendered RGBA png -> (uint8 image, cx, cy), palette): its own 255 colours from 1, alpha < 50% -> index 0.
    centre: the frame's centre is its anchor (a ground icon) instead of 0, 0 (an inventory icon)."""
    from PIL import Image
    im = Image.open(png).convert('RGBA')
    a = np.asarray(im)
    solid = a[..., 3] >= 128
    rgb = a[..., :3].copy()
    rgb[~solid] = rgb[solid][0] if solid.any() else 0          # transparent pixels take no palette entry
    q = Image.fromarray(rgb).quantize(colors=255, method=Image.Quantize.MEDIANCUT)
    img = np.where(solid, np.asarray(q, np.uint8) + 1, 0).astype(np.uint8)
    flat = q.getpalette()[:255 * 3]
    pal = [(0, 0, 0)] + [tuple(flat[i:i + 3]) for i in range(0, len(flat), 3)]
    pal += [(0, 0, 0)] * (256 - len(pal))
    h, w = img.shape
    return (img, w // 2, h // 2) if centre else (img, 0, 0), pal


def write_render_bams(out_dir, gear, look):
    """DIX/DIY<code><look letter>.BAM from the gear model's renders -> (inventory resref, ground resref)."""
    tag = sprite3d.GEAR[gear] + look[0].upper()
    inv, ground = 'DIX' + tag, 'DIY' + tag
    for res, png, centre in ((inv, f'{gear}_{look}.png', False), (ground, f'{gear}_{look}_ground.png', True)):
        frame, pal = render_frame(os.path.join(ITEM3D, png), centre)
        open(os.path.join(out_dir, res + '.BAM'), 'wb').write(F.write_bam([frame, frame], [[0, 1]], pal))
    return inv, ground


def ext_header(kind, location, rng, sides, dice, thac0, dmg_bonus, dmg_type, launcher, flags, nfeat=0, ifeat=0,
               icon=b'', proj=None, qualifier=None, charges=0, depletion=0):
    """Extended header (0x38 bytes). launcher: the launcher an ammo header needs (0x10); qualifier: the
    arrow/bolt/bullet word set (1/2/3; default = launcher). A launcher (kind 4) needs its qualifier: GemRB 0.9.5
    ITMImporter turns none on a bow header into bolts (PST's Nordom hack)."""
    if qualifier is None:
        qualifier = launcher
    if proj is None:
        # 1 = no projectile; a missile fires the port's weapon projectile (projectl.ids value + 1), not row 1
        proj = 1 if kind == 1 else spells.WEAPON_PRO[1] + 1
    h = struct.pack('<BBBB8sBBHBBBBhBBBBhHHHHHIH', kind, 0, location, 0, icon, 1 if kind != 4 else 1, 0,
                    max(1, rng), launcher, 0, 0, 0, thac0, sides, 0, dice, 0, dmg_bonus, dmg_type, nfeat, ifeat,
                    charges, depletion, flags, proj)
    h += struct.pack('<HHH', 34, 33, 33)                     # melee animation % overhand/backhand/thrust
    h += struct.pack('<HHH', 1 if qualifier == 1 else 0, 1 if qualifier == 2 else 0, 1 if qualifier == 3 else 0)
    assert len(h) == 0x38, len(h)
    return h


def write_itm(name_ref, desc_ref, itype, flags, price, icon, weight, enchant, exts, equip_fx, stack=1,
              unid=None, lore=0, usability=0, ground=None, code=None):
    """exts: list of (ext_header_bytes_without_feature_fields, [effects]) already packed; equip_fx: [effects].
    unid: (name_ref, desc_ref) shown while the item is unidentified (default: the identified ones); lore: the
    LoreToID (0: GemRB identifies the item when it is created, Interface::SanitizeItem). ground: the ground icon
    (default: icon). code: the animation code (default: the type's)."""
    hdr_len = 0x72
    ext_off = hdr_len
    fx_off = ext_off + 0x38 * len(exts)
    unid_name, unid_desc = unid or (name_ref, desc_ref)
    hdr = bytearray(hdr_len)
    hdr[0:8] = b'ITM V1  '
    struct.pack_into('<II8sIHI2s', hdr, 8, unid_name, name_ref, b'', flags, itype, usability,
                     (ITM_CODE.get(itype, '') if code is None else code).encode())
    hdr[0x31] = PROF_STAT.get(itype, 254 if itype == FIST else 0)    # 254: hand to hand, always proficient
    struct.pack_into('<I', hdr, 0x34, price)
    struct.pack_into('<H8sH8sIII8sI', hdr, 0x38, stack, F.resref(icon), lore, F.resref(ground or icon), weight,
                     unid_desc, desc_ref, F.resref(icon), enchant)
    struct.pack_into('<IHIHH', hdr, 0x64, ext_off, len(exts), fx_off, 0, len(equip_fx))
    fx = b''.join(equip_fx)
    body = b''
    n = len(equip_fx)
    for h, efx in exts:
        h = bytearray(h)
        struct.pack_into('<HH', h, 0x1E, len(efx), n)
        n += len(efx)
        body += bytes(h)
        fx += b''.join(efx)
    return bytes(hdr) + body + fx


def describe(bt, itype, dmg_type, rec, weight_lb, ac, scroll_sid=None, on_hit=None):
    """on_hit: the name of the weapon's effect (weapon_effect); a Net has it and no damage dice."""
    lines = []
    if scroll_sid is not None:
        sname, _, slvl = spells.SPELLS[scroll_sid][:3]
        lines.append(f'Spell: {sname} (Level {slvl} Wizard)')
        lines.append('Usable only by: Preserver')
    if bt.placement == 11 and launcher_of(itype):          # ammo: a shot uses the launcher's damage (launcher_dice)
        lines.append({ARROW: 'Ammunition for: Bow', BOLT: 'Ammunition for: Crossbow',
                      BULLET: 'Ammunition for: Sling'}[itype] + " (the launcher's damage)")
    elif bt.is_weapon or on_hit:
        bonus = bt.mod + rec['bonus'] + material_damage(bt, rec)
        if bt.is_weapon:
            lines.append(f'Damage: {bt.dice}d{bt.sides}' + (f'{bonus:+d}' if bonus else '')
                         + (f' ({DAMAGE_WORD[dmg_type]})' if dmg_type in DAMAGE_WORD else ''))
        if on_hit:
            lines.append(f'On hit: {on_hit}')
        if bt.attacks:
            lines.append(f'Attacks per round: {bt.attacks / 2:g}')
        if bt.placement in (11, 12) or bt.equip & 0x10:
            lines.append(missilerange.text(rec['base_name']))
        if bt.flags & 0x40:
            lines.append('Two-handed')
    if ac:
        lines.append(f'Armor class bonus: {ac}')
    lines.append(f'Weight: {weight_lb:g} lb')
    if rec['value'] in PRICELESS:
        lines.append('Cannot be sold')
    return '\n'.join(lines)


WEAPON_WORD = 9                                    # CRE slot word of the first weapon slot (slottype.2da row 10)
# A creature's missile weapon, unequipped until DSCOMBAT shoots (dscombat.missile_blocks tests these slots): a launcher in
# the second weapon slot, a self-contained one (sling, chatkcha, thrown dagger) in the third; arrows in the quiver.
LAUNCHER_WORD, THROWN_WORD, QUIVER_WORDS = 10, 11, (13, 14, 15)     # slottype.2da rows 11, 12, 14-16

METAL = 4                                          # IT1R +8 material: 0 wooden, 1 bone, 2 stone, 3 obsidian, 4 metal
MATERIAL_DAMAGE = {0: -2, 1: -1, 2: -1, 3: -1}     # 6868:0489, by material & 0x0F
MATERIAL_TO_HIT = {0: -3, 1: -1, 2: -2, 3: -2}     # 6868:0411, by material & 0x0F


# Weapon breakage (difficulty-gear-degradation-build; DS box set Rules Book p. 51, Revised Campaign Setting p. 54): a
# hit for maximum damage breaks a wood, bone, stone or obsidian weapon 1 time in 20. Hard and Hideous only. Eligible:
# a non-magical melee weapon (equip bit 1, `is_melee`) of material 0-3 (the low six bits: DS1 clubs and staves carry
# 128 = wood + bit 7, DS2's club 64; ref/opends object-formats.md has no meaning for bits 6-7), not DS2-unbreakable
# (breakage 255), not Broken Weapon itself. Launchers, thrown items, ammunition and armour never break (user).
# GemRB effects cannot see the damage roll, so each eligible melee header gets one on-hit effect, target self (the
# wielder, Item::GetEffectBlock): opcode 282 SCRIPTINGSTATE<BREAK_STATE+1> = 1 for BREAK_FLAG_SECONDS. DSWeaponBreak.py
# counts these effects per PC (GemRB.CountEffects, source = the weapon) and rolls 1 in BREAK_ROLL x sides^dice per hit.
BREAKABLE_MATERIALS = (0, 1, 2, 3)                 # wooden, bone, stone, obsidian
BREAK_STATE = 9                                    # SCRIPTINGSTATE10 (spells.PSI_MARK uses 0-5)
BREAK_FLAG_SECONDS = 3
BREAK_ROLL = 20                                    # 1 on 1d20
BROKEN_WEAPON = {False: 1210, True: 13999}         # ds2 -> the game's Broken Weapon record
BREAK_TABLE = 'dsbreak'
BREAK_MESSAGE = "<DSBRKPC>'s <DSBRKITEM> shatters!"

# DS1 refuses an item move that would take the receiving PC's load above their STR max press (task ds-carry-refusal;
# DSUN.EXE module 24, DGROUP 0x19b0). GemRB has no such check and GUIScript cannot read an item's weight, so
# dscarry.2da gives DSCarry.py each item's ITM weight (the one IE_ENCUMBRANCE sums) and the message strref.
CARRY_TABLE = 'dscarry'
CARRY_MESSAGE = 'Too heavy a load to carry'


def breakable(bt, rec, ds2):
    """True for a weapon the breakage rule covers (see BREAKABLE_MATERIALS)."""
    return (bt.equip & 0x01 and is_melee(bt) and bt.material & 0x3F in BREAKABLE_MATERIALS
            and not (rec['special'] == 6 or rec['bonus'] > 0) and getattr(bt, 'breakage', 0) != 0xFF
            and rec['item_index'] not in BROKEN_WEAPON_TYPES[ds2])


# base types named "Broken Weapon": DS1 IT1R rows 107 (record 1210) and 93 (13000), DS2 OBJEX row 21 (13999)
BROKEN_WEAPON_TYPES = {False: (93, 107), True: (21,)}


def break_odds(bt):
    """N of the 1-in-N chance per hit: 1 in 20 of a maximum-damage hit, which is 1 in sides^dice."""
    return BREAK_ROLL * bt.sides ** bt.dice


def _material_penalty(table, bt, rec):
    """DS1's non-metal weapon penalties (6868:0411 to-hit, 6868:0489 damage; both return 0 when the IT1R material
    byte has 0x80 (clubs and staves carry 128) or the item record's bonus (+0x14) is not 0, else look up
    material & 0x0F, 4 and up none: material 64 (Broken Weapon, Quicksilver Glove) counts as wooden). DS2 has
    the same two functions with the same tables (resident file 0x1D401 to-hit, 0x1D47B damage; called as
    0x98:0x3B1 / 0x98:0x42B): base-type row +4 material, and the guard reads the item record's enchantment byte
    (+0x16, our DS2 `bonus`), task ds2-weapon-to-hit-rule."""
    if bt.material & 0x80 or rec.get('bonus', 0):
        return 0
    return table.get(bt.material & 0x0F, 0)


def material_damage(bt, rec):
    """Damage penalty (6868:0489). Captures 009/012: Gerakis's long sword 1.5x1D8+11 beside his club +12 at
    STR 24 (+12)."""
    return _material_penalty(MATERIAL_DAMAGE, bt, rec)


def material_to_hit(bt, rec):
    """To-hit penalty (6868:0411, called through stub 41f1:004D by 612E:1359, which adds it to the item bonus
    and takes the sum off the target number)."""
    return _material_penalty(MATERIAL_TO_HIT, bt, rec)


def weapon_to_hit(bt, rec):
    """An ITM header's to-hit. DS1 (612E:1359): the item bonus + the material penalty; the IT1R damage bonus
    (+0x0E, `bt.mod`) is not in it. DS2 the same (ovr4 file 0x5C758-0x5C77A: enchantment +0x16 + material
    to-hit, taken off THAC0 at 0x5C9F8); its base-type bonus (+10, `bt.mod`) is damage only (0x5CF23, the hit
    roll's damage part, with the enchantment and 0x98:0x42B)."""
    return rec['bonus'] + material_to_hit(bt, rec)


def is_melee(bt):
    return bt.is_weapon and bt.placement not in (11, 12) and bt.range <= 1


def melee_score(bt, rec):
    """How much DS's AI likes a melee weapon (612E:0350): dice x sides + 2 x damage bonus + 4 x item bonus, + 10 if
    magic (a metal weapon counts as magic), + 3 x the material's damage penalty. Strength and attacks per round are
    the same for every weapon of one creature, so they are left out."""
    magic = rec.get('bonus', 0) > 0 or rec.get('special') == 6 or bt.material == METAL
    return (bt.dice * bt.sides + 2 * bt.mod + 4 * rec.get('bonus', 0) + (10 if magic else 0)
            + 3 * material_damage(bt, rec))


def is_missile(bt):
    """A missile weapon DS's AI shoots with (6466:0AE8 finds it in slot 2, 612E:0350 wants range > 1): not DS2's Net (no
    dice) and Javelin (range 1)."""
    return bt.is_weapon and bt.placement == 12 and bt.range > 1


def missile_score(bt, rec):
    """melee_score's missile side (612E:0350): no material penalty, times the base type's rate (IT1R +0x0B)."""
    magic = rec.get('bonus', 0) > 0 or rec.get('special') == 6 or bt.material == METAL
    return (bt.dice * bt.sides + 2 * bt.mod + 4 * rec.get('bonus', 0) + (10 if magic else 0)) * max(1, bt.attacks)


def armour_ac(bt, rec):
    """The AC a worn piece takes off (612E:2113): armour (IT1R flag 0x80) or a shield (equip bit 4)."""
    return (bt.base_ac + rec.get('bonus', 0)) if (bt.flags & 0x80 or bt.equip & 0x04) else 0


def natural_attack(attacks):
    """One melee weapon for a creature's DS natural attacks [{halves, dice, sides, bonus}]: the dice of the attack
    used most, the bonus set so the mean damage per attack matches the mix. Returns (dice, sides, bonus, halves)."""
    atk = [a for a in attacks if a['halves'] and a['dice'] and a['sides']]
    if not atk:
        return None
    halves = sum(a['halves'] for a in atk)
    main = max(atk, key=lambda a: a['halves'])
    mean = sum(a['halves'] * (a['dice'] * (a['sides'] + 1) / 2 + a['bonus']) for a in atk) / halves
    bonus = round(mean - main['dice'] * (main['sides'] + 1) / 2)
    return main['dice'], main['sides'], bonus, halves


def natural_weapon(out_dir, strref, dice, sides, bonus, done, on_hit=None):
    """Write (once) the undroppable natural-attack ITM DN<dice><sides><bonus>[<tag>] and return its resref.
    on_hit: (tag, names, packed effects) of a DS2 special-attack code (actors.on_hit_effects): the effects
    apply to the creature hit; tag is one character, the code."""
    tag, names, fx = on_hit or ('', (), [])
    res = f'DN{dice:X}{sides:02X}{bonus & 0xFF:02X}{tag}'
    if res not in done:
        text = f'Natural attack\n\nDamage: {dice}d{sides}' + (f' {bonus:+d}' if bonus else '')
        if names:
            text += '\nOn hit: ' + ', '.join(names)
        ex = ext_header(1, 1, 1, sides, dice, 0, bonus, 2, 0, 1)    # melee, crushing, add strength bonus
        itm = write_itm(strref('Natural attack'), strref(text), FIST, 0, 0, '', 0, 0, [(ex, list(fx))], [])
        open(os.path.join(out_dir, res + '.ITM'), 'wb').write(itm)
        done[res] = (dice, sides, bonus, tuple(fx))
    assert done[res][3:] in ((), (tuple(fx),)), f'{res}: one tag, two on-hit effect sets'
    return res


def convert(game, records, out_dir, strref, report=None, pals=None):
    """Write the ITMs and icon BAMs. Returns ({rdff: resref} for the converted records, icon BAMs written).
    report: a json path listing the items whose type has no gear model, so they keep the DS icon.
    pals: DS2's spawnpal.Palettes, for the icons whose slots the UI palette leaves magenta."""
    types = base_types(game)
    o = game.objex
    done, icons, rows = {}, set(), []
    ds2 = bool(getattr(game, 'ds2', False))
    renders, kept = {}, []                                   # (gear, look) -> (inventory, ground); DS icon kept
    breaks = {}                                              # breakable weapon resref -> 1-in-N per hit
    ranged = {}                                              # thrown or launcher resref -> base name
    weights = {}                                             # item resref -> ITM weight (lb)
    powers = {}                                              # power item resref -> DSPS<id> (DSPSITEM.2DA)
    charged, unported = {}, []                               # resref -> (header, KEEP); no such spell in the port
    shot = launcher_dice(types, records)
    for rec in records:
        bt = types[rec['item_index']] if 0 <= rec['item_index'] < len(types) else None
        if bt is None or bt.scenery:
            continue
        rdff, name = rec['rdff'], rec['name'] or rec['base_name'] or f'Item {rec["rdff"]}'
        if rdff not in o.types['OJFF']:                      # DS2: some records have no sprite (703 Darts)
            bmp = DS2_SPRITES.get(rdff) if ds2 else None
            icon = bam_name(bmp) if bmp else ''
        else:
            bmp, = struct.unpack_from('<H', o.get('OJFF', rdff), 12)
            icon = bam_name(bmp)
        itype = item_type(bt, name)
        look = gear_look(itype, name)
        ground = None
        if look:
            if look not in renders:
                renders[look] = write_render_bams(out_dir, *look)
            icon, ground = renders[look]
        else:
            ground = ground_name(bmp) if bmp else None
            kept.append({'itm': itm_name(rdff), 'name': name, 'type': itype})
            if bmp is not None and bmp not in icons:
                img = icon_frame(o.get('BMP ', bmp))
                pal = pals.icon(rdff, bmp) if pals else game.default_pal
                for res, cx, cy in ((icon, 0, 0), (ground, img.shape[1] // 2, img.shape[0] // 2)):
                    frame = (img, cx, cy)
                    open(os.path.join(out_dir, res + '.BAM'), 'wb').write(F.write_bam([frame, frame], [[0, 1]], pal))
                icons.add(bmp)
        sid = scroll_spell(game, rec)
        book = rec['quantity'] if ds2 and rec['item_index'] == 77 and 31000 <= rdff < 31200 else 0
        if book:
            itype = SCROLL
        if not getattr(game, 'ds2', False) and rec['item_index'] == WIZARD_SCROLL:
            itype = SCROLL                                   # record 1417 is named "Wall of Fog"
        pid = power_item(game, rec)
        fruit = fruit_spell(rec, ds2)
        if pid is not None or fruit is not None:
            itype = POTION
        weight10 = bt.weight10
        weight_lb = round(weight10 / 10, 1)
        priceless = rec['value'] in PRICELESS
        flags = 0x4 | 0x8                                    # droppable, displayable
        if priceless:
            flags |= 0x1                                     # critical item
        if bt.flags & 0x40:
            flags |= 0x2                                     # two-handed
        if rec['special'] == 6 or rec['bonus'] > 0:
            flags |= 0x40                                    # magical
        dmg_type = IE_DAMAGE.get(bt.dmg_bits & (DS_BLUNT | DS_SLASH | DS_PIERCE), 0)
        exts = []
        launcher = launcher_of(itype)
        ammo = bt.placement == 11 and launcher in shot       # DS1 ammo has no weapon bits, DS2's has 0x02
        hit_fx = []
        on_hit = weapon_effect(bt, rec, ds2)                 # the Net: no dice, only its effect
        if bt.is_weapon or ammo or on_hit:
            # a shot's to-hit and damage are the launcher's only (DS1 612E:1359, DS2 ovr4 0x5C6FA / 0x5CE80: the
            # attack item is the hand slot's; the ammo, found by 612E:1FCF / ovr4 0x5D3BA, sets only the magic
            # level): ammo gets no to-hit or damage bonus, and the launcher's dice (GemRB rolls the ammo header's
            # and adds the launcher header's bonuses)
            hit = 0 if ammo else weapon_to_hit(bt, rec)
            bonus = max(0, hit)                              # 0.9.5 reads the header's THAC0 bonus unsigned
            hit_fx = [effect(54, hit, 0)] if hit < 0 else [] # a penalty: to-hit while wielded (AddSlotEffects)
            if ds2 and not ammo and rec['bonus']:
                assert rec['bonus'] in spells.SHELL_BONUSES
                hit_fx.append(effect(282, rec['bonus'], spells.SHELL_WEAPON))
            dmg = 0 if ammo else bt.mod + rec['bonus'] + material_damage(bt, rec)
            sides, dice = bt.sides, bt.dice
            qualifier = 0
            if bt.placement in (11, 12) or bt.equip & 0x10:  # the 2e rules' range, not the DS row's
                reach = missilerange.itm_range(rec['base_name'])
                if not ammo:
                    ranged[itm_name(rdff)] = rec['base_name']
            if ammo:                                         # fired from a launcher
                sides, dice, bits = shot[launcher]
                dmg_type = IE_DAMAGE.get(bits & (DS_BLUNT | DS_SLASH | DS_PIERCE), 0)
                kind, rng, eflags, qualifier = 2, reach, 0, launcher
            elif uses_ammo(bt):                              # launcher: its qualifier finds the quivered ammo
                kind, rng, eflags, qualifier = 4, reach, 0, launcher
                launcher = 0
            elif bt.placement == 12:                         # thrown or self-contained missile weapon
                kind, rng, eflags = 2, reach, (1 if bt.equip & 0x10 else 0)
                launcher = 0                                 # needs no launcher (a sling without the ammo bit)
            else:
                kind, rng, eflags = 1, 1, 1                  # melee; add strength bonus
            # DS takes missile APR from the weapon type, even for creatures. Opcode 1 (set)
            # uses the CRE encoding. Keep it off ammo and melee weapons with a second header.
            if kind == 4 or (kind == 2 and not ammo):
                hit_fx.append(effect(1, F.apr_code(bt.attacks), 1))
            # ammo: 1 charge, removed silently when used up (CHG_NOSOUND); GemRB's Item::UseCharge never depletes a
            # header with 0 charges, and on a stack it counts the stack (Usages[0]), so each shot uses one arrow
            ex = ext_header(kind, 1, rng, sides, dice, bonus, dmg, dmg_type,
                            launcher if kind == 2 else 0, eflags, icon=F.resref(icon), qualifier=qualifier,
                            charges=1 if ammo else 0, depletion=2 if ammo else 0)
            brk = kind == 1 and breakable(bt, rec, ds2)
            features = list(on_hit[1]) if on_hit else []
            if kind == 4:
                # GemRB takes the shot's header from the ammo. Add the bow's effects while wielded.
                for i, feature in enumerate(features):
                    ref = itm_name(rdff) + str(i)
                    with open(os.path.join(out_dir, ref + '.EFF'), 'wb') as stream:
                        stream.write(external_effect(feature))
                    hit_fx.append(effect(249, res=ref))
                features = []
            if brk:
                features.insert(0, effect(282, 1, BREAK_STATE, timing=0, duration=BREAK_FLAG_SECONDS))
            exts.append((ex, features))
            if brk:
                breaks[itm_name(rdff)] = break_odds(bt)
            if bt.equip & 0x11 == 0x11 and bt.placement == 5:   # melee weapon that can also be thrown
                exts.append((ext_header(2, 1, reach, bt.sides, bt.dice, bonus, dmg, dmg_type,
                                        0, 1, icon=F.resref(icon)), list(on_hit[1]) if on_hit else []))
        usability = 0
        if book:
            usability = rules.PRESERVER_ONLY_USE
            if book in spells.DS2_SPELLS:
                spell_name, _, level = spells.DS2_SPELLS[book][:3]
                exts += book_headers(book, F.resref(icon))
                book_text = f'Preserver spell, level {level}. Read to learn it. Already known spells leave the book intact.'
            else:
                spell_name = DS2_BOOK_NAMES[book]
                book_text = 'This spell is not yet available in the port.'
            name = f'Spellbook: {spell_name}'
        if sid is not None:
            name = f'Scroll: {spells.SPELLS[sid][0]}'
            usability = rules.PRESERVER_ONLY_USE
            exts += scroll_headers(sid, F.resref(icon))
        if pid is not None:
            exts.append(power_header(pid, F.resref(icon)))
            powers[itm_name(rdff)] = f'DSPS{pid}'
        if fruit is not None:
            exts.append(fruit_header(fruit, ds2, F.resref(icon)))
        cast_id, use = charged_id(bt, rec), charged_header(bt, rec, F.resref(icon))
        if use is not None:
            charged[itm_name(rdff)] = len(exts), int(stays_empty(bt))
            exts.append(use)
        elif cast_id is not None:
            unported.append({'itm': itm_name(rdff), 'name': name, 'spell': cast_id, 'charges': rec['charges']})
        ac = armour_ac(bt, rec)
        equip = ([effect(0, ac, 0)] if ac else []) + gear_colours(itype, name) + hit_fx
        text = describe(bt, itype, dmg_type, rec, weight_lb, ac, scroll_sid=sid, on_hit=on_hit and on_hit[0])
        if book:
            text = f'{name}\n{book_text}\n{text}'
        if pid is not None:
            text = (f'Psionic power: {name}\nUse: learn the power, or raise it a rank if already known\n'
                    + text)
        if fruit is not None:
            text = fruit_text(fruit, ds2) + '\n' + text
        if use is not None:
            text = charged_text(cast_id, ds2) + '\n' + text
        stacks = itype in (ARROW, BOLT, BULLET) or bt.placement == 12 and quantity_counts(bt)
        stack = max(1, rec['quantity']) if stacks else 1
        stack = max(stack, 40) if itype in (ARROW, BOLT, BULLET) else stack
        if ds2 and itm_name(rdff) == VOUCHER:
            stack = VOUCHER_STACK
        unid, lore = None, 0
        if rec['bonus'] > 0:                                 # found unidentified: the base item's name and text
            base = dict(rec, bonus=0)
            unid = (strref(rec['base_name'] or name),
                    strref(describe(bt, itype, dmg_type, base, weight_lb, armour_ac(bt, base))))
            lore = min(100, LORE_PER_PLUS * rec['bonus'])
        itm = write_itm(strref(name), strref(text), itype, flags, 0 if priceless else rec['value'], icon,
                        int(round(weight10 / 10)), max(0, rec['bonus']), exts, equip, stack=stack,
                        unid=unid, lore=lore, usability=usability, ground=ground,
                        code=overlay_code(itype, name))
        res = itm_name(rdff)
        open(os.path.join(out_dir, res + '.ITM'), 'wb').write(itm)
        # Spell targeting honours splspec. Carry the same fixed-level cast
        # as charged_header and mark the caster for GUIINV to spend a charge.
        if use is not None and charged[res][0] == 0 and use[0][0x0c] == 1:
            spell, _, rng = spells.castable(cast_id, 'ds2' if ds2 else 'ds1')
            cast = dict(op=146, p1=spells.ITEM_LEVEL, p2=2, timing=1, dur=0, res=spell, resist=0)
            mark = dict(spells.buff(282, 3, p1=1, p2=11), tgt=1, resist=0)
            picker = spells.sub_spl(strref(name), [cast, mark], 1, kind=spells.INNATE, hit_range=rng)
            with open(os.path.join(out_dir, res + '.SPL'), 'wb') as fh:
                fh.write(picker)
        done[rdff] = res
        weights[res] = int(round(weight10 / 10))
        rows.append((res, rec['item_index'], bt.legal_class, rec['special'], rec['value'], name))
    # sidecar for later class rules (DS legal-class mask, special class, original value)
    lines = ['2DA V1.0', '0', ' ' * 10 + 'IT1R       LEGALCLS   SPECIAL    VALUE      NAME']
    for res, idx, legal, special, value, name in rows:
        lines.append(f'{res:<10}{idx:<11}{legal:<11}{special:<11}{value:<11}{name.replace(" ", "_") or "*"}')
    open(os.path.join(out_dir, 'dsitems.2da'), 'w', encoding='utf-8', newline='\n').write('\n'.join(lines) + '\n')
    write_break_table(out_dir, breaks, done[BROKEN_WEAPON[ds2]], strref(BREAK_MESSAGE))
    if not ds2:
        write_detonate(out_dir, records, done)
    write_carry_table(out_dir, weights, strref(CARRY_MESSAGE))
    missilerange.write_table(out_dir, ranged)
    if ds2:
        missilerange.write_creature_spells(out_dir)
    if powers:
        lines = ['2DA V1.0', '*', ' ' * 10 + 'SPL'] + [f'{res:<10}{spl}' for res, spl in sorted(powers.items())]
        open(os.path.join(out_dir, POWER_TABLE + '.2da'), 'w', encoding='utf-8', newline='\n').write('\n'.join(lines) + '\n')
    lines = ['2DA V1.0', '0', ' ' * 10 + 'HEADER     KEEP']
    lines += [f'{res:<10}{head:<11}{keep}' for res, (head, keep) in sorted(charged.items())]
    open(os.path.join(out_dir, CHARGE_TABLE + '.2da'), 'w', encoding='utf-8', newline='\n').write('\n'.join(lines) + '\n')
    if report:
        os.makedirs(os.path.dirname(report), exist_ok=True)
        with open(report, 'w', encoding='utf-8', newline='\n') as f:
            json.dump({'rendered': sorted('/'.join(k) for k in renders), 'ds_icon': kept,
                       'charged_unported': unported}, f, indent=1)
    return done, 2 * (len(icons) + len(renders))


def write_detonate(out_dir, records, done):
    """DS1 80F5:1F4B. PCs use the same priorities in DSWeaponBreak even with party AI off.
    Opcode 82 installs this one-shot script in SCR_RESERVED on the victim only."""
    from plain import baf
    candidates = sorted((r['special'], done[r['rdff']], 15 - r['bonus']) for r in records
                        if r['rdff'] in done and r['special'] < 6)
    rows = ['2DA V1.0', '0', '           SPECIAL LIMIT']
    clear = 'ChangeAIScript("",3)'
    blocks = []
    for rank, res, limit in candidates:
        rows.append(f'{res:<11}{rank:<8}{limit}')
        # First match wins even on a failed roll. DestroyItem consumes one unit.
        blocks.append(f'''IF
  !InParty(Myself)
  HasItemEquipedReal("{res}",Myself)
THEN
  RESPONSE #{limit - 1}
    DestroyItem("{res}")
    {clear}
  RESPONSE #{21 - limit}
    {clear}
END''')
    blocks.append(f'IF !InParty(Myself) THEN RESPONSE #100 {clear} END')
    with open(os.path.join(out_dir, 'dsdeton.2da'), 'w', encoding='ascii') as f:
        f.write('\n'.join(rows) + '\n')
    script = baf.Compiler().compile('\n'.join(blocks), 'DSDETON')
    with open(os.path.join(out_dir, 'DSDETON.BCS'), 'w', encoding='latin-1', newline='\n') as f:
        f.write(baf.write_bcs(script))


def write_break_table(out_dir, breaks, broken, msg_ref):
    """dsbreak.2da for DSWeaponBreak.py: one row per breakable weapon (ODDS = N of 1 in N per hit), then the
    rows BROKEN (the Broken Weapon resref) and MESSAGE (the TLK string, tokens DSBRKPC and DSBRKITEM)."""
    assert breaks, 'no breakable weapons'
    lines = ['2DA V1.0', '*', ' ' * 10 + 'ODDS']
    lines += [f'{res:<10}{n}' for res, n in sorted(breaks.items())]
    lines += [f'{"BROKEN":<10}{broken}', f'{"MESSAGE":<10}{msg_ref}']
    open(os.path.join(out_dir, BREAK_TABLE + '.2da'), 'w', encoding='utf-8', newline='\n').write('\n'.join(lines) + '\n')


def write_carry_table(out_dir, weights, msg_ref):
    """dscarry.2da for DSCarry.py: one row per item with a weight (WEIGHT in lb, as in its ITM), then the row
    MESSAGE (the TLK string of DS1's refusal)."""
    lines = ['2DA V1.0', '0', ' ' * 10 + 'WEIGHT']
    lines += [f'{res:<10}{w}' for res, w in sorted(weights.items()) if w > 0]
    lines.append(f'{"MESSAGE":<10}{msg_ref}')
    open(os.path.join(out_dir, CARRY_TABLE + '.2da'), 'w', encoding='utf-8', newline='\n').write('\n'.join(lines) + '\n')
