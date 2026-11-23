"""Region objects -> GemRB actors (CRE + animation BAMs + avatars.2da rows + names in TLK)."""
import json, os, re, struct, sys
sys.path.insert(0, os.path.dirname(__file__))
import gpl, sprites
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


class ActorBuilder:
    def __init__(self, game, records_dir, out_dir, tlk_strings, avatars_rows):
        self.g, self.out = game, out_dir
        self.tlk = tlk_strings                       # list, appended to
        self.avatars = avatars_rows                  # list of 2DA row strings, appended to
        self.names = {}
        for m in json.load(open(os.path.join(records_dir, 'item_records.json'))):
            if m.get('name'):
                self.names[m['rdff']] = m['name']
        self.monsters = {m['rdff_id']: m for m in json.load(open(os.path.join(records_dir, 'monsters.json')))}
        for i, m in self.monsters.items():
            self.names[i] = m['name'].split('\x04')[0]
        self.done = {}                               # oid -> cre resref
        self.template = open(os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))),
                                          'demo', 'override', 'rabbit.cre'), 'rb').read()
        self.pal = game.default_pal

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
        if sprites.is_creature_sprite(chunk, scmd):
            bam = sprites.creature_bam(chunk, self.pal)
        else:
            bam = sprites.static_bam(chunk, self.pal, anchor=(xo, yo))
        for suf in ('G1', 'G1E'):
            open(os.path.join(self.out, prefix + suf + '.BAM'), 'wb').write(bam)
        self.avatars.append(f'0x{anim_id:04x}     {prefix:<10} {prefix:<10} {prefix:<10} {prefix:<10} 3          1          1          *')
        m = self.monsters.get(oid, {})
        name = self.names.get(oid, f'Object {oid}')
        cre_ref = f'D1C{oid:05d}'                      # = translate.core.cre_name
        stats = None
        cre = F.make_cre(self.template, self.strref(name), anim_id,
                         hp=max(1, m.get('hp', 10) or 10), xp=m.get('xp_value', 0) or 0,
                         ac=m.get('ac', 10), thac0=m.get('thac0', 20) or 20, stats=stats,
                         script_name=f'DS{oid}')
        open(os.path.join(self.out, cre_ref + '.CRE'), 'wb').write(cre)
        self.done[oid] = cre_ref
        return cre_ref

    def add_to_area(self, area):
        for oid, x, y, mirror in area.placements:
            cre = self.build(oid)
            area.actors.append({'oid': oid, 'name': self.names.get(oid, cre), 'x': x, 'y': y, 'cre': cre,
                                'orient': 12 if mirror else 0})
