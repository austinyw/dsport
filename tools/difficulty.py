"""Difficulty levels: monster to-hit and enemy damage (task difficulty-monster-tohit-build).

The user's values (2026-12-02, .okf/ideas/difficulty-monster-tohit.md) per DS level, mapped onto GemRB's five
levels (the `Difficulty` trigger's 1..5 = the options slider 0..4 + 1 = difflvls.2da columns EASY..INSANE):
EASY and NORMAL = DS Easy, CORE = Balanced, HARD = Hard, INSANE = Hideous (a proposal, see the task).

Stage A writes (all into bin/override, BAF into src/baf):
- DSDIF0.SPL: opcode 321 removes the three bonus spells' effects;
- DSDIFE/H/X.SPL: one opcode 54 (ToHitModifier) effect, timing 9 (kept in the effect queue and saved, so 321
  can remove it; timing 1 would change the base stat for good);
- DSDIFF.baf: every non-party monster carries it (CRE race script slot, actors.py) and keeps the bonus of the
  current level, LOCALS DSDIFF = the applied bonus + 10 (0: none); party members drop theirs;
- difflvls.2da: GemRB's shared table with the DMG row replaced.
"""
import os, struct

#            GemRB level: (DS level,  monster to-hit, enemy damage %)
LEVELS = {1: ('Easy', -1, -10),        # EASY
          2: ('Easy', -1, -10),        # NORMAL
          3: ('Balanced', 0, 0),       # CORE
          4: ('Hard', 1, 25),          # HARD
          5: ('Hideous', 3, 50)}       # INSANE
SPELLS = {-1: 'DSDIFE', 1: 'DSDIFH', 3: 'DSDIFX'}    # to-hit bonus -> SPL
REMOVE = 'DSDIF0'
SCRIPT = 'DSDIFF'
VAR = 'DSDIFF'
FX_TOHIT, FX_REMOVE_BY_RES = 54, 321
TIMING_AFTER_BONUSES = 9
# GemRB's unhardcoded/shared/difflvls.2da, rows other than DMG unchanged
OTHER_ROWS = [('XP', [0] * 6), ('LUCK', [0] * 6), ('SAVES', [0, -4, -2, 0, 0, 0])]


def write_spl(fx_blocks) -> bytes:
    """SPL V1: one extended header (innate, target living actor) with the given 0x30-byte feature blocks."""
    n = len(fx_blocks)
    h = bytearray(0x72)
    h[0:8] = b'SPL V1  '
    struct.pack_into('<ii', h, 0x08, -1, -1)
    struct.pack_into('<H', h, 0x1C, 4)                    # spell type: innate
    struct.pack_into('<I', h, 0x34, 1)                    # level 1
    struct.pack_into('<ii', h, 0x50, -1, -1)              # descriptions
    struct.pack_into('<IHIHH', h, 0x64, 0x72, 1, 0x72 + 0x28, 0, 0)
    ext = bytearray(0x28)
    ext[0] = 1                                            # form: standard
    struct.pack_into('<H', ext, 0x02, 4)                  # location: innate
    ext[0x0C] = 1                                         # target: living actor
    struct.pack_into('<HH', ext, 0x0E, 30, 1)             # range, min level
    struct.pack_into('<HH', ext, 0x1E, n, 0)              # n feature blocks from index 0
    struct.pack_into('<H', ext, 0x26, 1)                  # projectile: none
    return bytes(h + ext + b''.join(fx_blocks))


def fx(opcode, p1=0, p2=0, timing=1, res=''):
    """SPL feature block (0x30 bytes): target self, 100% probability."""
    return struct.pack('<HBBIIBBIBB8sIIIII', opcode, 1, 0, p1 & 0xFFFFFFFF, p2, timing, 0, 0, 100, 0,
                       res.encode('ascii').ljust(8, b'\0'), 0, 0, 0, 0, 0)


def write_baf():
    out = ['// difficulty -> monster to-hit (tools/difficulty.py); LOCALS DSDIFF = applied bonus + 10, 0 none', '']

    def block(cond, acts):
        out.extend(['IF'] + [f'  {c}' for c in cond] + ['THEN', '  RESPONSE #100'] +
                   [f'    {a}' for a in acts] + ['END', ''])
    # rear-attack stand-in first (tools/rearattack.py, combat-flank-backstab): this race-slot script runs for every
    # non-party creature, also those whose own object script ends the pass before DSCOMBAT (Chaero, DS41)
    import rearattack
    out[0] += '; first block: the rear-attack bonus (tools/rearattack.py)'
    block(*rearattack.monster_block())
    # actions before SetGlobal: a cleared action queue leaves the flag unset and the block fires again
    block(['InParty(Myself)', f'!Global("{VAR}","LOCALS",0)'],
          [f'ApplySpellRES("{REMOVE}",Myself)', f'SetGlobal("{VAR}","LOCALS",0)'])
    for lvl, (_ds, bonus, _dmg) in sorted(LEVELS.items()):
        code = bonus + 10 if bonus else 0
        acts = [f'ApplySpellRES("{REMOVE}",Myself)'] + ([f'ApplySpellRES("{SPELLS[bonus]}",Myself)'] if bonus else [])
        block([f'Difficulty({lvl})', '!InParty(Myself)', f'!Global("{VAR}","LOCALS",{code})'],
              acts + [f'SetGlobal("{VAR}","LOCALS",{code})'])
    return '\n'.join(out)


def write_2da():
    cols = ['DEFAULT', 'EASY', 'NORMAL', 'CORE', 'HARD', 'INSANE']
    rows = [('DMG', [0] + [LEVELS[k][2] for k in range(1, 6)])] + OTHER_ROWS
    lines = ['2DA V1.0', '0', '         ' + ''.join(f'{c:<10}' for c in cols).rstrip()]
    lines += [f'{r:<9}' + ''.join(f'{v:<10}' for v in vals).rstrip() for r, vals in rows]
    return '\n'.join(lines) + '\n'


def write(bino, baf_dir):
    """Stage A: the SPLs and difflvls.2da into bino, DSDIFF.baf into baf_dir."""
    assert set(SPELLS) == {b for _d, b, _m in LEVELS.values() if b}, 'one SPL per non-zero to-hit bonus'
    open(os.path.join(bino, REMOVE + '.SPL'), 'wb').write(
        write_spl([fx(FX_REMOVE_BY_RES, res=s) for s in SPELLS.values()]))
    for bonus, s in SPELLS.items():
        open(os.path.join(bino, s + '.SPL'), 'wb').write(write_spl([fx(FX_TOHIT, bonus, 0, TIMING_AFTER_BONUSES)]))
    open(os.path.join(baf_dir, SCRIPT + '.baf'), 'w', newline='\n').write(write_baf())
    open(os.path.join(bino, 'difflvls.2da'), 'w', newline='\n').write(write_2da())
