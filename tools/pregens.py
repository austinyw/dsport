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
# DS1 psionic powers (opends spell-catalogue-ds1: SPIN ids 139-172, level P)
PSI_POWERS = {n: 139 + i for i, n in enumerate([
    'DETONATE', 'DISINTEGRATE', 'PROJECT FORCE', 'BALLISTIC ATTACK', 'CONTROL BODY', 'INERTIAL BARRIER',
    'ANIMAL AFFINITY', 'ENERGY CONTAINMENT', 'LIFE DRAINING', 'ABSORB DISEASE', 'ADRENALIN CONTROL', 'BIOFEEDBACK',
    'BODY WEAPONRY', 'CELL ADJUSTMENT', 'DISPLACEMENT', 'ENHANCED STRENGTH', 'FLESH ARMOR', 'GRAFT WEAPON',
    'LEND HEALTH', 'SHARE STRENGTH', 'DOMINATION', 'MASS DOMINATION', 'PSYCHIC CRUSH', 'SUPERIOR INVISIBILITY',
    'TOWER OF IRON WILL', 'EGO WHIP', 'ID INSINUATION', 'INTELLECT FORTRESS', 'MENTAL BARRIER', 'MIND BAR',
    'MIND BLANK', 'PSIONIC BLAST', 'SYNAPTIC STATIC', 'THOUGHT SHIELD'])}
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


def psi_spl(name_ref):
    s = bytearray(rules.spl([]))
    struct.pack_into('<ii', s, 0x08, name_ref, name_ref)
    return bytes(s)


def compile(src, ovr, template, strref):
    """Writes the CREs, SPLs and 2DAs into ovr; returns the number of members."""
    parties = read(src)
    R = Rules(ovr)
    assert len(parties) == 5, f'{len(parties)} parties'
    prow = ['2DA V1.0', '-1', ' ' * 8 + 'NAME_REF']
    mrow = ['2DA V1.0', '*', ' ' * 8 + 'PARTY  CRE       DESC_REF  ' + '  '.join(f'PSI{i + 1}    ' for i in range(PSI_MAX))]
    psis = set()
    for p, (title, members) in enumerate(parties, 1):
        assert len(members) == PARTY_SIZE, f'party {p}: {len(members)} members'
        prow.append(f'{p:<8}{strref(title)}')
        for i, m in enumerate(members, 1):
            f = build(m, R, f'party {p}')
            cre = f'DSPG{p}{i}'
            open(os.path.join(ovr, cre + '.CRE'), 'wb').write(make_cre(template, m, f, strref(m['name']), cre))
            psi = [f'DSPS{x}' for x in f['psi']] + ['*'] * (PSI_MAX - len(f['psi']))
            psis.update(f['psi'])
            mrow.append(f'P{p}M{i:<6}{p:<7}{cre:<10}{strref(describe(m, f, strref)):<10}' +
                        ''.join(f'{x:<9}' for x in psi))
    for name, sid in PSI_POWERS.items():
        if sid in psis:
            open(os.path.join(ovr, f'DSPS{sid}.SPL'), 'wb').write(psi_spl(strref(name.title())))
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
