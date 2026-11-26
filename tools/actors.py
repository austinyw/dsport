"""Region objects -> GemRB actors (CRE + animation BAMs + avatars.2da rows + names in TLK)."""
import json, os, re, struct, sys
import numpy as np
sys.path.insert(0, os.path.dirname(__file__))
import doors, gpl, items, sprites
from ie import formats as F
from vendor.ds1_parsers import rdff_entries

ACTOR_TRIGGERS = ('CREATE_TALKTO_TRIGGER', 'CREATE_ATTACK_TRIGGER')
ANIM_BASE = 0x7000          # our animation IDs: 0x7000 + n (TYPE 3 rows appended to avatars.2da)


def trigger_ids(gpldata, rid):
    """Object ids registered with talk/attack triggers in the region's MAS script."""
    ids = set()
    if rid not in gpldata.types.get('MAS ', {}):
        return ids
    for ins in gpl.disasm(gpldata, 'MAS ', rid):
        if ins['op'] in ACTOR_TRIGGERS:
            ids.update(int(m) for m in re.findall(r'name\(-(\d+)', ins['args']))
    return ids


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


def backpack_words(path=None):
    """Slot-table word indexes of the backpack slots: CRE word i is the slot of slottype.2da row i + 1 (the fist,
    row 0, is not saved; CREImporter::ReadInventory), and backpack rows have SLOTTYPE -1."""
    path = path or os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))),
                                'demo', 'override', 'slottype.2da')
    rows = [ln.split() for ln in open(path).read().splitlines()[3:] if ln.strip()]
    return [i - 1 for i, r in enumerate(rows) if i > 0 and len(r) > 1 and r[1] == '-1']


def carried_items(builder, oid):
    """[(DI<rdff> resref, charges)] for the converted items a creature's RDFF carries (DS order)."""
    out = []
    for it in builder.monsters.get(oid, {}).get('carried', []):
        rid = it['rdff_id']
        if rid not in builder.items:
            continue
        rec = builder.item_recs.get(rid, {})
        n = rec.get('quantity', 1) if rec.get('quantity', 1) > 1 else rec.get('charges', 0)
        out.append((items.itm_name(rid), n))
    return out


def ds_alignment(a):
    """DS alignment 1-9 (LG LN LE NG N NE CG CN CE; 3, 6, 9 evil) -> alignmen.ids value (0x11 ... 0x33); 0: none."""
    if not a or not 1 <= a <= 9:
        return 0
    return ((a - 1) // 3 + 1) << 4 | ((a - 1) % 3 + 1)


class ActorBuilder:
    def __init__(self, game, records_dir, out_dir, tlk_strings, avatars_rows):
        self.g, self.out = game, out_dir
        self.tlk = tlk_strings                       # list, appended to
        self.avatars = avatars_rows                  # list of 2DA row strings, appended to
        self.names = {}
        recs = json.load(open(os.path.join(records_dir, 'item_records.json')))
        for m in recs:
            if m.get('name'):
                self.names[m['rdff']] = m['name']
        self.item_recs = {r['rdff']: r for r in recs}
        self.items = items.converted_ids(game.gpldata, recs)   # rdff ids that become DI<rdff>.ITM
        self.backpack = backpack_words()
        self.monsters = {m['rdff_id']: m for m in json.load(open(os.path.join(records_dir, 'monsters.json')))}
        for i, m in self.monsters.items():
            self.names[i] = m['name'].split('\x04')[0]
        self.done = {}                               # oid -> cre resref
        self.template = open(os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))),
                                          'demo', 'override', 'rabbit.cre'), 'rb').read()
        self.pal = game.default_pal
        self.naturals = {}                           # natural-attack ITM resref -> (dice, sides, bonus)
        self.invisible = set()                       # door leaves drawn by their ARE door (no sprite)

    def candidates(self, region):
        ids = trigger_ids(self.g.gpldata, region.id)
        o = self.g.objex
        for x, y, z, fl, oid in region.etab:
            i = abs(oid)
            if i not in o.types['OJFF']:
                continue
            scmd, = struct.unpack_from('<H', o.get('OJFF', i), 14)
            if scmd == 2 or i in self.monsters:
                ids.add(i)
        self.invisible.update(i for i in ids if doors.is_door(i))
        return ids

    def strref(self, text):
        self.tlk.append(text)
        return len(self.tlk) - 1

    def build(self, oid):
        if oid in self.done:
            return self.done[oid]
        o = self.g.objex
        oj = o.get('OJFF', oid)
        xo, yo = struct.unpack_from('<hh', oj, 0)
        bmp, scmd = struct.unpack_from('<HH', oj, 12)
        chunk = o.get('BMP ', bmp)
        n = len(self.done)
        anim_id = ANIM_BASE + n
        prefix = f'D{n:04X}'                          # 5 chars; files D0000G1 / D0000G1E
        if oid in self.invisible:
            # a door leaf that hosts scripts: the ARE door draws it; the actor only keeps its clickable feet circle
            bam = F.write_bam([(np.zeros((1, 1), np.uint8), 0, 0)], [[0]] * 48, self.pal)
        elif sprites.is_creature_sprite(chunk, scmd):
            bam = sprites.creature_bam(chunk, self.pal)
        else:
            bam = sprites.static_bam(chunk, self.pal, anchor=(xo, yo))
        for suf in ('G1', 'G1E'):
            open(os.path.join(self.out, prefix + suf + '.BAM'), 'wb').write(bam)
        self.avatars.append(f'0x{anim_id:04x}     {prefix:<10} {prefix:<10} {prefix:<10} {prefix:<10} 3          1          1          *')
        m = self.monsters.get(oid, {})
        name = self.names.get(oid, f'Object {oid}')
        cre_ref = f'D1C{oid:05d}'                      # = translate.core.cre_name
        stats, atk = None, None
        if m:
            stats = [max(1, min(25, m.get(k) or 10)) for k in ('str', 'int', 'wis', 'dex', 'con', 'cha')]
            atk = items.natural_attack(m.get('natural_attacks') or [])
        weapon = None
        if atk and oid not in self.invisible:
            weapon = (items.natural_weapon(self.out, self.strref, *atk[:3], self.naturals), items.WEAPON_WORD)
        halves = (atk[3] if atk else 0) or m.get('attacks_halves') or 2
        cre = F.make_cre(self.template, self.strref(name), anim_id,
                         hp=max(1, m.get('hp', 10) or 10), xp=m.get('xp_value', 0) or 0,
                         ac=m.get('ac', 10), thac0=m.get('thac0', 20) or 20, stats=stats,
                         script_name=f'DS{oid}',
                         # a door leaf's actor stands in the doorway: keep it off the search map
                         effects=[F.eff_v1(F.FX_SET_STAT, F.DNJ_UNHINDERED, (1 << 16) | F.IE_DONOTJUMP)]
                         if oid in self.invisible else (),
                         items=carried_items(self, oid), slot_words=self.backpack,
                         default_script='' if oid in self.invisible else 'DSCOMBAT',
                         attacks=F.apr_code(halves), saves=m.get('saves') or (),
                         levels=[lv for _c, lv in m.get('classes') or []], alignment=ds_alignment(m.get('alignment')),
                         weapon=weapon)
        open(os.path.join(self.out, cre_ref + '.CRE'), 'wb').write(cre)
        self.done[oid] = cre_ref
        return cre_ref

    def add_to_area(self, area):
        seen = {}
        for oid, x, y, mirror in area.placements:
            cre = self.build(oid)
            k = seen[oid] = seen.get(oid, 0) + 1
            act = {'oid': oid, 'name': self.names.get(oid, cre), 'x': x, 'y': y, 'cre': cre,
                   'orient': 12 if mirror else 0}
            if k > 1:                     # DS names every copy alike; GemRB needs one script name each
                act['script_name'] = instance_name(oid, k)
            area.actors.append(act)
