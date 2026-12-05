"""Minimal reader for SSI Dark Sun GFF ("GFFI") archives.

Layout (reverse-engineered, little-endian):
  header @0:  'GFFI' u32 version, u32 dataLoc, u32 tocLoc, u32 tocLen, u32 flags, u32 ?
  toc @tocLoc: u32 typesOffset(rel. to tocLoc), u32 freeListOffset, u16 numTypes
  per type:  char[4] tag, u32 count  (bit31 set => segmented)
     plain:     count x {u32 id, u32 loc, u32 len}
     segmented: u32 total, u32 gffiIndex, u32 nseg, nseg x {u32 firstId, u32 n}
                -> GFFI chunk #gffiIndex = u32 n, then n x {u32 loc, u32 len}
"""
import os, struct, sys


def game_file(root, name):
    """Path of the original game's file `name` (e.g. 'RESOURCE.GFF') in root, matched in any case: a DOS copy
    may hold 'resource.gff', which a case-sensitive file system (Linux) does not find under the upper-case name.
    Returns the joined name when nothing matches, so os.path.exists() on the result still answers 'missing'."""
    path = os.path.join(root or '', name)
    if os.path.exists(path) or not os.path.isdir(root or '.'):
        return path
    up = name.upper()
    return next((os.path.join(root or '', f) for f in os.listdir(root or '.') if f.upper() == up), path)


class GFF:
    def __init__(self, path):
        self.path = path
        self.data = open(path, 'rb').read()
        d = self.data
        assert d[:4] == b'GFFI', 'not a GFF'
        self.version, self.dataloc, self.tocloc, self.toclen = struct.unpack_from('<IIII', d, 4)
        off = self.tocloc
        tofs, _free, ntypes = struct.unpack_from('<IIH', d, off)
        p = off + 10
        self.types = {}   # tag -> {id: (loc,len)}
        pending = []
        for _ in range(ntypes):
            tag = d[p:p+4].decode('latin1'); cnt, = struct.unpack_from('<I', d, p+4); p += 8
            if cnt & 0x80000000:
                total, gidx, nseg = struct.unpack_from('<III', d, p); p += 12
                ids = []
                for _ in range(nseg):
                    first, n = struct.unpack_from('<II', d, p); p += 8
                    ids += range(first, first+n)
                pending.append((tag, gidx, ids))
            else:
                ent = {}
                for _ in range(cnt):
                    i, loc, ln = struct.unpack_from('<III', d, p); p += 12
                    ent[i] = (loc, ln)
                self.types[tag] = ent
        for tag, gidx, ids in pending:
            loc, ln = self.types['GFFI'][gidx]
            ent = {}
            for k, i in enumerate(ids):
                l2, n2 = struct.unpack_from("<II", d, loc + 4 + 8*k)
                ent[i] = (l2, n2)
            self.types[tag] = ent

    def get(self, tag, i):
        loc, ln = self.types[tag][i]
        return self.data[loc:loc+ln]

if __name__ == '__main__':
    for path in sys.argv[1:]:
        g = GFF(path)
        print(f'== {path}')
        for tag, ent in g.types.items():
            if tag == 'GFFI': continue
            tot = sum(l for _, l in ent.values())
            ids = sorted(ent)
            print(f'  {tag!r:8} n={len(ent):5d} bytes={tot:9d} ids={ids[:6]}{"..." if len(ids)>6 else ""}')


# --- compatibility shim for vendored yuan-ti parsers (GffFile API) ---
class NoSuchResourceError(KeyError):
    pass


class _Desc:
    __slots__ = ('tag', 'number')

    def __init__(self, tag, number):
        self.tag, self.number = tag, number


def _get_resource_data(self, tag, number):
    tag = tag.ljust(4)
    try:
        return self.get(tag, number)
    except KeyError:
        raise NoSuchResourceError(f'{tag}{number}')


GFF.get_resource_data = _get_resource_data
GFF.has_resource = lambda self, tag, number: number in self.types.get(tag.ljust(4), {})
GFF.describe_resources = lambda self: [_Desc(t, n) for t, e in self.types.items() if t != 'GFFI' for n in sorted(e)]
