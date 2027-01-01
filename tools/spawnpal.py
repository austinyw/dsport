"""The palette of objects scripts create (ds2-rg37-magenta-blob, ds1-spawned-object-region-palette).

DS draws every sprite with the live region palette. An object a region places gets that region's palette
(actors.ActorBuilder.add_to_area); one that only a script creates (CLONE/TRANSFORM) got the world palette, PAL 1000
in DS2, which leaves 64 slots magenta that the regions fill: the bowl 3530 in D2RG37 was a magenta ellipse.
spawn_regions() reads which region's script creates each object off the written Stage A sources, so it needs no
bookkeeping in the translator, its workers and caches; Palettes picks the region palette.
"""
import glob
import os
import re
import struct

import dsimg
import readahead
import region
import sprites

MAGENTA = (252, 0, 252)                                # an unfilled slot of a DS2 palette
CREATE = re.compile(r'CreateCreature\w*\("(?:D1C|DBT)(\d{5})"')  # REQUEST 14 copies use the same sprite
DLG_REGION = re.compile(r'\(region ([0-9A-F]+)\)')     # a .d file's first line (driver)
SCRIPT = re.compile(r'D[12]RG([0-9A-F]{2})|(?:DS|W)(\d+)$')


def spawn_regions(src, homes, hosts=None):
    """{oid: {region id}}: the regions whose scripts and dialogs in Stage A folder `src` create the object.
    homes: {oid: {region id}}, the regions that place an object: its own script (DS<oid>) or item dialog (W<oid>)
    runs there. An area script or a dialog names its region, so an object's script counts only for the objects none
    of those create (Yuan-ti 433 stand in 36 and 37, but the bowl 3530 they make belongs to 37's dialogs). An object
    made by a created object's script takes that one's regions. Optional hosts collects even the indirect
    creation paths ignored when choosing a single default palette."""
    out, hosted = {}, []                               # hosted: (host oid, oids its script creates)
    paths = sorted(glob.glob(os.path.join(src, 'baf', '*.baf')) + glob.glob(os.path.join(src, 'dlg', '*.d')))
    for path, text in readahead.texts(paths, newline=None):
        made = {int(o) for o in CREATE.findall(text)}
        if not made:
            continue
        m = SCRIPT.match(os.path.splitext(os.path.basename(path))[0])
        if m and m[2]:
            hosted.append((int(m[2]), made))
            if hosts is not None:
                for oid in made:
                    hosts.setdefault(oid, set()).add(int(m[2]))
            continue
        rids = [m[1]] if m else DLG_REGION.findall(text.split('\n', 1)[0])
        for oid in made:
            out.setdefault(oid, set()).update(int(r, 16) for r in rids)
    named = {oid for oid, rids in out.items() if rids}
    grew = True
    while grew:
        grew = False
        for host, made in hosted:
            rids = homes.get(host) or out.get(host, set())
            for oid in made - named:
                have = out.setdefault(oid, set())
                if not rids <= have:
                    have |= rids
                    grew = True
    return {oid: rids for oid, rids in out.items() if rids}


# Stable slots for saves, independent of the regions in a partial build and the normal 0x7000 CRE sequence.
# These script-only sprites use indices whose colours differ between their creating regions.
DS1_TINTS = {119: 0x6800, 150: 0x6840, 168: 0x6880, 172: 0x68C0, 179: 0x6900, 214: 0x6940}


def ds1_tints(ctx, ab, pals, homes, hosts, obj_scripts, src):
    """Select the regional BAM in the actor itself. Dialogs, area scripts and shared creature scripts
    all create the original CRE, including when several copies with the same script name are alive."""
    from translate import actions, bafbuild

    for oid, base in DS1_TINTS.items():
        if oid not in ab.done:
            continue
        regions = set(ctx.spawn_regions.get(oid, ()))
        for host in hosts.get(oid, ()):
            regions.update(homes.get(host, ()))
            regions.update(ctx.spawn_regions.get(host, ()))
        blocks = []
        for rid in sorted(regions.intersection(ctx.areas)):
            pal, cycles = pals.pick(oid, [rid])
            if (pal, cycles) == ab.done_pal[oid]:
                continue
            assert 0 <= rid < 64
            anim = base + rid
            ab.animation(oid, pal, cycles, anim, f'P{anim:04X}', variant=True)
            names = bafbuild.region_area_names(ctx, rid)
            checks = f'  OR({len(names)})\n' if len(names) > 1 else ''
            checks += ''.join(f'  AreaCheck("{name}")\n' for name in names)
            blocks.append(f'IF\n{checks}  !CheckStat(Myself,{anim},{actions.ANIMATION_ID_STAT})\n'
                          f'THEN\n  RESPONSE #100\n    Polymorph({anim})\n    Continue()\nEND\n\n')
        if blocks:
            name = obj_scripts.setdefault(oid, f'DS{oid}')
            path = os.path.join(src, 'baf', name + '.baf')
            if os.path.isfile(path):
                with open(path, encoding='utf-8') as f:
                    blocks.append(f.read())
            with open(path, 'w', encoding='utf-8', newline='\n') as f:
                f.writelines(blocks)


class Palettes:
    """The region palettes of game `g`; regions: the region ids to read."""

    def __init__(self, g, regions):
        self.g = g
        self.regions = {r: region.Region(g, r) for r in regions}
        self._homes = None                             # homes(), read when an icon first needs it

    def homes(self):
        """{oid: {region id}}: the regions whose object table places the object."""
        out = {}
        for r, reg in self.regions.items():
            for *_xyzf, oid in reg.etab:
                out.setdefault(abs(oid), set()).add(r)
        return out

    def pick(self, oid, rids):
        """(palette, cycle ranges) for object `oid` created in regions `rids`: one sprite serves them all, so the
        lowest region id (in DS2 first minimise magenta pixels). (None, None),
        the world palette, without a known region."""
        rids = sorted(r for r in rids if r in self.regions)
        if not rids:
            return None, None
        if not self.g.ds2:
            rid = rids[0]
            return self.regions[rid].pal, list(sprites.BOOT_CYCLES) + sprites.region_cycles(self.g.resource, rid)
        rid = min(rids, key=lambda r: self.magenta(oid, self.regions[r].pal))
        return self.regions[rid].pal, sprites.ds2_cycles(rid)

    def magenta(self, oid, pal):
        """How many pixels of the object's first frame `pal` draws magenta."""
        bmp, = struct.unpack_from('<H', self.g.objex.get('OJFF', oid), 12)
        return self.bmp_magenta(bmp, pal)

    def bmp_magenta(self, bmp, pal):
        """How many pixels of the first frame of sprite `bmp` `pal` draws magenta."""
        px = bytes(dsimg.decode_object(self.g.objex.get('BMP ', bmp), 0).px)
        return sum(px.count(i) for i, c in enumerate(pal) if i and tuple(c) == MAGENTA)

    def icon(self, oid, bmp):
        """The palette of item `oid`'s icon, sprite `bmp` (ds2-item-icon-magenta): the UI palette PAL 1000 where it
        draws no magenta, else the palette of a region that places the item, else (nobody places it, or that region
        leaves a slot unfilled too) of the region that draws the fewest pixels magenta, the lowest id among equals."""
        if not self.bmp_magenta(bmp, self.g.default_pal):
            return self.g.default_pal
        if self._homes is None:
            self._homes = self.homes()
        home = self._homes.get(oid, ())
        rid = min(self.regions, key=lambda r: (self.bmp_magenta(bmp, self.regions[r].pal), r not in home, r))
        return self.regions[rid].pal
