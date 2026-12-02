"""DS1 pre-generated parties: gemrb/pregens/parties.txt -> CREs, stub psionic SPLs and two 2DAs (Stage B).

Every number comes from the rule tables tools/rules.py wrote into the override (classes, clskills, xplevel, the
HP/THAC0/save tables, profs/profsmax/weapprof, skills), so a pregen is what the BG2-style chargen would build:
  DSPG<p><m>.CRE   party p (1-5), member m (1-4); template: the GemRB demo's protagon.cre (PC animation)
  DSPS<id>.SPL     a psionic power as an innate SPL without effects (psionics are stubbed; id = DS1 SPIN id)
  DSPARTY.2DA      party rows 1..5: NAME_REF (the picker's title)
  DSPREGEN.2DA     member rows: PARTY, CRE, DESC_REF (picker line), PSI1..PSI3 (SPLs SetupGame.py teaches)
The CRE carries race, class (multi = the combo row; dual = the pair's row and MC_WAS of the old class), kit,
gender, alignment, abilities, levels, XP, HP, THAC0, saves, portraits, thief skills and proficiency stars
(opcode 233 effects). A rule broken in parties.txt stops the build with the member's name.
Usage: pregens.py <override dir> checks parties.txt against the tables there (no writes).
"""
import json, os, struct, sys

sys.path.insert(0, os.path.dirname(__file__))
import rules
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
        lines = [ln.split() for ln in open(path).read().splitlines()[2:] if ln.strip()]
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
        t = lambda n: Table(os.path.join(ovr, n + '.2DA'))
        self.classes, self.clskills, self.xp = t('CLASSES'), t('CLSKILLS'), t('XPLEVEL')
        self.thac0, self.races, self.profs = t('THAC0'), t('RACES'), t('PROFS')
        self.profsmax, self.weapprof, self.skills = t('PROFSMAX'), t('WEAPPROF'), t('SKILLS')
        self.hpcon, self.clreq, self.ovr = t('HPCONBON'), t('ABCLASRQ'), ovr
        self._t = {}

    def table(self, name):
        if name not in self._t:
            self._t[name] = Table(os.path.join(self.ovr, name.upper() + '.2DA'))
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


def build(m, R, where):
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
    kit = 0x40000 if 'gladiator' in keys else 0
    need(not (kit and len(keys) > 1), 'gladiators never multi-class')
    try:
        row, order = R.row_of(keys + ([dual[0]] if dual else []))
    except KeyError:
        need(False, f'no class row for {keys}')
    if not dual:
        need(R.classes.get(row if not kit else 'FIGHTER', rrow) == 1, f'{rrow} cannot be {row}')
    stats = m['stats']
    need(len(stats) == 6, 'stats: six values')
    for s, v, mod in zip(rules.STATS, stats, mods):
        need(rules.ROLL_MIN <= v - mod <= rules.ROLL_MAX, f'{s} {v}: roll {v - mod} outside 8-20')
    req_rows = [rules.GLADIATOR['row']] if kit else [rules.BASE[rules._engine_key(k)]['row'] for k in order]
    for rq in req_rows:
        for s, v in zip(rules.STATS, stats):
            need(v >= R.clreq.get(rq, 'MIN_' + s), f'{s} {v} below the {rq} minimum')
    need(m['align'] in ALIGN, 'align')
    # XP and levels (DS1 creation: STARTXP, shared evenly by a multi-class; a dual's old class keeps its level)
    keys = [rules._engine_key(k) for k in keys]
    new_row = R.row_of(keys)[0]
    xp = R.clskills.get(new_row, 'STARTXP')
    share = xp // len(keys)
    levels = {k: R.level(k, share) for k in keys}
    if dual:
        levels[dual[0]] = dual[1]
        need(levels[keys[0]] > dual[1], 'the new class must pass the old level (both active)')
    lv = [levels[k] for k in order]
    con = stats[2]
    if dual:
        old, new = R.hp(dual[0], dual[1], con), R.hp(keys[0], levels[keys[0]], con)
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
    need(all(p in PSI_POWERS for p in psi), f'unknown psionic power in {psi}')
    need(len(psi) == (3 if 'psionicist' in keys else 1), 'psionics: 1 wild talent, a psionicist 3 powers')
    mc = R.classes.get(R.row_of([dual[0]])[0], 'MC_WAS_ID') if dual else 0
    return dict(race=rid, cls=R.classes.get(row, 'ID'), kit=kit, row=row, levels=lv, xp=xp, hp=hp, thac0=thac0,
                saves=saves, stars=stars, skills=skills, psi=[PSI_POWERS[p] for p in psi], mc=mc)


def describe(m, f, strref):
    """The picker line: 'Torvak: male mul gladiator 3'."""
    race = RACE[m['race']][3].lower()
    if f['kit']:
        cls = 'gladiator %d' % f['levels'][0]
    else:
        names = [rules.BASE[ROW_KEY[t]]['name'].lower() for t in Rules._split(f['row'])]
        cls = '/'.join(names) + ' ' + '/'.join(map(str, f['levels']))
    if m.get('dual'):
        cls += ' (dual-classed)'
    return f"{m['name']}: {'male' if m['sex'] == 'M' else 'female'} {race} {cls}"


def make_cre(template, m, f, name_ref, script_name):
    b = bytearray(template)
    struct.pack_into('<iiI', b, 0x08, name_ref, name_ref, f['mc'])
    struct.pack_into('<II', b, 0x14, 0, f['xp'])
    struct.pack_into('<HH', b, 0x24, f['hp'], f['hp'])
    b[0x34:0x3C] = F.resref(m['portrait'] + 'S')
    b[0x3C:0x44] = F.resref(m['portrait'] + 'L')
    b[0x52] = f['thac0']
    for k, v in enumerate(f['saves']):
        b[0x54 + k] = v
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
    b[0x280:0x2A0] = script_name.encode('ascii').ljust(32, b'\x00')
    # no items (the demo's ruby goes): every slot empty, the fist selected
    slots, = struct.unpack_from('<I', b, 0x2B8)
    struct.pack_into('<I', b, 0x2C0, 0)
    for w in range(38):
        struct.pack_into('<h', b, slots + 2 * w, -1)
    struct.pack_into('<hh', b, slots + 2 * 38, 1000, 0)
    effects = [F.eff_v1(F.FX_PROFICIENCY, n, stat) for n, stat in f['stars']]
    b[0x33] = 0                                             # EFF v1 blocks
    struct.pack_into('<II', b, 0x2C4, len(b), len(effects))
    return bytes(b + b''.join(effects))


def make_base_cre(template):
    """Clean empty PC template (DSBASE.CRE) for custom chargen: protagon without the demo ruby, kit 0."""
    b = bytearray(template)
    struct.pack_into('<I', b, 0x10, 0)                      # IE_MC_FLAGS
    struct.pack_into('<II', b, 0x14, 0, 0)                  # XPVALUE, XP
    struct.pack_into('<HH', b, 0x24, 1, 1)                  # HP
    b[0x33] = 0                                             # EFF v1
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


# The PC template (demo protagon.cre) uses animation 0xC800 = CHMB1, IE_ANI_CODE_MIRROR, but the demo ships
# only CHMB1G11 (stand/walk) and CHMB1G17 (awake). Every other stance asks GemRB for a missing BAM and logs
# "Couldn't create animationfactory" each frame (READY -> CHMB1G1, e.g. in dialog). Until the PCs get real
# Dark Sun sprites, each missing file is a copy of G11 whose cycle c shows G11's cycle c % 9 (all VHR stance
# offsets are multiples of 9, so the orientation is right; every stance looks like standing).
PC_ANIM = 'CHMB1'
PC_ANIM_SUFFIXES = ('G1', 'G12', 'G13', 'G14', 'G15', 'G16', 'G18', 'G19', 'CA',
                    'A1', 'A2', 'A3', 'A4', 'A5', 'A6', 'A7', 'A8', 'A9', 'SA', 'SX', 'SS')
PC_ANIM_CYCLES = 99                                         # highest VHR cycle: get-up 81 + 8 orientations


def stand_placeholder_bam(g11):
    """G11 (9 cycles, BAM V1) -> the same frames with PC_ANIM_CYCLES cycles, cycle c = G11 cycle c % 9."""
    assert g11[:8] == b'BAM V1  ', g11[:8]
    nf, nc, ck, fo, po, lo = struct.unpack_from('<HBBIII', g11, 8)
    ct = fo + nf * 12                                       # cycle table follows the frame entries
    cycles = [struct.unpack_from('<HH', g11, ct + 4 * c) for c in range(nc)]
    end = ct + 4 * nc
    grow = 4 * (PC_ANIM_CYCLES - nc)
    assert po >= end and lo >= end, 'palette/lookup table before the cycle table'
    out = bytearray(g11[:ct])
    struct.pack_into('<HBBIII', out, 8, nf, PC_ANIM_CYCLES, ck, fo, po + grow, lo + grow)
    for f in range(nf):                                     # frame data offsets (bit 31 = not RLE) move too
        v, = struct.unpack_from('<I', out, fo + f * 12 + 8)
        if (v & 0x7FFFFFFF) >= end:
            struct.pack_into('<I', out, fo + f * 12 + 8, v + grow)
    for c in range(PC_ANIM_CYCLES):
        out += struct.pack('<HH', *cycles[c % nc])
    return bytes(out + g11[end:])


def pc_anim_placeholders(ovr):
    """Writes the missing CHMB1 stance BAMs (see PC_ANIM) into ovr; returns how many."""
    names = {f.upper(): f for f in os.listdir(ovr)}
    g11 = names.get(f'{PC_ANIM}G11.BAM')
    if not g11:
        return 0
    bam = stand_placeholder_bam(open(os.path.join(ovr, g11), 'rb').read())
    n = 0
    for s in PC_ANIM_SUFFIXES:
        if f'{PC_ANIM}{s}.BAM' not in names:
            open(os.path.join(ovr, f'{PC_ANIM}{s}.BAM'), 'wb').write(bam)
            n += 1
    return n


def psi_spl(name_ref):
    s = bytearray(rules.spl([]))
    struct.pack_into('<ii', s, 0x08, name_ref, name_ref)
    return bytes(s)


def compile(src, ovr, template, strref):
    """Writes the CREs, DSBASE.CRE, all 34 stub psionic SPLs, DSPSION.2DA and pregen 2DAs into ovr."""
    parties = read(src)
    R = Rules(ovr)
    assert len(parties) == 5, f'{len(parties)} parties'
    prow = ['2DA V1.0', '-1', ' ' * 8 + 'NAME_REF']
    mrow = ['2DA V1.0', '*', ' ' * 8 + 'PARTY  CRE       DESC_REF  ' + '  '.join(f'PSI{i + 1}    ' for i in range(PSI_MAX))]
    for p, (title, members) in enumerate(parties, 1):
        assert len(members) == PARTY_SIZE, f'party {p}: {len(members)} members'
        prow.append(f'{p:<8}{strref(title)}')
        for i, m in enumerate(members, 1):
            f = build(m, R, f'party {p}')
            cre = f'DSPG{p}{i}'
            open(os.path.join(ovr, cre + '.CRE'), 'wb').write(make_cre(template, m, f, strref(m['name']), cre))
            psi = [f'DSPS{x}' for x in f['psi']] + ['*'] * (PSI_MAX - len(f['psi']))
            mrow.append(f'P{p}M{i:<6}{p:<7}{cre:<10}{strref(describe(m, f, strref)):<10}' +
                        ''.join(f'{x:<9}' for x in psi))
    # clean empty PC template for custom chargen
    open(os.path.join(ovr, 'DSBASE.CRE'), 'wb').write(make_base_cre(template))
    pc_anim_placeholders(ovr)
    # all 34 DS1 psionic powers as stub innate SPLs + DSPSION.2DA for chargen
    psi_rows = []
    for sid, name, disc, desc in PSI_LIST:
        spl_name = f'DSPS{sid}'
        nref = strref(name.title())
        dref = strref(desc)
        open(os.path.join(ovr, spl_name + '.SPL'), 'wb').write(psi_spl(nref))
        psi_rows.append((name.replace(' ', '_'), [spl_name, nref, disc, dref]))
    open(os.path.join(ovr, 'DSPSION.2DA'), 'w', newline='\r\n').write(
        rules._table(['SPL', 'NAME_REF', 'DISCIPLINE', 'DESC_REF'], psi_rows, '*'))
    open(os.path.join(ovr, 'DSPARTY.2DA'), 'w').write('\n'.join(prow) + '\n')
    open(os.path.join(ovr, 'DSPREGEN.2DA'), 'w').write('\n'.join(mrow) + '\n')
    return sum(len(ms) for _t, ms in parties)


if __name__ == '__main__':
    import paths
    R = Rules(sys.argv[1])
    for p, (title, ms) in enumerate(read(os.path.join(paths.SRC, 'pregens', 'parties.txt')), 1):
        for m in ms:
            f = build(m, R, f'party {p}')
            print(f'{p} {describe(m, f, None):<55} hp {f["hp"]:<3} thac0 {f["thac0"]} saves {f["saves"]} xp {f["xp"]}')
