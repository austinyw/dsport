"""Check that every creature animation the game uses has a BAM for each stance GemRB can ask for.

Stock GemRB (0.9.5 and master) crashes in PlaySequenceCore when a scripted PlaySequence/SetSequence
puts an actor into a stance whose BAM is missing (tasks/gemrb-crash-missing-animation); drawing a
missing stance only logs `Couldn't create animationfactory`. So the build:
  - warns for every animation id (from a CRE or a scripted Polymorph) whose stance BAMs are not all shipped;
  - fails when a compiled script's PlaySequence/SetSequence/PlaySequenceGlobal reaches such a stance
    on a creature it can resolve (the script's owner, ActionOverride or the object's script name).

BAM names follow CharAnimations::GetAnimResRef (gemrb/core/CharAnimations.cpp) by avatars.2da TYPE,
for the types the port uses: 0 CODE_MIRROR (VHR suffixes, unarmed weapon type), 3 TWO_FILES,
6 TWENTYTWO (MHR suffixes, every weapon type: the 3D-rendered animations of tools/sprite3d.py),
9 TWO_FILES_3 (MMR suffixes, the pilot's rendered type), 11 FOUR_FRAMES, 13 FRAGMENT,
21 TWO_FILES_5 (the DS1 creatures and party figures, tools/sprites.py creature_bam).
Other types are reported as not modelled. The rendered animations in gemrb/sprite3d.json that the build added
to avatars.2da are checked for every stance even when no CRE or script uses them yet.

Usage: check_anims.py [game dir]   (default: this checkout's build game); --selftest checks the names.
"""
import os, re, struct, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

# stances (CharAnimations.h IE_ANI_*); PST_START (18) is pst-only
ATTACK, AWAKE, CAST, CONJURE, DAMAGE, DIE, HEAD_TURN, READY, SHOOT, TWITCH, WALK, \
    ATTACK_SLASH, ATTACK_BACKSLASH, ATTACK_JAB, EMERGE, HIDE, SLEEP, GET_UP = range(18)
STANCES = range(18)
STANCE_NAMES = ('ATTACK', 'AWAKE', 'CAST', 'CONJURE', 'DAMAGE', 'DIE', 'HEAD_TURN', 'READY', 'SHOOT',
                'TWITCH', 'WALK', 'ATTACK_SLASH', 'ATTACK_BACKSLASH', 'ATTACK_JAB', 'EMERGE', 'HIDE',
                'SLEEP', 'GET_UP')

CODE_MIRROR, TWO_FILES, TWENTYTWO, TWO_FILES_3, FOUR_FRAMES, FRAGMENT, TWO_FILES_5 = 0, 3, 6, 9, 11, 13, 21

# AddVHRSuffix with WeaponType 0 (1H/unarmed) and RangedType 0; HEAD_TURN picks one of two at random,
# HIDE appends nothing (the bare prefix)
_VHR = {ATTACK: ('a1',), ATTACK_SLASH: ('a1',), ATTACK_BACKSLASH: ('a3',), ATTACK_JAB: ('a5',),
        AWAKE: ('g17',), CAST: ('ca',), CONJURE: ('ca',), DAMAGE: ('g14',), DIE: ('g15',),
        GET_UP: ('g19',), EMERGE: ('g19',), HEAD_TURN: ('g12', 'g18'), HIDE: ('',), READY: ('g1',),
        SHOOT: ('sa',), SLEEP: ('g16',), TWITCH: ('g16',), WALK: ('g11',)}
# AddMMRSuffix (mirror false): one file per stance, plus <name>E for orientations 10-15; HIDE has no suffix
_MMR = {ATTACK: 'a1', ATTACK_SLASH: 'a1', ATTACK_BACKSLASH: 'a1', SHOOT: 'a4', ATTACK_JAB: 'a2',
        AWAKE: 'sd', READY: 'sd', CONJURE: 'ca', CAST: 'sp', HEAD_TURN: 'sc', DAMAGE: 'gh', DIE: 'de',
        GET_UP: 'gu', EMERGE: 'gu', HIDE: '', SLEEP: 'sl', TWITCH: 'tw', WALK: 'wk'}
# AddMHRSuffix (TYPE 6, the 3D-rendered animations of tools/sprite3d.py): per weapon type 1H, 2H, 2W (the
# attacks), RangedType bow, crossbow, sling (SHOOT); <name>E for orientations 10-15; HIDE has no suffix
_MHR = {ATTACK: ('a1', 'a2', 'a7'), ATTACK_SLASH: ('a1', 'a2', 'a7'), ATTACK_BACKSLASH: ('a3', 'a4', 'a8'),
        ATTACK_JAB: ('a5', 'a6', 'a9'), SHOOT: ('sa', 'sx', 'a1'), CAST: ('ca',), CONJURE: ('ca',), HIDE: ('',),
        **{st: ('g1',) for st in (READY, DAMAGE, DIE, GET_UP, EMERGE, HEAD_TURN, AWAKE, SLEEP, TWITCH, WALK)}}
# AddTwoFiles5Suffix: these stances are in <prefix>g2, the rest in g1
_G2 = {ATTACK, SHOOT, ATTACK_BACKSLASH, ATTACK_JAB, CONJURE, ATTACK_SLASH, CAST}
# AddFFSuffix: one file group per stance, then the part number 1-4
_FF = {WALK: 'g1', ATTACK: 'g3', ATTACK_SLASH: 'g3', SHOOT: 'g3', ATTACK_BACKSLASH: 'g3',
       ATTACK_JAB: 'g3', CAST: 'g3', CONJURE: 'g3', HEAD_TURN: 'g2', HIDE: 'g2', AWAKE: 'g2',
       READY: 'g2', DAMAGE: 'g2', DIE: 'g2', GET_UP: 'g2', EMERGE: 'g2', SLEEP: 'g2', TWITCH: 'g2'}


def stance_bams(anim_type, prefix, stance):
    """BAM resrefs (upper case) GemRB loads for `stance` of an animation, or None if the type is not modelled."""
    p = prefix.upper()
    if anim_type == CODE_MIRROR:
        names = [p + s for s in _VHR[stance]]
    elif anim_type == TWO_FILES:                         # AddTwoFileSuffix: g1, plus g1e for the east-facing half
        names = [p + 'G1', p + 'G1E']
    elif anim_type == TWO_FILES_5:                       # AddTwoFiles5Suffix: g2 for the attack-like stances
        names = [p + ('G2' if stance in _G2 else 'G1')]
    elif anim_type == TWENTYTWO:
        names = [p + s + e for s in _MHR[stance] for e in ('', 'e')]
    elif anim_type == TWO_FILES_3:
        names = [p + _MMR[stance], p + _MMR[stance] + 'e']
    elif anim_type == FOUR_FRAMES:
        names = [p + _FF[stance] + str(part) for part in range(1, 5)]
    elif anim_type == FRAGMENT:                           # the prefix itself, cycle by orientation
        names = [p]
    else:
        return None
    return [n.upper()[:8] for n in names]


def read_avatars(path):
    """avatars.2da -> {anim id: (TYPE, [distinct AT_1..AT_4 prefixes])}."""
    rows = open(path).read().split('\n')
    head = rows[2].split()
    ti = head.index('TYPE') + 1
    out = {}
    for r in rows[3:]:
        c = r.split()
        if len(c) <= ti:
            continue
        try:
            aid = int(c[0], 0)
        except ValueError:
            continue
        out[aid] = (int(c[ti]), list(dict.fromkeys(x for x in c[1:ti] if x != '*')))
    return out


def shipped_bams(game):
    """Upper-case resrefs of every BAM in override/ and chitin.key."""
    have = set()
    ovr = os.path.join(game, 'override')
    for f in os.listdir(ovr):
        b, e = os.path.splitext(f)
        if e.lower() == '.bam':
            have.add(b.upper())
    key = os.path.join(game, 'chitin.key')
    if os.path.isfile(key):
        d = open(key, 'rb').read()
        _, nres, _, roff = struct.unpack_from('<IIII', d, 8)
        for i in range(nres):
            name, typ = struct.unpack_from('<8sH', d, roff + 14 * i)
            if typ == 0x3e8:
                have.add(name.rstrip(b'\0').decode('latin-1').upper())
    return have


def read_cres(ovr):
    """{CRE resref: (anim id, script name, [script resrefs])} of every CRE V1.0 in `ovr`."""
    out = {}
    for f in os.listdir(ovr):
        b, e = os.path.splitext(f)
        if e.lower() != '.cre':
            continue
        d = open(os.path.join(ovr, f), 'rb').read()
        if d[:8] != b'CRE V1.0' or len(d) < 0x2a0:
            continue
        cstr = lambda o, n: d[o:o + n].split(b'\0')[0].decode('latin-1').upper()
        scripts = [s for s in (cstr(o, 8) for o in (0x248, 0x250, 0x258, 0x260, 0x268)) if s and s != 'NONE']
        out[b.upper()] = (struct.unpack_from('<I', d, 0x28)[0], cstr(0x280, 32), scripts)
    return out


def read_action_ids(path):
    """action.ids -> {lower-case name: id}."""
    out = {}
    for ln in open(path).read().split('\n')[1:]:
        c = ln.split(None, 1)
        if len(c) == 2 and '(' in c[1]:
            try:
                out.setdefault(c[1].split('(')[0].strip().lower(), int(c[0], 0))
            except ValueError:
                pass
    return out


SEQUENCE_ACTIONS = ('playsequence', 'setsequence', 'playsequenceglobal')   # all go through PlaySequenceCore
MYSELF = 1                                                                 # object.ids


def script_uses(ovr):
    """Scan compiled scripts -> (sequence uses [(script, target, stances)], polymorph anim ids {id: [script]}).
    target is ('owner',) for the script's owner, ('name', script name), or ('other', text) if unresolvable."""
    from plain import baf
    ids = read_action_ids(os.path.join(ovr, 'action.ids'))
    seq = {ids[n] for n in SEQUENCE_ACTIONS if n in ids}
    poly = ids.get('polymorph')
    # read_bcs requires a line of decimal digits followed by OB for every
    # action. Only decode scripts that could contain one of the wanted ids.
    wanted = seq | ({poly} if poly is not None else set())
    if not wanted:
        return [], {}
    action_id = re.compile(r'\n0*(?:' + '|'.join(map(str, wanted)) + r')OB')
    uses, polys = [], {}
    for f in sorted(os.listdir(ovr)):
        b, e = os.path.splitext(f)
        if e.lower() != '.bcs':
            continue
        try:
            with open(os.path.join(ovr, f), encoding='latin-1') as src:
                text = src.read()
            if not action_id.search(text):
                continue
            blocks = baf.read_bcs(text)
        except baf.BafError:
            continue                                      # the BCS checks report those
        for blk in blocks:
            for _, acts in blk['responses']:
                for a in acts:
                    if a['id'] == poly:
                        polys.setdefault(a['ints'][0], []).append(b.upper())
                    if a['id'] not in seq:
                        continue
                    if a['id'] == ids.get('playsequenceglobal'):
                        stances = list(STANCES)          # the value comes from a variable
                    else:
                        v = a['ints'][0]
                        stances = [{AWAKE: EMERGE, EMERGE: AWAKE}.get(v, v)]   # PlaySequenceCore swaps them
                    uses.append((b.upper(), _target(a['objs']), stances))
    return uses, polys


def _target(objs):
    o = objs[1] or objs[0]                              # the object parameter, else the ActionOverride actor
    if o is None:
        return ('owner',)
    if o['name']:
        return ('name', o['name'].upper())
    if not any(o['fields']) and [x for x in o['filters'] if x] == [MYSELF]:
        return ('owner',)
    return ('other', repr(o))


def check(game):
    """-> (warnings, errors), both lists of text lines."""
    ovr = os.path.join(game, 'override')
    avatars = read_avatars(os.path.join(ovr, 'avatars.2da'))
    have = shipped_bams(game)
    cres = read_cres(ovr)
    uses, polys = script_uses(ovr)
    used = {}                                           # anim id -> [who uses it]
    for name, (aid, _, _) in sorted(cres.items()):
        used.setdefault(aid, []).append(name)
    for aid, scripts in polys.items():
        used.setdefault(aid, []).extend(f'Polymorph in {s}' for s in scripts)
    import sprite3d                                     # rendered animations the build added
    for e in sprite3d.read_table():
        if e['anim'] in avatars:
            used.setdefault(e['anim'], []).append('gemrb/sprite3d.json')

    def missing(aid, stances=STANCES):
        """-> {stance: [missing BAMs]}, or a text reason when the id can't be checked."""
        if aid not in avatars:
            return 'no avatars.2da row'
        typ, prefixes = avatars[aid]
        out = {}
        for st in stances:
            for p in prefixes:
                names = stance_bams(typ, p, st)
                if names is None:
                    return f'TYPE {typ} not modelled'
                miss = [n for n in names if n not in have]
                if miss:
                    out.setdefault(st, []).extend(miss)
        return out

    warnings, errors = [], []
    for aid in sorted(used):
        m = missing(aid)
        if not m:
            continue
        who = used[aid]
        whos = ', '.join(who[:4]) + (f' +{len(who) - 4}' if len(who) > 4 else '')
        if isinstance(m, str):
            warnings.append(f'0x{aid:04x}: {m} (used by {whos})')
            continue
        bams = sorted({n for v in m.values() for n in v})
        warnings.append(f'0x{aid:04x} {avatars[aid][1][0]}: missing {" ".join(bams)} '
                        f'({len(m)}/{len(STANCES)} stances; used by {whos})')
    for script, tgt, stances in uses:
        if tgt[0] == 'owner':
            targets = [n for n, (_, _, sc) in cres.items() if script in sc]
        elif tgt[0] == 'name':
            targets = [n for n, (_, sn, _) in cres.items() if sn == tgt[1]]
        else:
            targets = []
        if not targets:
            warnings.append(f'{script}: stance change on an actor this check cannot resolve ({tgt[-1]})')
            continue
        for n in targets:
            m = missing(cres[n][0], stances)
            if m:
                what = m if isinstance(m, str) else '; '.join(
                    f'{STANCE_NAMES[s]}: {" ".join(v)}' for s, v in sorted(m.items()))
                errors.append(f'{script}: PlaySequence/SetSequence on {n} (0x{cres[n][0]:04x}) would crash '
                              f'stock GemRB: {what}')
    return warnings, errors


def report(game):
    """Print the check for the build; -> True if the build must fail."""
    warnings, errors = check(game)
    for w in warnings:
        print('  anims: WARNING', w)
    for e in errors:
        print('  anims: ERROR', e)
    if not warnings and not errors:
        print('  anims: every creature animation has all its stance BAMs')
    return bool(errors)


def _selftest_check(d, av):
    """check() on a fake game: D0000 complete, CHMB1 with stand/walk only; scripts change stances."""
    from plain import baf
    ovr = os.path.join(d, 'override')
    os.makedirs(ovr)
    open(os.path.join(ovr, 'avatars.2da'), 'w').write('\n'.join(av) + '\n')
    open(os.path.join(ovr, 'action.ids'), 'w').write('IDS V1.0\n146 Polymorph(I:AnimationType*)\n'
                                                     '345 SetSequence(I:Sequence*)\n')
    for n in ('D0000G1', 'D0000G1E', 'CHMB1G11', 'CHMB1G17', 'CHMB2G11'):
        open(os.path.join(ovr, n + '.bam'), 'wb').write(b'')

    def cre(name, aid, script, sname):
        b = bytearray(0x2d4)
        b[:8] = b'CRE V1.0'
        struct.pack_into('<I', b, 0x28, aid)
        b[0x248:0x248 + len(script)] = script.encode()
        b[0x280:0x280 + len(sname)] = sname.encode()
        open(os.path.join(ovr, name + '.CRE'), 'wb').write(bytes(b))
    cre('MAN', 0x7000, 'MANSCR', 'MAN')
    cre('HERO', 0xc800, 'HEROSCR', 'HERO')

    def act(aid, objs, i0):
        return {'id': aid, 'objs': objs, 'ints': [i0, 0, 0], 'point': (0, 0), 'strs': ['', '']}
    named = lambda n: dict(baf.new_obj(), name=n)

    def bcs(name, acts):
        open(os.path.join(ovr, name + '.BCS'), 'w').write(baf.write_bcs([{'triggers': [], 'responses': [(100, acts)]}]))
    bcs('MANSCR', [act(345, [None, None, None], READY), act(345, [named('HERO'), None, None], WALK)])
    bcs('AREASCR', [act(345, [named('HERO'), None, None], DAMAGE), act(146, [None, None, None], 0x7000)])
    warnings, errors = check(d)
    bad = []
    if len(errors) != 1 or 'HERO' not in errors[0] or 'DAMAGE: CHMB1G14 CHMB2G14' not in errors[0]:
        bad.append(f'check errors: {errors}')
    if len(warnings) != 1 or not warnings[0].startswith('0xc800 CHMB1: missing') or 'used by HERO' not in warnings[0]:
        bad.append(f'check warnings: {warnings}')
    return bad


def selftest():
    bad = []
    checks = [((CODE_MIRROR, 'chmb1', READY), ['CHMB1G1']),
              ((CODE_MIRROR, 'chmb1', HEAD_TURN), ['CHMB1G12', 'CHMB1G18']),
              ((CODE_MIRROR, 'rabb', HIDE), ['RABB']),
              ((CODE_MIRROR, 'rabb', ATTACK_JAB), ['RABBA5']),
              ((CODE_MIRROR, 'rabb', CONJURE), ['RABBCA']),
              ((TWO_FILES, 'D0000', DIE), ['D0000G1', 'D0000G1E']),
              ((TWO_FILES, 'DPC00', WALK), ['DPC00G1', 'DPC00G1E']),
              ((TWO_FILES_5, 'DPC00', WALK), ['DPC00G1']),
              ((TWO_FILES_5, 'D0001', ATTACK_SLASH), ['D0001G2']),
              ((TWO_FILES_3, 'D3HM', WALK), ['D3HMWK', 'D3HMWKE']),
              ((TWO_FILES_3, 'D3HM', ATTACK_JAB), ['D3HMA2', 'D3HMA2E']),
              ((TWO_FILES_3, 'D3HM', HIDE), ['D3HM', 'D3HME']),
              ((TWENTYTWO, 'D3HM', WALK), ['D3HMG1', 'D3HMG1E']),
              ((TWENTYTWO, 'D3HM', CONJURE), ['D3HMCA', 'D3HMCAE']),
              ((TWENTYTWO, 'D3HM', HIDE), ['D3HM', 'D3HME']),
              ((FOUR_FRAMES, 'MWYV', WALK), ['MWYVG11', 'MWYVG12', 'MWYVG13', 'MWYVG14']),
              ((FOUR_FRAMES, 'MWYV', CAST), ['MWYVG31', 'MWYVG32', 'MWYVG33', 'MWYVG34']),
              ((FOUR_FRAMES, 'MWYV', SLEEP), ['MWYVG21', 'MWYVG22', 'MWYVG23', 'MWYVG24']),
              ((FRAGMENT, 'SPSMPUFF', DAMAGE), ['SPSMPUFF']),
              ((5, 'MOGR', WALK), None)]
    for args, want in checks:
        got = stance_bams(*args)
        if got != want:
            bad.append(f'{args}: {got} != {want}')
    for t in (CODE_MIRROR, TWO_FILES, TWENTYTWO, TWO_FILES_3, FOUR_FRAMES, FRAGMENT, TWO_FILES_5):  # every stance has a name
        for st in STANCES:
            if not stance_bams(t, 'X', st):
                bad.append(f'type {t} stance {st}: no name')
    import sprite3d                                     # sprite3d.py bam writes every BAM a TYPE 6 stance loads
    mhr = sorted({n for st in STANCES for n in stance_bams(TWENTYTWO, 'D3HM', st)})
    if sprite3d.ANIM_TYPE != TWENTYTWO or mhr != sprite3d.bam_names('D3HM'):
        bad.append(f'sprite3d.bam_names {sprite3d.bam_names("D3HM")} != TYPE 6 names {mhr}')
    av = ['2DA V1.0', '*', ' AT_1 AT_2 AT_3 AT_4 TYPE SPACE', '0x7000 D0000 D0000 D0000 D0000 3 1',
          '0xc800 CHMB1 CHMB1 CHMB2 * 0 2']
    import tempfile
    with tempfile.TemporaryDirectory() as d:
        p = os.path.join(d, 'avatars.2da')
        open(p, 'w').write('\n'.join(av) + '\n')
        got = read_avatars(p)
        want = {0x7000: (3, ['D0000']), 0xc800: (0, ['CHMB1', 'CHMB2'])}
        if got != want:
            bad.append(f'read_avatars: {got} != {want}')
        bad += _selftest_check(d, av)
    print('selftest:', 'FAIL ' + '; '.join(bad) if bad else f'ok ({len(checks)} checks)')
    return 1 if bad else 0


if __name__ == '__main__':
    if sys.argv[1:] == ['--selftest']:
        sys.exit(selftest())
    if len(sys.argv) > 1:
        game = sys.argv[1]
    else:
        from paths import GAME as game
    sys.exit(1 if report(game) else 0)
