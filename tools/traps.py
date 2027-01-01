"""DS scripted traps (REQUEST 7) -> a helper creature, its script and a damage SPL per trap object.

DS (yuan-ti dsun-exe-reference, REQUEST table, code 7): REQUEST(7, -who, x, y) makes trap item `who` at cell
(x, y); the party's find/remove traps check avoids it, else its +0x0F byte sets it off: bits 0-2 d6s to every
party member within bits 3-4 cells, bits 5-6 the element (poison, fire, slashing, electricity). No script reads
the result, so the port fires and forgets:

- the GPL call creates the invisible helper creature D1C<oid> (actors.ActorBuilder, built invisible) at the cell
  (translate.actions, REQUEST 7);
- its override script DT<oid> rolls once: the party's best Find Traps (stat TRAPS) in 5-point steps, then
  RandomNumLT, so a member with skill s avoids it with chance ~s% (no thief skill: never); otherwise every party
  member within range gets the SPL DT<oid> (opcode 12, n d6 of the element), and the helper removes itself.

Not modelled: DS also avoids a trap when the active member is under Detect Traps (unless +0x0F has 0x80); the
port has no Detect Traps spell state yet. DS rolls for slot 0 only (the party pick's unsigned compare bug,
REQUEST 3); the port takes the best member, as the code means to.
"""
import os, struct
import areaproj
from ie import formats as F

DAMAGE_TYPE = (0x200000, 0x80000, 0x1000000, 0x40000)   # opcode 12 param2: poison, fire, slashing, electricity
FX_DAMAGE = 12
STEP = 5                                                  # skill bucket width
STAT_TRAPS = 28                                           # stats.ids TRAPS (rules.THIEF_SKILLS FIND_TRAPS)


def name(oid):
    return f'DT{oid:05d}'          # SPL and BCS of trap object `oid`


def params(flags):
    """+0x0F byte -> (d6 count, radius in cells, IE damage type)."""
    return flags & 7, (flags >> 3) & 3, DAMAGE_TYPE[(flags >> 5) & 3]


def write_spl(dice, dtype) -> bytes:
    """SPL V1: one extended header (level 1, preset target) with one opcode 12 block: dice d6 of dtype."""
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
    ext[0x0C], ext[0x0D] = 1, 0                           # target: living actor
    struct.pack_into('<HH', ext, 0x0E, 30, 1)             # range, min level
    struct.pack_into('<HH', ext, 0x1E, 1, 0)              # 1 feature block from index 0
    struct.pack_into('<H', ext, 0x26, 1)                  # projectile: none
    fx = struct.pack('<HBBIIBBIBB8sIIIII', FX_DAMAGE, 2, 0, 0, dtype, 1, 0, 0, 100, 0, b'', dice, 6, 0, 0, 0)
    return bytes(h + ext + fx)


def write_baf(oid, radius):
    """The helper's script (see the module doc). Phases in LOCALS DSTRP: 0 roll the skill, 1 avoid or set off,
    2 hit every member in range, 3 done."""
    rng = areaproj.SHARED.range_units(broad=True) * radius + 8  # shared trap, plus party formation
    out = [f'// DS trap object {oid} (REQUEST 7): tools/traps.py', '']

    def block(cond, acts):
        out.extend(['IF'] + [f'  {c}' for c in cond] + ['THEN', '  RESPONSE #100'] +
                   [f'    {a}' for a in acts] + ['END', ''])
    for b in range(100, 0, -STEP):
        block(['Global("DSTRP","LOCALS",0)', 'OR(6)'] +
              [f'CheckStatGT(Player{k},{b - 1},{STAT_TRAPS})' for k in range(1, 7)],
              [f'SetGlobal("DSTRS","LOCALS",{b})', 'SetGlobal("DSTRP","LOCALS",1)'])
    block(['Global("DSTRP","LOCALS",0)'], ['SetGlobal("DSTRS","LOCALS",0)', 'SetGlobal("DSTRP","LOCALS",1)'])
    for b in range(100, 0, -STEP):
        # RandomNumLT(100, v) is true with chance (v - 1)%: the bucket's middle, b + 2
        block(['Global("DSTRP","LOCALS",1)', f'Global("DSTRS","LOCALS",{b})', f'RandomNumLT(100,{b + 3})'],
              ['SetGlobal("DSTRP","LOCALS",3)', 'DestroySelf()'])
    block(['Global("DSTRP","LOCALS",1)'], ['SetGlobal("DSTRP","LOCALS",2)'])
    # one pass: Continue() goes on to the next block (GameScript::Update), the last one removes the helper
    for k in range(1, 7):
        block(['Global("DSTRP","LOCALS",2)', f'Range(Player{k},{rng})'],
              [f'ApplySpellRES("{name(oid)}",Player{k})', 'Continue()'])
    block(['Global("DSTRP","LOCALS",2)'], ['SetGlobal("DSTRP","LOCALS",3)', 'DestroySelf()'])
    return '\n'.join(out)


def write(traps, recs, bino, baf_dir):
    """Stage A: SPL into bino, BAF into baf_dir for each trap object id. Returns {oid: script name}."""
    flags = {r['rdff']: r['flags'] for r in recs}
    scripts = {}
    for oid in sorted(traps):
        dice, radius, dtype = params(flags.get(oid, 4))
        open(os.path.join(bino, name(oid) + '.SPL'), 'wb').write(write_spl(dice, dtype))
        open(os.path.join(baf_dir, name(oid) + '.baf'), 'w', encoding='utf-8', newline='\n').write(write_baf(oid, radius))
        scripts[oid] = name(oid)
    return scripts
