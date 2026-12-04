"""DS1 spells that creature spell sets list, as SPL V1 files (task creature-spell-spl).

  DSSP<id:03>.SPL   one per spell, id = DS1 SPIN id (Magic Missile DSSP009, Fireball DSSP028)
  DSP<shape><size>.PRO, projectl.ids   area projectiles of the area spells (task spell-area-projectiles)
  damage.2da, FIRE.wav, HIT_05-07.wav no damage hit animations, silent hit sounds (task spell-hit-animations)

Sources: the DS1 spell catalogue (ref/opends/docs/catalogues/spell-catalogue-ds1.md: range, duration, area,
damage dice, save, element mask "fx") and the DSUN.EXE reference (yuan-ti dsun-exe-reference.md: element bits,
"Without a save" effects, Blood Flow, Poisoned). Which spells: .okf/gameplay/creature-spell-sets.md.

Port choices (see .okf/gameplay/creature-spell-sets.md, "Spell files"):
- A spell scaling with caster level gets one extended header per level 1-9 (DS1 caps at 9); GemRB uses the
  highest header whose required level the caster has.
- A damaging spell with a save is save-for-half (feature block special word 2 = 1, GemRB IsSaveForHalfDamage);
  a spell with a condition is negated by the save.
- Area spells (AREA below) get a PRO V1.0 area projectile, listed in projectl.ids from 1 up (0 stays GemRB's
  default); their extended headers target a point (4) with projectile = ids value + 1. A burst explodes at the
  target at once (speed 0 puts it on the target point; GemRB's PEF_NO_TRAVEL would explode it at the caster),
  a line hits everyone from the caster to the target (PEF_LINE), a cone spreads from the caster (PAF_CONE).
  None hits its caster (PSF_IGNORE_CENTER): without it, Celgor's Fireball at the sligs in melee killed him in
  the arena bout (bout_pacing); DS1 spares the caster of a cone only (task spell-area-hits-caster).
- Units (DSUN.EXE, task spell-area-size-check): DS areas and ranges are in sixteenths of a DS cell, and a DS
  cell is 48 port px, so 3 px each. A circle's radius is its area (8BEB:086F doubles it, 612E:2DCC takes
  half): Fireball 80 = 5 cells = 240 px. A cone reaches area / 2 and spans 2 * atan2(5, 4) = 103 degrees
  (Cone of Cold's template 26: width s, length 2s/5; 612E:2982). A line is area / 2 wide (radius = area * 3/2).
- Ranges (8BEB:07F3): (record range + per level * caster level) * 4 sixteenths; a cone's range is its area
  (the port uses its reach, area / 2: a cone aimed farther in GemRB hits no one; bout_pacing failed so),
  touch (-1) 8 and a short reach (-2) 28 sixteenths. GemRB's range unit is 16 px across (Feet2Pixels), so
  IE range = sixteenths * 3 / 16. GemRB caps a casting range at the caster's visual range.

Usage: spells.py <override dir> writes them (the build calls write()); spells.py --selftest checks the files.
"""
import os
import struct
import sys

ROUND = 6                       # seconds
MAX_LEVEL = 9
# GemRB opcode 12 damage types (param2 high word); DS element bits (spell +0x13) map to the first that fits
DMG = {'crushing': 0, 'acid': 0x10000, 'cold': 0x20000, 'electricity': 0x40000, 'fire': 0x80000,
       'poison': 0x200000, 'magic': 0x400000}
SAVE = {'spells': 1, 'poison': 4}            # GemRB save flags: spell, death (death/poison in 2e)
WIZARD, PRIEST = 1, 2


def dmg(n, sides, bonus=0, kind='magic', save=None, half=True, timing=1, delay=0):
    """opcode 12: n d sides + bonus; save-for-half (or negates with half=False)."""
    return dict(op=12, p1=bonus, p2=DMG[kind], n=n, sides=sides, save=save, half=half and save is not None,
                timing=timing, dur=delay)


def cond(op, seconds, save='spells', p1=0, p2=0, timing=0):
    """a condition opcode lasting `seconds` (timing 0), or permanent until cured (timing 1)."""
    return dict(op=op, p1=p1, p2=p2, save=save, timing=timing, dur=seconds)


# SPIN id: (name, type, level, DS range, levelled, effects(level) -> [effect]); names from SPIN (catalogue)
SPELLS = {
    9: ('Magic Missile', WIZARD, 1, 720, True,      # ((lvl+1)/2) missiles of 1d4+1, no save
        lambda L: [dmg(1, 4, 1) for _ in range(min((L + 1) // 2, 5))]),
    19: ("Melf's Acid Arrow", WIZARD, 2, 800, False,  # 2d4 acid (DS Acid condition: not ported)
         lambda L: [dmg(2, 4, kind='acid')]),
    23: ('Stinking Cloud', WIZARD, 2, 90, False,    # 1d6 rounds helpless (eff 33), save vs poison
         lambda L: [cond(39, 4 * ROUND, 'poison', p2=1)]),   # opcode 39 sleep, p2 1: damage does not wake
    28: ('Fireball', WIZARD, 3, 120, True, lambda L: [dmg(L, 6, kind='fire', save='spells')]),
    33: ('Lightning Bolt', WIZARD, 3, 400, True, lambda L: [dmg(L, 6, kind='electricity', save='spells')]),
    46: ('Ice Storm', WIZARD, 4, 0, False, lambda L: [dmg(3, 10, kind='crushing')]),
    54: ('Turn Pebble to Boulder', WIZARD, 4, 50, False, lambda L: [dmg(6, 6, kind='crushing')]),
    59: ('Cone of Cold', WIZARD, 5, 0, True, lambda L: [dmg(L, 6, kind='cold', save='spells')]),
    73: ('Cause Light Wounds', PRIEST, 1, -2, False, lambda L: [dmg(1, 8)]),
    79: ('Cause Fear', PRIEST, 1, 30, True, lambda L: [cond(24, L * ROUND)]),               # panic
    87: ('Hold Person', PRIEST, 2, 200, True, lambda L: [cond(175, 2 * L * ROUND)]),        # hold
    96: ('Cause Blindness or Deafness', PRIEST, 3, -2, False, lambda L: [cond(74, 0, timing=1)]),  # blind
    98: ('Cause Disease', PRIEST, 3, -2, False,   # diseased: 1 HP every 10 s until cured
         lambda L: [cond(78, 0, p1=10, p2=3, timing=1)]),
    109: ('Blood Flow', PRIEST, 4, -2, False,     # others, if they fail: Paralyzed 1d4 rounds (own-side heal: no)
          lambda L: [cond(109, 3 * ROUND)]),
    115: ('Dehydrate', PRIEST, 4, -2, True, lambda L: [dmg(2, 6, L)]),
    120: ('Poison', PRIEST, 4, -2, False,         # Poisoned: dies (1000) when the count (10 rounds) runs out
          lambda L: [dmg(0, 0, 1000, 'poison', 'poison', half=False, timing=4, delay=10 * ROUND)]),
    132: ('Flame Strike', PRIEST, 5, 180, False, lambda L: [dmg(6, 8, kind='fire', save='spells')]),
    137: ('Slay Living', PRIEST, 5, 90, False,    # 4d8; unsaved: 1000 (DSUN "without a save")
          lambda L: [dmg(4, 8), dmg(0, 0, 1000, save='poison', half=False)]),
}


# SPIN id: (shape, DS area); Cone of Cold's area is 40 per level, one projectile per caster level
AREA = {23: ('B', 40), 28: ('B', 80), 46: ('B', 80), 132: ('B', 20), 33: ('L', 40), 59: ('C', 40)}
PAF_CONE, PEF_LINE, PSF_IGNORE_CENTER = 0x800, 0x4000, 16
CONE_WIDTH = 103   # degrees: 2 * atan2(5, 4), Cone of Cold's DS area template 26 (width 5, length 2)
# SPIN id: DS range added per caster level (the record's byte -0x04; DSUN.EXE 3CB4:0037 + 0x20 * (id - 1))
RANGE_PER_LEVEL = {9: 120, 28: 80, 33: 40, 46: 20, 54: 10, 59: 20}
PX_PER_SIXTEENTH = 3   # a DS cell (16 sixteenths) is 48 port px


def area_size(sid, level):
    shape, size = AREA[sid]
    return size * level if shape == 'C' else size


def explosion_radius(shape, size):
    """port px: a circle's radius is its DS area, a cone's reach and a line's half width are half of it."""
    return size * PX_PER_SIXTEENTH // (1 if shape == 'B' else 2)


def pro_name(shape, size):
    return f'DSP{shape}{size:03d}'


def projectiles():
    """[(name, shape, DS area)] in projectl.ids order (value = position + 1)."""
    out = []
    for sid, (shape, _) in AREA.items():
        for lv in (range(1, MAX_LEVEL + 1) if SPELLS[sid][4] else [1]):
            p = (pro_name(shape, area_size(sid, lv)), shape, area_size(sid, lv))
            if p not in out:
                out.append(p)
    return out


def pro(shape, size):
    """PRO V1.0 area projectile (0x300 bytes, GemRB PROImporter layout)."""
    b = bytearray(0x300)
    b[0:8] = b'PRO V1.0'
    ext = PEF_LINE if shape == 'L' else 0
    struct.pack_into('<HH', b, 0x08, 3, 0 if shape == 'B' else 20)   # type: area, speed (0: at the target)
    struct.pack_into('<I', b, 0x0c, PSF_IGNORE_CENTER)            # never the caster (as GemRB's cones)
    struct.pack_into('<I', b, 0x2c, ext)                          # GemRB extension flags
    struct.pack_into('<I', b, 0x200, PAF_CONE if shape == 'C' else 0)   # affects everyone, in sight
    struct.pack_into('<HH', b, 0x204, 0, explosion_radius(shape, size))   # trigger radius, explosion radius
    b[0x216], b[0x217] = 1, 0xff                                  # one explosion, no hardcoded explosion type
    struct.pack_into('<H', b, 0x224, CONE_WIDTH if shape == 'C' else 0)
    if shape == 'L':   # GemRB's DrawLine blits the travel BAM's frame at every path node without a null check
        b[0x104:0x104 + len(BOLT_BAM)] = BOLT_BAM.encode()
    return bytes(b)


BOLT_BAM = 'DSBOLT'


def bolt_bam():
    """the line projectiles' travel animation: one cycle of 3 flickering 12x12 sparks (blue-white)."""
    import numpy as np
    from ie import formats as F
    pal = [(0, 0, 0)] * 256
    pal[1:4] = [(255, 255, 255), (160, 200, 255), (60, 110, 255)]
    yy, xx = np.mgrid[0:12, 0:12]
    frames = []
    for r in (5, 4, 6):
        d = np.hypot(yy - 5.5, xx - 5.5)
        img = np.where(d < r * 0.4, 1, np.where(d < r * 0.7, 2, np.where(d < r, 3, 0))).astype(np.uint8)
        frames.append((img, 6, 6))
    return F.write_bam(frames, [[0, 1, 2]], pal)


def projectile_value(sid, level):
    """the SPL extended header's projectile field: projectl.ids value + 1 (1 = none)."""
    if sid not in AREA:
        return 1
    names = [p[0] for p in projectiles()]
    return names.index(pro_name(AREA[sid][0], area_size(sid, level))) + 2


def resref(sid):
    return f'DSSP{sid:03d}'


def ds_range(sid, level):
    """the DS range in sixteenths of a cell at caster level `level` (8BEB:07F3)."""
    rng = SPELLS[sid][3]
    if sid in AREA and AREA[sid][0] == 'C':   # DS aims a cone as far as its size, but it reaches only half:
        return area_size(sid, level) // 2   # GemRB casts once in range, so a farther aim hits no one
    if rng < 0:
        return {-1: 8, -2: 28}[rng]
    return (rng + RANGE_PER_LEVEL.get(sid, 0) * level) * 4


def ie_range(sid, level):
    return max(1, round(ds_range(sid, level) * PX_PER_SIXTEENTH / 16))


def feature(e, level):
    special = 0x10000 if e.get('half') else 0                 # word 2: IsSaveForHalfDamage
    save = SAVE[e['save']] if e.get('save') else 0
    return struct.pack('<HBBiiBBIBB8siiiiI', e['op'], 2, level, e['p1'], e['p2'], e['timing'], 1, e['dur'],
                       100, 0, b'', e.get('n', 0), e.get('sides', 0), save, 0, special)


def spl(sid, name_ref, desc_ref):
    name, kind, level, rng, levelled, effects = SPELLS[sid]
    levels = range(1, MAX_LEVEL + 1) if levelled else [1]
    hdr = bytearray(0x72)
    hdr[0:8] = b'SPL V1  '
    struct.pack_into('<ii', hdr, 0x08, name_ref, name_ref)
    struct.pack_into('<H', hdr, 0x1c, kind)
    struct.pack_into('<I', hdr, 0x34, level)
    struct.pack_into('<H', hdr, 0x38, 1)
    struct.pack_into('<ii', hdr, 0x50, desc_ref, desc_ref)
    exts, feats = b'', b''
    nfeat = 0
    for lv in levels:
        fx = [feature(e, level) for e in effects(lv)]
        ext = bytearray(0x28)
        if sid in AREA:
            ext[0], ext[0x0c], ext[0x0d] = 1, 4, 0                # standard, target a point
        else:
            ext[0], ext[0x0c], ext[0x0d] = 1, 1, 1                # standard, target living actor, 1 target
        struct.pack_into('<H', ext, 0x02, 2)                      # location: spell
        caster_level = lv if levelled else 2 * level - 1          # one header: the first level that casts it
        struct.pack_into('<HHH', ext, 0x0e, ie_range(sid, caster_level), lv, level)   # range, level, cast time
        struct.pack_into('<HH', ext, 0x1e, len(fx), nfeat)
        struct.pack_into('<H', ext, 0x26, projectile_value(sid, lv))   # 1: none (instant)
        exts += bytes(ext)
        feats += b''.join(fx)
        nfeat += len(fx)
    struct.pack_into('<IHIHH', hdr, 0x64, 0x72, len(levels), 0x72 + len(exts), 0, 0)
    return bytes(hdr) + exts + feats


def describe(sid):
    name, kind, level, *_ = SPELLS[sid]
    return f"{name}\n\n{'Wizard' if kind == WIZARD else 'Priest'} spell, level {level}. A spell DS1 creatures cast."


def write(ovr, strref):
    for sid in SPELLS:
        open(os.path.join(ovr, resref(sid) + '.SPL'), 'wb').write(
            spl(sid, strref(SPELLS[sid][0]), strref(describe(sid))))
    rows = ['IDS V1.0']
    for i, (name, shape, size) in enumerate(projectiles(), 1):
        open(os.path.join(ovr, name + '.PRO'), 'wb').write(pro(shape, size))
        rows.append(f'{i} {name}')
    open(os.path.join(ovr, 'projectl.ids'), 'w').write('\n'.join(rows) + '\n')
    open(os.path.join(ovr, BOLT_BAM + '.BAM'), 'wb').write(bolt_bam())
    open(os.path.join(ovr, 'damage.2da'), 'w').write(damage_2da())
    open(os.path.join(ovr, 'cgtable.2da'), 'w').write(cgtable_2da())
    for name in HIT_SOUNDS:
        open(os.path.join(ovr, name + '.wav'), 'wb').write(silent_wav())
    return len(SPELLS)


# GemRB's damage hit animations (Actor::PlayDamageAnimation), one row per damage level in its order: without a
# damage.2da (no unhardcoded/darksun) it falls back to BG2's BLOOD*, SPFIRIMP, SPBURN, SPSHKIMP, SPSPARKS, SHACID,
# SPDUSTY2, none of which DS1 has (task spell-hit-animations). '*' plays none.
DAMAGE_ROWS = ['CRIT', 'SMALL', 'MEDIUM', 'LARGE', 'FIRES', 'FIREM', 'FIREL', 'SPARKS', 'SPARKM', 'SPARKL',
               'ICES', 'ICEM', 'ICEL', 'ACIDS', 'ACIDM', 'ACIDL', 'DISINTS', 'DISINTM', 'DISINTL']
# hit sounds GemRB names in code (Actor::PlayHitSound): FIRE for fire damage, HIT_05 electricity, HIT_06 cold,
# HIT_07 magic (Magic Missile). Short silent stand-ins, so GemRB finds them instead of logging a missing sound.
HIT_SOUNDS = ['FIRE', 'HIT_05', 'HIT_06', 'HIT_07']


def damage_2da():
    rows = ['2DA V1.0', '*', '        MAIN      SPARKS    GRADIENT BLEND']
    rows += [f'{r:<8}*         *         -1       0' for r in DAMAGE_ROWS]
    return '\n'.join(rows) + '\n'


# GemRB's casting glows and sounds (SPLImporter GetCGSound, Spell::AddCastingGlow), indexed by the SPL's casting
# graphics word (+0x22, 0 in ours). Without our table it loads unhardcoded/shared/cgtable.2da, whose row 0 SOUND '*'
# reads as 0, so every cast looked up CHA_sm00 (CastingSounds + EnhancedCastingSounds in our gemrb.ini; task
# cha-sm00-sound-warning). DS1 has no IE casting glows or sounds: one '*' glow, SOUND -1 (none), '*' hit per row.
CG_ROWS = ['UNUSED0', 'UNUSED1', 'UNUSED2', 'UNUSED3', 'UNUSED4', 'UNUSED5', 'UNUSED6', 'UNUSED7', 'UNUSED8',
           'NECROMANCY', 'ALTERATION', 'ENCHANTMENT', 'ABJURATION', 'ILLUSION', 'CONJURATION', 'INVOCATION',
           'DIVINATION']


def cgtable_2da():
    rows = ['2DA V1.0', '*', '            RESREF    SOUND  EFFECT']
    rows += [f'{r:<12}*         -1     *' for r in CG_ROWS]
    return '\n'.join(rows) + '\n'


def silent_wav(ms=50, rate=22050):
    import io
    import wave
    buf = io.BytesIO()
    with wave.open(buf, 'wb') as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(rate)
        w.writeframes(b'\0\0' * (rate * ms // 1000))
    return buf.getvalue()


def parse(b):
    """header fields and [(level required, range, [feature dict])] of an SPL V1 (for the selftest)."""
    kind, = struct.unpack_from('<H', b, 0x1c)
    level, = struct.unpack_from('<I', b, 0x34)
    eo, en, fo = struct.unpack_from('<IHI', b, 0x64)
    heads = []
    for i in range(en):
        x = eo + 0x28 * i
        tgt, = struct.unpack_from('<B', b, x + 0x0c)
        rng, req = struct.unpack_from('<HH', b, x + 0x0e)
        proj, = struct.unpack_from('<H', b, x + 0x26)
        cnt, idx = struct.unpack_from('<HH', b, x + 0x1e)
        fx = []
        for j in range(idx, idx + cnt):
            f = struct.unpack_from('<HBBiiBBIBB8siiiiI', b, fo + 0x30 * j)
            fx.append(dict(op=f[0], target=f[1], p1=f[3], p2=f[4], timing=f[5], n=f[11], sides=f[12], save=f[13],
                           half=f[15] >> 16))
        heads.append((req, rng, fx, tgt, proj))
    return kind, level, heads


def selftest():
    bad = []
    def check(what, ok):
        if not ok:
            bad.append(what)
    for sid in SPELLS:
        b = spl(sid, 100, 101)
        check(f'{sid} size', len(b) == 0x72 + struct.unpack_from('<H', b, 0x68)[0] * 0x28 +
              sum(len(h[2]) for h in parse(b)[2]) * 0x30)
    kind, level, heads = parse(spl(9, 1, 2))
    check('MM wizard level 1', (kind, level) == (WIZARD, 1))
    check('MM 9 headers', [h[0] for h in heads] == list(range(1, 10)))
    check('MM missiles 1,1,2,2,3..5', [len(h[2]) for h in heads] == [1, 1, 2, 2, 3, 3, 4, 4, 5])
    f = heads[0][2][0]
    check('MM 1d4+1 magic, no save', (f['op'], f['n'], f['sides'], f['p1'], f['p2'], f['save'], f['target']) ==
          (12, 1, 4, 1, DMG['magic'], 0, 2))
    check('MM range (720 + 120) * 4 sixteenths = 630', heads[0][1] == 630)
    check('Cause Light Wounds short reach 28 sixteenths = 5', parse(spl(73, 1, 2))[2][0][1] == 5)
    check('Ice Storm range at caster level 7 = 105', [h[1] for h in parse(spl(46, 1, 2))[2]] == [105])
    check('Cone of Cold range = its reach', [h[1] for h in parse(spl(59, 1, 2))[2]][:3] == [4, 8, 11])
    check('cone 103 degrees', struct.unpack_from('<H', pro('C', 40), 0x224)[0] == 103)
    kind, level, heads = parse(spl(28, 1, 2))
    check('Fireball wizard level 3', (kind, level) == (WIZARD, 3))
    check('Fireball Ld6 fire, save spells for half',
          all(len(h[2]) == 1 and (h[2][0]['op'], h[2][0]['n'], h[2][0]['sides'], h[2][0]['p2'], h[2][0]['save'],
                                  h[2][0]['half']) == (12, h[0], 6, DMG['fire'], 1, 1) for h in heads))
    names = [p[0] for p in projectiles()]
    check('Fireball targets a point, projectile DSPB080',
          all(h[3] == 4 and names[h[4] - 2] == 'DSPB080' for h in heads))
    check('DSPB080 radius 240 px (5 cells), no travel', struct.unpack_from('<HH', pro('B', 80), 0x08) == (3, 0) and
          struct.unpack_from('<H', pro('B', 80), 0x206)[0] == 240 and
          struct.unpack_from('<H', pro('C', 80), 0x206)[0] == 120 and
          struct.unpack_from('<I', pro('B', 80), 0x2c)[0] == 0 and
          struct.unpack_from('<I', pro('B', 80), 0x0c)[0] == PSF_IGNORE_CENTER)
    cone = [names[h[4] - 2] for h in parse(spl(59, 1, 2))[2]]
    check('Cone of Cold cone per level', cone == [pro_name('C', 40 * L) for L in range(1, 10)] and
          struct.unpack_from('<I', pro('C', 40), 0x200)[0] == PAF_CONE)
    check('line projectile has a travel BAM (GemRB DrawLine crashes without one)',
          pro('L', 40)[0x104:0x10c].rstrip(b'\0') == BOLT_BAM.encode() and bolt_bam()[:8] == b'BAM V1  ')
    check('Magic Missile no projectile, one actor', all(h[3:] == (1, 1) for h in parse(spl(9, 1, 2))[2]))
    check('projectile names fit 8', all(len(n) <= 8 for n in names) and len(set(names)) == len(names))
    kind, level, heads = parse(spl(87, 1, 2))
    check('Hold Person priest 2, 2 rounds/level', (kind, level) == (PRIEST, 2) and
          heads[4][2][0]['op'] == 175 and struct.unpack_from('<I', spl(87, 1, 2),
                                                             0x72 + 9 * 0x28 + 4 * 0x30 + 0x0e)[0] == 60)
    dmg_rows = damage_2da().split('\n')[3:-1]
    check('damage.2da: 19 levels (Actor DAMAGE_LEVELS), no animations',
          len(dmg_rows) == 19 and all(r.split()[1:3] == ['*', '*'] for r in dmg_rows))
    cg_rows = [r.split() for r in cgtable_2da().split('\n')[3:-1]]
    check('cgtable.2da: 17 rows, no glow, sound -1 (no CHA_ lookup)',
          len(cg_rows) == 17 and all(r[1:] == ['*', '-1', '*'] for r in cg_rows))
    check('silent wav',silent_wav()[:4] == b'RIFF' and len(silent_wav()) == 44 + 2 * 1102)
    print('selftest:', 'FAIL ' + '; '.join(bad) if bad else f'ok ({len(SPELLS)} spells)')
    return 1 if bad else 0


if __name__ == '__main__':
    if sys.argv[1:] == ['--selftest']:
        sys.exit(selftest())
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    strings = []
    print(write(sys.argv[1], lambda t: strings.append(t) or len(strings) - 1), 'spells')
