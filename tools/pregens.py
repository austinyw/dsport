"""DS1 pre-generated parties: gemrb/pregens/parties.txt -> CREs, stub psionic SPLs and two 2DAs (Stage B).

Every number comes from the rule tables tools/rules.py wrote into the override (classes, clskills, xplevel, the
HP/THAC0/save tables, profs/profsmax/weapprof, skills), so a pregen is what the BG2-style chargen would build:
  DSPG<p><m>.CRE   party p (1-5), member m (1-4); template: the GemRB demo's protagon.cre (PC animation)
  DSPS<id>.SPL     a psionic power as an innate SPL (id = DS1 SPIN id): spells.PSIONICS' effects, else a stub
  DSPARTY.2DA      party rows 1..5: NAME_REF (the picker's title)
  DSPREGEN.2DA     member rows: PARTY, CRE, DESC_REF (picker line), ORDER (class_order), PSP (the member's `psp`: its PSP maximum, which
                   SetupGame.py gives DSPsionics.SetMaxPSP; 0: DS1's formula), PSI1..PSIn (SPLs SetupGame.py
                   teaches; n = 3, or the most powers a DS2 roster member knows)
The CRE carries race, class (multi = the combo row; dual = the pair's row and MC_WAS of the old class), kit,
gender, alignment, abilities, levels, XP, HP, THAC0, saves, portraits, thief skills and proficiency stars
(opcode 233 effects). A rule broken in parties.txt stops the build with the member's name.
The DS2 game takes gemrb/pregens/parties_ds2.txt instead: DS2's own roster (CHARSAVE.GFF), each member with its
stored levels, xp, hp and psionic powers, grouped into parties of four.
Usage: pregens.py <override dir> [parties file] checks parties.txt (or the named file in gemrb/pregens) against the
tables there (no writes); pregens.py --ds2-roster <DS2 CHARSAVE.GFF> prints what the roster stores.
"""
import json, os, struct, sys

sys.path.insert(0, os.path.dirname(__file__))
import rules
import spells
from fsnames import ci_path, replace_path
from ie import formats as F

PARTY_SIZE, PSI_MAX = 4, 3
# DS1 psionic powers (opends spell-catalogue-ds1: SPIN ids 139-172, level P), grouped by DS1 discipline
PSI_LIST = [
    (139, 'DETONATE',              'PSYCHOKINESIS',    'Triggers an explosive burst of kinetic energy at the target.'),
    (140, 'DISINTEGRATE',          'PSYCHOKINESIS',    'Rends matter apart with telekinetic force.'),
    (141, 'PROJECT FORCE',         'PSYCHOKINESIS',    'Strikes a distant foe with a concentrated telekinetic blow.'),
    (142, 'BALLISTIC ATTACK',      'PSYCHOKINESIS',    'Hurls a small object at lethal speed.'),
    (143, 'CONTROL BODY',          'PSYCHOKINESIS',    'Seizes telekinetic control of an enemy creature\'s limbs.'),
    (144, 'INERTIAL BARRIER',      'PSYCHOKINESIS',    'Surrounds the user with a field that blunts blows and missiles.'),
    (145, 'ANIMAL AFFINITY',       'PSYCHOMETABOLISM', 'Takes on the physical traits of an Athasian beast.'),
    (146, 'ENERGY CONTAINMENT',    'PSYCHOMETABOLISM', 'Absorbs incoming energy attacks into the body safely.'),
    (147, 'LIFE DRAINING',         'PSYCHOMETABOLISM', 'Siphons vitality from a touched foe to heal the user.'),
    (148, 'ABSORB DISEASE',        'PSYCHOMETABOLISM', 'Draws sickness out of an ally and neutralizes it.'),
    (149, 'ADRENALIN CONTROL',     'PSYCHOMETABOLISM', 'Floods the body with adrenaline to boost physical prowess.'),
    (150, 'BIOFEEDBACK',           'PSYCHOMETABOLISM', 'Deadens pain and toughens the body against wounds.'),
    (151, 'BODY WEAPONRY',         'PSYCHOMETABOLISM', 'Transforms an arm into a natural slashing or bludgeoning weapon.'),
    (152, 'CELL ADJUSTMENT',       'PSYCHOMETABOLISM', 'Accelerates healing to close wounds and mend flesh.'),
    (153, 'DISPLACEMENT',          'PSYCHOMETABOLISM', 'Shifts the user\'s perceived position to evade strikes.'),
    (154, 'ENHANCED STRENGTH',     'PSYCHOMETABOLISM', 'Augments muscular power far beyond normal limits.'),
    (155, 'FLESH ARMOR',           'PSYCHOMETABOLISM', 'Hardens the skin into tough, resilient armour.'),
    (156, 'GRAFT WEAPON',          'PSYCHOMETABOLISM', 'Fuses a held weapon to the hand for stronger strikes.'),
    (157, 'LEND HEALTH',           'PSYCHOMETABOLISM', 'Transfers the user\'s own hit points to mend an ally.'),
    (158, 'SHARE STRENGTH',        'PSYCHOMETABOLISM', 'Lends a portion of the user\'s physical strength to an ally.'),
    (159, 'DOMINATION',            'TELEPATHY',        'Overrides a creature\'s will to command its actions.'),
    (160, 'MASS DOMINATION',       'TELEPATHY',        'Bends the minds of several foes at once.'),
    (161, 'PSYCHIC CRUSH',         'TELEPATHY',        'Shatters a victim\'s mind with a crushing telepathic assault.'),
    (162, 'SUPERIOR INVISIBILITY', 'TELEPATHY',        'Erases the user from the perceptions of nearby minds.'),
    (163, 'TOWER OF IRON WILL',    'TELEPATHY',        'Erects a fortress of mental defence around the party.'),
    (164, 'EGO WHIP',              'TELEPATHY',        'Lashes a foe\'s self-confidence, leaving them dazed and weak.'),
    (165, 'ID INSINUATION',        'TELEPATHY',        'Unleashes primal impulses to confuse an enemy.'),
    (166, 'INTELLECT FORTRESS',    'TELEPATHY',        'Shields nearby allies against mental attacks.'),
    (167, 'MENTAL BARRIER',        'TELEPATHY',        'Focuses thoughts into a disciplined psychic ward.'),
    (168, 'MIND BAR',              'TELEPATHY',        'Blocks telepathic intrusion and charm effects.'),
    (169, 'MIND BLANK',            'TELEPATHY',        'Hides the user\'s mind from psychic detection and attack.'),
    (170, 'PSIONIC BLAST',         'TELEPATHY',        'Unleashes a wave of raw telepathic force.'),
    (171, 'SYNAPTIC STATIC',       'TELEPATHY',        'Disrupts psionic activity across the battlefield.'),
    (172, 'THOUGHT SHIELD',        'TELEPATHY',        'Clouds the mind to deflect psionic assaults.'),
]
PSI_POWERS = {name: sid for sid, name, _disc, _desc in PSI_LIST}
ALIGN = {'LG': 0x11, 'LN': 0x12, 'LE': 0x13, 'NG': 0x21, 'TN': 0x22, 'NE': 0x23, 'CG': 0x31, 'CN': 0x32, 'CE': 0x33}
ROW_KEY = {b['row']: k for k, b in rules.BASE.items()}           # MAGE -> preserver, CLASS13 -> psionicist
RACE = {r[0]: r for r in rules.RACES}
SKILL_OFF = {'PICK_POCKETS': 0x6A, 'OPEN_LOCKS': 0x67, 'FIND_TRAPS': 0x69, 'MOVE_SILENTLY': 0x68,
             'HIDE_IN_SHADOWS': 0x45}                             # CRE V1.0 skill bytes (CREImporter GetActorBG)


class Table:
    """A 2DA: rows by name, columns by name (values as strings)."""

    def __init__(self, path):
        lines = [ln.split() for ln in open(path, encoding='utf-8').read().splitlines()[2:] if ln.strip()]
        self.cols = lines[0]
        self.rows = {ln[0]: dict(zip(self.cols, ln[1:])) for ln in lines[1:]}

    def get(self, row, col, conv=int):
        v = self.rows[row][col]
        return conv(v, 0) if conv is int else conv(v)


def read(path):
    """parties.txt -> [(title, [member dict])]."""
    parties = []
    for n, raw in enumerate(open(path, encoding='utf-8'), 1):
        line = raw.split('#', 1)[0].rstrip() if not raw.lstrip().startswith('#') else ''
        if not line.strip():
            continue
        body = line.strip()
        if body.startswith('- '):
            parties[-1][1].append({})
            body = body[2:]
        k, v = body.split(':', 1)
        try:
            v = json.loads(v)
        except ValueError:
            sys.exit(f'{path}:{n}: not JSON: {v.strip()}')
        if k == 'party':
            parties.append((v, []))
        else:
            parties[-1][1][-1][k] = v
    return parties


class Rules:
    def __init__(self, ovr):
        t = lambda n: Table(ci_path(ovr, n + '.2DA'))     # rules.write lowercases
        self.classes, self.clskills, self.xp = t('CLASSES'), t('CLSKILLS'), t('XPLEVEL')
        self.thac0, self.races, self.profs = t('THAC0'), t('RACES'), t('PROFS')
        self.profsmax, self.weapprof, self.skills = t('PROFSMAX'), t('WEAPPROF'), t('SKILLS')
        self.hpcon, self.clreq, self.lore, self.ovr = t('HPCONBON'), t('ABCLASRQ'), t('LORE'), ovr
        self._t = {}

    def table(self, name):
        if name not in self._t:
            self._t[name] = Table(ci_path(self.ovr, name.upper() + '.2DA'))
        return self._t[name]

    def row_of(self, keys):
        """class keys -> the classes.2da row (single or combo) and its members in level-stat order."""
        ids = {rules.BASE[rules._engine_key(k)]['id'] for k in keys}
        bits = sum(1 << (i - 1) for i in ids)
        for row, c in self.classes.rows.items():
            if (len(ids) == 1 and int(c['ID']) in ids and c['MULTI'] == '0') or \
                    (len(ids) > 1 and int(c['MULTI']) == bits):
                return row, [ROW_KEY[t] for t in self._split(row)]
        raise KeyError(keys)

    @staticmethod
    def _split(row):
        return row.split('_')                                      # MAGE, FIGHTER, ..., CLASS13

    def level(self, key, xp):
        row = rules.BASE[key]['row']
        return max([1] + [int(c) for c, v in self.xp.rows[row].items() if int(v) <= xp])

    def hp(self, key, level, con):
        sides = self.table(self.classes.rows[rules.BASE[key]['row']]['HP']).get('1', 'SIDES')
        warrior = key in ('fighter', 'ranger')
        bonus = self.hpcon.get(str(con), 'WARRIOR' if warrior else 'OTHER')
        return [sides + bonus] + [sides // 2 + 1 + bonus] * (level - 1)


def build(m, R, where, game='ds1'):
    """One member -> dict of CRE fields; exits on a broken rule."""
    def need(ok, msg):
        if not ok:
            sys.exit(f'pregens: {where} {m.get("name")}: {msg}')
    race = RACE.get(m['race'])
    need(race, f'unknown race {m["race"]}')
    rkey, rrow, rid, _n, _dsr, _use, mods, sexes, can_dual = race
    need(m['sex'] in sexes, f'{m["race"]} cannot be {m["sex"]}')
    keys = list(m['class'])
    dual = m.get('dual')
    if dual:
        need(can_dual and len(keys) == 1, 'only a human single class can be dual-classed')
        need(dual[0] not in keys and dual[0] != 'psionicist', 'bad old class')
    # a human dual from gladiator keeps the kit, as BG2's kitted fighters do (DS1's Cermak: "Preserver/Gladiator";
    # GemRB applies CLABGLAD only while the old class is active, Actor::ApplyClab2MC / IsKitInactive)
    kit = 0x40000 if 'gladiator' in keys or (dual and dual[0] == 'gladiator') else 0
    need(not ('gladiator' in keys and len(keys) > 1), 'gladiators never multi-class')
    try:
        row, order = R.row_of(keys + ([dual[0]] if dual else []))
    except KeyError:
        need(False, f'no class row for {keys}')
    # stored members skip the chargen race grid: DS1's default party has an elf preserver/druid/thief (Cilla),
    # which DSUN.EXE's creation grid does not offer an elf
    if not dual and 'levels' not in m:
        need(R.classes.get(row if not kit else 'FIGHTER', rrow) == 1, f'{rrow} cannot be {row}')
    stats = m['stats']
    need(len(stats) == 6, 'stats: six values')
    for s, v, mod in zip(rules.STATS, stats, mods):
        need(rules.ROLL_MIN <= v - mod <= rules.ROLL_MAX, f'{s} {v}: roll {v - mod} outside 8-20')
    req_rows = [rules.GLADIATOR['row'] if kit and k == 'fighter' else rules.BASE[k]['row'] for k in order]
    for rq in req_rows:
        for s, v in zip(rules.STATS, stats):
            need(v >= R.clreq.get(rq, 'MIN_' + s), f'{s} {v} below the {rq} minimum')
    need(m['align'] in ALIGN, 'align')
    words = [w for _r, w in m.get('items', [])]
    need(len(set(words)) == len(words) and all(0 <= w < 37 for w in words), 'items: one per CRE slot word')
    need(0 < m.get('hp_now', 1) <= m.get('hp', 255), 'hp_now: 1 up to hp')
    need(0 <= m.get('psp', 0) <= 1023, 'psp: 0 up to 1023')   # DSPsionics.MASK
    # XP and levels (DS1 creation: STARTXP, shared evenly by a multi-class; a dual's old class keeps its level)
    keys = [rules._engine_key(k) for k in keys]
    if 'levels' in m:                    # stored levels and XP: DS2's roster (CHARSAVE.GFF CHAR +0, +30..32),
        # DS1's default party (SEGOBJEX 32000-32003); a dual's `levels` are the new class's only
        need(len(m['levels']) == len(keys) and 'xp' in m, 'levels: one per class, with xp')
        need(all(1 <= n <= 15 for n in m['levels']), 'levels: 1-15 (DS2 cap)')
        levels, xp = dict(zip(keys, m['levels'])), m['xp']
    else:
        xp = R.clskills.get(R.row_of(keys)[0], 'STARTXP')
        levels = {k: R.level(k, xp // len(keys)) for k in keys}
    if dual:
        levels[rules._engine_key(dual[0])] = dual[1]     # gladiator -> fighter
        # DS1 creation makes both classes active; a stored dual (DS1's Cermak, preserver 1 / gladiator 3) may still
        # be below the old level: the old class stays inactive until the new one passes it, as in GemRB
        need('levels' in m or levels[keys[0]] > dual[1], 'the new class must pass the old level (both active)')
    lv = [levels[k] for k in order]
    con = stats[2]
    if dual:
        old, new = R.hp(rules._engine_key(dual[0]), dual[1], con), R.hp(keys[0], levels[keys[0]], con)
        hp = sum(old) + sum(new[dual[1]:])
    else:
        hp = max(1, sum(sum(R.hp(k, levels[k], con)) for k in keys) // len(keys))
    thac0 = min(R.thac0.get(rules.BASE[k]['row'], str(levels[k])) for k in order)
    saves = []
    racial = R.races.get(rrow, 'SAVE', str)
    for cat in ('DEATH', 'WANDS', 'POLY', 'BREATH', 'SPELL'):
        v = min(R.table(R.classes.rows[rules.BASE[k]['row']]['SAVE']).get(cat, str(levels[k])) for k in order)
        if racial not in ('*', '-1'):
            rt = R.table(racial)
            v -= rt.get(cat, rt.cols[min(con, len(rt.cols)) - 1])
        saves.append(v)
    if 'saves' in m or 'thac0' in m:     # DS2's roster stores them (record +0x31..0x35, combat block +0x16)
        need('levels' in m and 'saves' in m and 'thac0' in m, 'saves and thac0: both, only with stored levels')
        need(len(m['saves']) == 5 and all(1 <= v <= 20 for v in m['saves'] + [m['thac0']]),
             'saves: five values 1-20, thac0 1-20')
        saves, thac0 = list(m['saves']), m['thac0']
    # the spellbook a stored member knows: DS2's roster preservers (SPST bits, DS2 SPIN ids, spells.DS2_SPELLS) or
    # DS1's default party (the USE captures, DS1 SPIN ids, spells.SPELLS); wizard spells need a preserver, priest
    # spells a cleric or druid
    book = m.get('spells', [])
    if book:
        table = spells.DS2_SPELLS if game == 'ds2' else spells.SPELLS
        kinds = {spells.WIZARD} if 'preserver' in keys else set()
        kinds |= {spells.PRIEST} if {'cleric', 'druid'} & set(keys) else set()
        need('levels' in m and kinds, 'spells: a stored-level preserver, cleric or druid only')
        need(all(table.get(s, (0, 0))[1] in kinds for s in book) and len(set(book)) == len(book),
             f'spells: unknown, repeated or unusable {game} id in {book}')
    # proficiencies: slots = FIRST_LEVEL + (highest level - 1) // RATE of the row; stars <= profsmax and weapprof
    prow = rules.GLADIATOR['row'] if kit else row
    slots = R.profs.get(row, 'FIRST_LEVEL') + (max(lv) - 1) // max(1, R.profs.get(row, 'RATE'))
    profs = m.get('profs', {})
    need(sum(profs.values()) == slots, f'profs: {sum(profs.values())} stars for {slots} slots')
    stars = []
    for w, n in profs.items():
        need(w in R.weapprof.rows, f'unknown proficiency {w}')
        cap = min(R.profsmax.get(row, 'FIRST_LEVEL'), R.weapprof.get(w, prow))
        need(1 <= n <= cap, f'{w} {n} stars (cap {cap})')
        stars.append((n, R.weapprof.get(w, 'ID')))
    # thief skills: all of FIRST_LEVEL + RATE x (thief level - 1)
    skills = m.get('skills', {})
    if 'thief' in keys:
        col = row if row in R.skills.cols else 'THIEF'
        pts = R.skills.get('FIRST_LEVEL', col) + R.skills.get('RATE', col) * (levels['thief'] - 1)
        need(sum(skills.values()) == pts and set(skills) <= set(SKILL_OFF), f'skills: spend {pts} points')
    else:
        need(not skills, 'skills without a thief class')
    psi = m.get('psionics', [])
    need(all(p in PSI_POWERS for p in psi) and len(set(psi)) == len(psi), f'unknown or repeated power in {psi}')
    # stored members take any number: DS2's PSST powers (ds2_roster); DS1's default party's USE captures (5 7 5 5)
    if 'levels' not in m:
        need(len(psi) == (3 if 'psionicist' in keys else 1), 'psionics: 1 wild talent, a psionicist 3 powers')
    if 'hp' in m:                        # DS2's roster stores its HP (CHAR record +8); DS1 derives it above
        need('levels' in m and 1 <= m['hp'] <= 999, 'hp: only with stored levels, 1-999')
        hp = m['hp']
    mc = R.classes.get(R.row_of([dual[0]])[0], 'MC_WAS_ID') if dual else 0
    lore = min(255, sum(levels[k] * R.lore.get(rules.BASE[k]['row'], 'RATE') for k in order))
    return dict(race=rid, cls=R.classes.get(row, 'ID'), kit=kit, row=row, levels=lv, xp=xp, hp=hp, thac0=thac0,
                saves=saves, lore=lore, stars=stars, skills=skills, psi=[PSI_POWERS[p] for p in psi], mc=mc,
                book=book)


def describe(m, f, strref):
    """The picker line: 'Torvak: male mul gladiator 3'."""
    race = RACE[m['race']][3].lower()
    names = ['gladiator' if f['kit'] and ROW_KEY[t] == 'fighter' else rules.BASE[ROW_KEY[t]]['name'].lower()
             for t in Rules._split(f['row'])]
    cls = '/'.join(names) + ' ' + '/'.join(map(str, f['levels']))
    if m.get('dual'):
        cls += ' (dual-classed)'
    return f"{m['name']}: {'male' if m['sex'] == 'M' else 'female'} {race} {cls}"


WEAPON_WORD = 9                         # CRE slot word of weapon slot 0 (items.WEAPON_WORD)


def portrait(m, have, game='ds1'):
    """The base name a member's CRE gets: its `portrait`, or in the DS1 game its `portrait_ds1` when the override
    holds no <portrait>L.bmp (an install without DS2 has no D2P faces; installer-ds1-only-pregen-portraits).
    have = the override's file names, upper case."""
    p = m['portrait']
    if game == 'ds1' and p.startswith('D2P'):
        assert m.get('portrait_ds1', '').startswith('D1P'), \
            f'{m["name"]}: a D2P portrait needs a portrait_ds1 (D1Pnnn) for a DS1 install without DS2'
        if p + 'L.BMP' not in have:
            p = m['portrait_ds1']
    assert p + 'L.BMP' in have, f'{m["name"]}: no {p}L.bmp in the override'
    return p


def clear_slots(b):
    """Zero every spell memorisation entry's slot counts (task pc-spell-slots-chargen-levelup): the demo's
    protagon.cre has 1 priest slot of level 1, which every pregen and DSBASE inherited (fighters reported priest
    slots). DSSpellbook.SetupSlots gives a PC its classes' slots in the game."""
    off, n = struct.unpack_from('<II', b, 0x2A8)
    for i in range(n):
        struct.pack_into('<HH', b, off + 16 * i + 2, 0, 0)  # slots, slots with bonus
THRI_KREEN = 8      # IE race id (rules.RACES)
GEN_HUMANOID, GEN_MONSTER = 1, 255   # GemRB general.ids


def pc_general(race):
    """CRE GENERAL of a PC of IE race `race`: HUMANOID (a person: Charm/Hold Person take it, actors.PERSON_RACES)
    for every PC race but thri-kreen (Dark Sun boxed set p92/p97), MONSTER for a thri-kreen. GemRB's
    Actor::Resurrect sets GENERAL back to HUMANOID, so a raised thri-kreen counts as a person again."""
    return GEN_MONSTER if race == THRI_KREEN else GEN_HUMANOID


def class_order(m, row):
    """A multi-class's DS1 class order (dspregen.2da ORDER) as digits: the level-stat index (0-2: IE_LEVEL, IE_LEVEL2,
    IE_LEVEL3, the row's member order) of each class in the order `class` lists it, which is DS1's stored order: DS1's
    record screen lists a character's class slots as stored (records +0x21: SEGOBJEX 32003 Cilla preserver, druid,
    thief; captures 014/015), and creation stores them as picked (DS1 CHARSAVE.GFF: cleric/fighter beside
    fighter/psionicist/cleric). '*': a single class or a dual (DSRecord lists a dual's old class last)."""
    keys = [rules._engine_key(k) for k in m['class']]
    if len(keys) < 2 or m.get('dual'):
        return '*'
    members = [ROW_KEY[t] for t in Rules._split(row)]
    return ''.join(str(members.index(k)) for k in keys)


def make_cre(template, m, f, name_ref, script_name):
    b = bytearray(template)
    clear_slots(b)
    struct.pack_into('<iiI', b, 0x08, name_ref, name_ref, f['mc'])
    struct.pack_into('<II', b, 0x14, 0, f['xp'])
    struct.pack_into('<HH', b, 0x24, m.get('hp_now', f['hp']), f['hp'])   # current, max
    if 'ac' in m:                                           # natural and effective AC before the worn items
        struct.pack_into('<hh', b, 0x46, m['ac'], m['ac'])
    struct.pack_into('<I', b, 0x28, rules.pc_anim_id(RACE[m['race']][4], m['sex'] == 'F'))   # the DS figure
    b[0x34:0x3C] = F.resref(m['portrait'] + 'S')
    b[0x3C:0x44] = F.resref(m['portrait'] + 'L')
    b[0x52] = f['thac0']
    for k, v in enumerate(f['saves']):
        b[0x54 + k] = v
    b[0x66] = f['lore']                                     # IE_LORE (lore.2da sum, matching LUCommon.SetupLore)
    b[0x6D] = 0                                             # luck: the demo's protagon.cre has 1 (combat-pacing)
    for k, off in SKILL_OFF.items():
        b[off] = f['skills'].get(k, 0)
    for k in range(3):
        b[0x234 + k] = f['levels'][k] if k < len(f['levels']) else 0
    st = m['stats']                                         # CRE order: STR, STR%, INT, WIS, DEX, CON, CHA
    b[0x238], b[0x239] = st[0], 0
    b[0x23A], b[0x23B], b[0x23C], b[0x23D], b[0x23E] = st[3], st[4], st[1], st[2], st[5]
    struct.pack_into('<I', b, 0x244, (f['kit'] >> 16) | ((f['kit'] & 0xFFFF) << 16))   # stored word-swapped
    b[0x272], b[0x273], b[0x275], b[0x27B] = f['race'], f['cls'], 1 if m['sex'] == 'M' else 2, ALIGN[m['align']]
    b[0x271] = pc_general(f['race'])                        # GENERAL: person or not (Hold Person's match)
    b[0x280:0x2A0] = script_name.encode('ascii').ljust(32, b'\x00')
    # the demo's ruby goes: every slot empty, the fist selected; then the member's `items` [[ITM, CRE slot word]],
    # identified (the party knows its own gear), weapon word 9 selected when filled
    slots, = struct.unpack_from('<I', b, 0x2B8)
    struct.pack_into('<I', b, 0x2C0, 0)
    for w in range(38):
        struct.pack_into('<h', b, slots + 2 * w, -1)
    struct.pack_into('<hh', b, slots + 2 * 38, 1000, 0)
    its = m.get('items', [])
    if its:
        struct.pack_into('<II', b, 0x2BC, len(b), len(its))
        for k, (res, word) in enumerate(its):
            struct.pack_into('<h', b, slots + 2 * word, k)
            b += F.resref(res) + struct.pack('<HHHHI', 0, 0, 0, 0, 1)   # flags 1: identified
        if any(w == WEAPON_WORD for _r, w in its):
            struct.pack_into('<hh', b, slots + 2 * 38, 0, 0)
    effects = [F.eff_v1(F.FX_PROFICIENCY, n, stat) for n, stat in f['stars']]
    b[0x33] = 0                                             # EFF v1 blocks
    struct.pack_into('<II', b, 0x2C4, len(b), len(effects))
    return bytes(b + b''.join(effects))


def make_base_cre(template):
    """Clean empty PC template (DSBASE.CRE) for custom chargen: protagon without the demo ruby, kit 0."""
    b = bytearray(template)
    clear_slots(b)
    # GAMImporter writes the custom name only for an invalid long strref.
    struct.pack_into('<ii', b, 0x08, -1, -1)                # long and short names
    struct.pack_into('<I', b, 0x10, 0)                      # IE_MC_FLAGS
    struct.pack_into('<II', b, 0x14, 0, 0)                  # XPVALUE, XP
    struct.pack_into('<HH', b, 0x24, 1, 1)                  # HP
    struct.pack_into('<I', b, 0x28, rules.pc_anim_id(1, False))   # human male until chargen sets race/sex
    b[0x33] = 0                                             # EFF v1
    b[0x66] = 0                                             # IE_LORE (SetupLore sets it on chargen)
    b[0x6D] = 0                                             # luck (protagon.cre has 1: +1 on every roll)
    b[0x234], b[0x235], b[0x236] = 1, 0, 0                  # levels
    struct.pack_into('<I', b, 0x244, 0)                     # kitless = 0 (not 0x4000)
    b[0x270] = 2                                            # EA = PC
    slots, = struct.unpack_from('<I', b, 0x2B8)
    struct.pack_into('<I', b, 0x2C0, 0)                     # no items
    for w in range(38):
        struct.pack_into('<h', b, slots + 2 * w, -1)
    struct.pack_into('<hh', b, slots + 2 * 38, 1000, 0)     # fist selected
    struct.pack_into('<II', b, 0x2C4, len(b), 0)            # no effects
    return bytes(b)


DS2_ROSTER = range(34, 44)               # CHAR ids of DS2's new-game roster in its shipped CHARSAVE.GFF


def ds2_element(codes):
    """CHAR +27..29, cleric 1..4 or druid 5..8 in any slot -> dspriest sphere bit."""
    return next((1 << ((code - 1) % 4) for code in codes if 1 <= code <= 8), 0)


def ds2_roster(charsave):
    """DS2's roster as its CHARSAVE.GFF stores it: [(CHAR id, name, combat block, character record, PSIN, powers)].
    PSST holds one byte per power in SPIN order (PSI_LIST, DS2 SPIN 236 + i), nonzero = known (DS2 2 or 3, DS1 8):
    DS1's shipped saves give a one-discipline character that discipline's powers plus Mind Blank.
    SPST (15 bytes) is the wizard spellbook, one bit per DS2 wizard spell, LSB first: bit n = DS2 SPIN n + 1
    (Meggyn 09 29 41 28 = Armor, Chill Touch, Magic Missile, Wall of Fog, Detect Invisibility, Glitterdust,
    Stinking Cloud, Fireball, Haste: four 1st-, three 2nd- and two 3rd-level spells for a level 6 preserver).
    Returns (..., powers, spellbook)."""
    from gff import GFF
    from vendor.ds1_parsers import rdff_entries
    g, out = GFF(charsave), []
    for cid in DS2_ROSTER:
        ents = rdff_entries(g.get('CHAR', cid))
        comb = next(d for la, t, _i, d in ents if la == 1 and t == 2)
        rec = next(d for _la, t, _i, d in ents if t == 3)
        powers = [PSI_LIST[i][1] for i, b in enumerate(g.get('PSST', cid)) if b]
        spst = g.get('SPST', cid)
        book = [n + 1 for n in range(8 * len(spst)) if spst[n // 8] >> (n % 8) & 1]
        out.append((cid, comb[33:49].split(b'\0')[0].decode('latin1'), comb, rec, g.get('PSIN', cid)[0], powers,
                    book))
    return out


NO_PSP_TEXT = 'Insufficient PSPs'      # DS1's message 0x612 (DSUN.EXE file 0x48f72 "Insufficient psps")
NO_CAST_TEXT = 'You cannot cast spells'  # DS2's refusal of a silenced caster's spell (DSUN.EXE DGROUP 0x511; DSActionBar.py)
# power records in each game's DSUN.EXE: (segment, record size); +1 cost, +2 maintenance (99 = none);
# .okf/gameplay/psionics.md "Using a power". DS1: 3FB9:0000 + 8 x (id - 139). DS2 (ds2-psionic-costs): 3-byte
# records at 426F:0000 (file 0x478F0), the same 34 costs and maintenances as DS1's. Byte +0 (both games, the same
# 34 values): the power check's ability (low 3 bits, 0 Str .. 5 Cha) and signed modifier (high 5 bits)
PSI_REC = {'ds1': (0x3FB9, 8), 'ds2': (0x426F, 3)}


def psi_costs(game='ds1', exe=None):
    """-> {power id: (cost, maintenance, check ability 0..5, check modifier)} from `game`'s DSUN.EXE power records;
    maintenance 99 (none) -> -1.
    Enhanced Strength (154) and Domination (159, 160) cost by Str / the target's level: DSPsionics.py."""
    import creature_spells
    b = open(exe or creature_spells.exe_path(game == 'ds2'), 'rb').read()
    seg, size = PSI_REC[game]
    base = struct.unpack_from('<H', b, 8)[0] * 16 + seg * 16
    out = {}
    for sid, *_ in PSI_LIST:
        score, cost, maint = b[base + size * (sid - 139):base + size * (sid - 139) + 3]
        out[sid] = (cost, -1 if maint == 99 else maint, score & 7, ((score >> 3) ^ 16) - 16)
    # psionics.md table: Detonate Con-3, Superior Invisibility Int-5, Thought Shield Wis-3
    assert out[139] == (18, -1, 2, -3) and out[144] == (7, 5, 2, -3) and out[162][2:] == (3, -5) \
        and out[172] == (1, 0, 4, -3), out
    return out


def psi_fail_spl(b):
    """The power `b` (SPL bytes) without its effects: the ready copy DSPsionics.py gives a power whose next power
    check fails (same name, icon, target and projectile; a failed check pays half and nothing happens)."""
    s = bytearray(b)
    ext, n = struct.unpack_from('<IH', s, 0x64)
    for i in range(n):
        struct.pack_into('<H', s, ext + 0x28 * i + 0x1E, 0)    # the ability's effect count
    struct.pack_into('<H', s, 0x70, 0)                          # casting effects
    return bytes(s)


def psi_icon(sid, game='ds1'):
    """-> the icon BAM of power `sid` in `game`: the button uimixui.art builds from the ICON the game's DSUN.EXE
    shows for it. Both exes take index = SPIN id - 1. DS1 (file 0x55AE9, 0x7204A): index < 138 -> ICON 21000 +
    index, < 172 -> ICON 2862 + index, so the powers (139-172) are ICON 3000-3033. DS2 (file 0x7A81F): index < 269
    -> ICON 21000 + index; its powers are SPIN 236-269 (spell-catalogue-ds2.md), DS1's 139-172 in the same order,
    so ICON 21235-21268."""
    return f'DSI{3000 + sid - 139 if game == "ds1" else 21000 + sid + 96}'


def set_spl_icon(b, icon):
    """SPL bytes `b` with icon BAM `icon` as the spellbook icon (0x3A) and every ability's icon (+0x04, the one
    Button.SetSpellIcon(res, 1) draws)."""
    s = bytearray(b)
    ref = icon.encode().ljust(8, b'\0')
    s[0x3A:0x42] = ref
    ext, n = struct.unpack_from('<IH', s, 0x64)
    for i in range(n):
        s[ext + 0x28 * i + 0x04:ext + 0x28 * i + 0x0C] = ref
    return bytes(s)


def psi_spl(sid, name_ref, desc_ref, game='ds1'):
    """power `sid` as an innate SPL with its icon (psi_icon): its DS1 effects (spells.PSIONICS, built into
    `game`), else a stub."""
    if sid in spells.PSIONICS:
        return set_spl_icon(spells.spl(sid, name_ref, desc_ref, 'psi', game), psi_icon(sid, game))
    s = bytearray(rules.spl([]))
    struct.pack_into('<ii', s, 0x08, name_ref, name_ref)
    return set_spl_icon(bytes(s), psi_icon(sid, game))


FIST_DICE = (1, 2)    # FIST.ITM: (dice, sides)
FISTS = {'DSFIST1': (1, 10), 'DSFIST2': (2, 4)}    # fistweap.2da rows 1, 2: Animal Affinity, Body Weaponry


def write_fists(ovr):
    """The fist items gemrb/override/fistweap.2da names for the two natural-attack powers: FIST.ITM (the demo's,
    already in ovr) with other dice; and FIST.ITM itself rewritten to DS's 1d2 (FIST_DICE)."""
    fist = open(os.path.join(ovr, 'fist.itm'), 'rb').read()
    ext, n = struct.unpack_from('<IH', fist, 0x64)
    assert n == 1, f'fist.itm: {n} abilities'
    # FIST itself too: DS's default natural attack is 1d2 (the most common one in both games' monster records),
    # not the demo's 1d4 (task pc-fist-1d2)
    for res, (dice, sides) in list(FISTS.items()) + [('fist', FIST_DICE)]:
        b = bytearray(fist)
        b[ext + 0x16], b[ext + 0x18] = sides, dice
        open(os.path.join(ovr, res + ('.itm' if res == 'fist' else '.ITM')), 'wb').write(bytes(b))


def compile(src, ovr, template, strref, game='ds1', figures=None):
    """Writes the CREs, DSBASE.CRE, all 34 psionic SPLs (stubs but spells.PSIONICS), DSPSION.2DA and pregen 2DAs into ovr.
    figures: sprite3d.apply_pc_figures(), the rendered figures that replace a DS party figure in this build."""
    parties = read(src)
    R = Rules(ovr)
    assert parties, f'{src}: no parties'
    prow = ['2DA V1.0', '-1', ' ' * 8 + 'NAME_REF']
    built = [[build(m, R, f'party {p}', game) for m in members] for p, (_t, members) in enumerate(parties, 1)]
    # the SPLs SetupGame.py teaches: psionic powers (DS2's psionicists know 18), then the wizard spellbook (DS2)
    learn = [[[f'DSPS{x}' for x in f['psi']] + [spells.resref(s) for s in f['book']] for f in fs] for fs in built]
    psi_max = max([PSI_MAX] + [len(x) for xs in learn for x in xs])
    mrow = ['2DA V1.0', '*', ' ' * 8 + 'PARTY  CRE       DESC_REF  ORDER  PSP  ' + '  '.join(f'PSI{i + 1}    ' for i in range(psi_max))]
    have = {n.upper() for n in os.listdir(ovr)}
    elements = []
    for p, (title, members) in enumerate(parties, 1):
        assert len(members) == PARTY_SIZE, f'party {p}: {len(members)} members'
        prow.append(f'{p:<8}{strref(title)}')
        for i, (m, f) in enumerate(zip(members, built[p - 1]), 1):
            m = dict(m, portrait=portrait(m, have, game))
            cre = f'DSPG{p}{i}'
            if game == 'ds2' and {'cleric', 'druid'}.intersection(m['class']):
                bit = ds2_element(m['char_classes'])
                assert bit, f'{cre}: missing priest element'
                elements.append((cre, [bit]))
            b = bytearray(make_cre(template, m, f, strref(m['name']), cre))
            if figures:                                     # the rendered figure, if the build has it
                import sprite3d
                sprite3d.set_pc_figure(b, figures)
            open(os.path.join(ovr, cre + '.CRE'), 'wb').write(bytes(b))
            psi = learn[p - 1][i - 1] + ['*'] * (psi_max - len(learn[p - 1][i - 1]))
            mrow.append(f'P{p}M{i:<6}{p:<7}{cre:<10}{strref(describe(m, f, strref)):<10}{class_order(m, f["row"]):<7}{m.get("psp", 0):<5}' +
                        ''.join(f'{x:<9}' for x in psi))
    if game == 'ds2':
        with open(os.path.join(ovr, 'DSELEM.2DA'), 'w', encoding='utf-8', newline='\r\n') as out:
            out.write(rules._table(['BIT'], elements, '0'))
    # clean empty PC template for custom chargen
    open(os.path.join(ovr, 'DSBASE.CRE'), 'wb').write(make_base_cre(template))
    # the demo's protagonist (party 0 of the harness scenarios, SetupGame.py) unchanged but for its figure:
    # human male instead of the demo's 0xC800 (CHMB1), which has no stance BAMs but stand/walk
    protagon = bytearray(template)
    struct.pack_into('<I', protagon, 0x28, rules.pc_anim_id(1, False))
    open(replace_path(ovr, 'PROTAGON.CRE'), 'wb').write(bytes(protagon))   # Linux: not beside the demo's protagon.cre
    # all 34 DS1 psionic powers as stub innate SPLs + DSPSION.2DA for chargen and DSPsionics.py (PSP cost and
    # maintenance), and DSPSPOOL.2DA: the strrefs DSPsionics.py prints
    write_fists(ovr)
    psi_rows = []
    costs = psi_costs(game)
    for sid, name, disc, desc in PSI_LIST:
        spl_name = f'DSPS{sid}'
        nref = strref(name.title())
        dref = strref(desc)
        b = psi_spl(sid, nref, dref, game)
        open(os.path.join(ovr, spl_name + '.SPL'), 'wb').write(b)
        open(os.path.join(ovr, spl_name + 'F.SPL'), 'wb').write(psi_fail_spl(b))   # DSPsionics.py: a failed check
        psi_rows.append((name.replace(' ', '_'), [spl_name, nref, disc, dref, *costs[sid]]))
    open(os.path.join(ovr, 'DSPSION.2DA'), 'w', encoding='utf-8', newline='\r\n').write(
        rules._table(['SPL', 'NAME_REF', 'DISCIPLINE', 'DESC_REF', 'COST', 'MAINT', 'ABILITY', 'MOD'], psi_rows, '*'))
    open(os.path.join(ovr, 'DSPSPOOL.2DA'), 'w', encoding='utf-8', newline='\r\n').write(
        rules._table(['STRREF'], [('NO_PSP', [strref(NO_PSP_TEXT)]), ('NO_CAST', [strref(NO_CAST_TEXT)])], '*'))
    open(os.path.join(ovr, 'DSPARTY.2DA'), 'w', encoding='utf-8', newline='\r\n').write('\n'.join(prow) + '\n')
    open(os.path.join(ovr, 'DSPREGEN.2DA'), 'w', encoding='utf-8', newline='\r\n').write('\n'.join(mrow) + '\n')
    return sum(len(ms) for _t, ms in parties)


if __name__ == '__main__':
    if sys.argv[1] == '--ds2-roster':    # pregens.py --ds2-roster <DS2 CHARSAVE.GFF>: what parties_ds2.txt copies
        for cid, name, comb, rec, psin, powers, book in ds2_roster(sys.argv[2]):
            if ds2_element(rec[27:30]):
                print(f'CHAR {cid} char_classes: {list(rec[27:30])}')
            xp, hp = struct.unpack_from('<iH', rec, 0)[0], struct.unpack_from('<H', rec, 8)[0]
            print(f'{cid} {name}: xp {xp} hp {hp} PSIN {psin}\n  psionics: {json.dumps(powers)}\n'
                  f'  saves: {list(rec[0x31:0x36])}  thac0: {comb[0x16]}' + (f'\n  spells: {book}' if book else ''))
        sys.exit(0)
    import paths
    R = Rules(sys.argv[1])
    for p, (title, ms) in enumerate(read(os.path.join(paths.SRC, 'pregens', sys.argv[2] if len(sys.argv) > 2
                                                      else 'parties.txt')), 1):
        for m in ms:
            f = build(m, R, f'party {p}', 'ds2' if 'ds2' in ''.join(sys.argv[2:3]) else 'ds1')
            print(f'{p} {describe(m, f, None):<55} hp {f["hp"]:<3} thac0 {f["thac0"]} saves {f["saves"]} xp {f["xp"]}')
