"""Which DS2 sub-areas can the party be sent to? (ds2-submap-teleports)

A sub-area (D2<rr><nn>, rgn2area.split_submaps) is cut out of its region area D2RG<rr> with its own origin. A
room the party travels to (submaps.OPEN_ROOMS) gets its own copies of the region's area script and of its
regions' scripts, moved to that origin (rebase), and its objects stand only there. Every other room has no area of
its own: it is part of the region area. Everything else stays written for the region area, so a room is
fit for travel only when:
 - point: nothing but the room's own region scripts uses a point or box inside the room, no such point of theirs
   lies outside it, and no script or dialog of its creatures uses any. Views (MoveViewPoint), LeaveAreaLUA and
   MoveGlobal don't count: the translator writes those per sub-area (driver.Ctx.place);
 - names: the room's own scripts and dialogs name no object that stands only elsewhere in the region;
 - named: no script or dialog from outside the room names an object that stands in it (it would find none in the
   region area).

`python tools/submap_rooms.py [src]` prints every room with what keeps it closed; problems(src) returns that as
{(region, index): {kind: [text]}}. src is DS2's Stage A output, work/ds2/src by
default. --selftest checks rebase and the room lookups."""
import collections, functools, glob, os, re, sys
sys.path[:0] = [os.path.dirname(os.path.abspath(__file__))]
import paths, rgn2area
from plain import areasrc
from translate import submaps

CELL = 48                                        # area pixels per DS cell
REBASED = re.compile(r'LeaveAreaLUA|MoveViewPoint|MoveGlobal')
NO_POINT = re.compile(r'Fade|ScreenShake|ObjectOffset')   # colours, amplitudes, offsets
POINT = re.compile(r'\[(\d+)\.(\d+)\]')
BOX = re.compile(r'\[(\d+)\.(\d+)\.(\d+)\.(\d+)\]')
NAME = re.compile(r'"([A-Za-z0-9_]+)"')
DIALOG = re.compile(r'"([GS]\d{3}[0-9A-F]{4})"')


def rebase(text, at, size):
    """A region script's text for the sub-area whose top left corner is `at` and whose size is `size` (area px):
    points move with it, boxes are moved and clipped (one outside the sub-area becomes a corner pixel no one can
    stand on). Offsets and the lines the translator already wrote per sub-area (REBASED) stay. TODO comments are left
    out: the region's script has them."""
    def point(m):
        return f'[{int(m[1]) - at[0]}.{int(m[2]) - at[1]}]'

    def box(m):
        v = [min(max(int(m[k + 1]) - at[k % 2], 0), size[k % 2]) for k in range(4)]
        return '[%d.%d.%d.%d]' % (tuple(v) if v[0] < v[2] and v[1] < v[3] else (0, 0, 1, 1))
    return '\n'.join(ln if NO_POINT.search(ln) or REBASED.search(ln) or ln.lstrip().startswith('//')
                     else POINT.sub(point, BOX.sub(box, ln)) for ln in text.split('\n') if not ln.lstrip().startswith('// TODO'))


def _names(area):
    """Script names of what stands in an area source."""
    out = {f'DS{a["oid"]}' for a in area['actors'] if 'oid' in a}
    for k in ('doors', 'containers', 'regions'):
        out |= {x['name'] for x in area.get(k, ()) if x.get('name')}
    return out


def _code(text):
    """(names used, [(line, its points, it has a box)], dialogs opened) of a script or dialog, each distinct line once."""
    used, places, opens = set(), [], set()
    for ln in {x.strip() for x in text.split('\n')}:
        if ln.startswith('//'):
            continue
        used.update(NAME.findall(ln))
        if 'SetDialog(' not in ln:                      # SetDialog opens nothing: the talk is its creature's
            opens.update(DIALOG.findall(ln))
        if '[' in ln and not NO_POINT.search(ln) and not REBASED.search(ln):
            pts, box = [(int(a), int(b)) for a, b in POINT.findall(ln)], bool(BOX.search(ln))
            if pts or box:
                places.append((ln, pts, box))
    return used, places, opens


def _dialog_chunk(name):
    m = re.fullmatch(r'[GS](\d{3})[0-9A-F]{4}', name)
    return int(m[1]) if m else None


@functools.lru_cache(1)
def _owners():
    from gff import GFF, game_file
    chunks = list(submaps._decode(GFF(game_file(paths.DS2_DATA, 'GPLDATA.GFF'))))
    return submaps.chunk_regions(chunks)


def problems(src=paths.DS2_SRCDIR, only=None):
    """{(region, index): {'point' | 'names' | 'named': sorted texts}} of every sub-area in src (only: of these)."""
    read = lambda d, ext: {os.path.basename(f)[:-len(ext)]: open(f, encoding='utf-8').read()
                           for f in glob.glob(os.path.join(src, d, '*' + ext))}
    load = lambda n: areasrc.parse(open(os.path.join(src, 'areas', n + '.yaml'), encoding='utf-8').read(), n)
    bafs, dlgs = read('baf', '.baf'), read('dlg', '.d')
    table, out = submaps.table('ds2'), {}
    for r in sorted(table):
        if not os.path.exists(os.path.join(src, 'areas', f'D2RG{r:02X}.yaml')):
            continue                                    # a partial build
        area = load(f'D2RG{r:02X}')
        cx, cy, ex, ey = (v // 16 for v in area['crop'])
        subs = {}                                       # what stands in each room: an open one's area, else its part of the region
        for i, s in enumerate(table[r]):
            x, y, w, h = s.rect
            if s.rect in submaps.DROP.get(r, ()) or x <= cx and y <= cy and x + w >= ex and y + h >= ey:
                continue                                # another region's room, or the whole region
            if (r, i) in submaps.OPEN_ROOMS:
                subs[i] = load(rgn2area.submap_name('D2', r, i))
                continue
            cell = lambda k, it: [int(v) // CELL + c for v, c in zip(rgn2area.anchor(k, it), (cx, cy))]
            subs[i] = {k: [it for it in area.get(k, ()) if submaps.room_at(r, *cell(k, it)) == i]
                       for k in ('actors', 'doors', 'containers', 'regions')}
        rooms = [i for i in subs if only is None or (r, i) in only]
        everything = _names(area).union(*(_names(s) for s in subs.values()))
        # every text that belongs to the region: its area and region scripts, its actors' own scripts and the
        # dialogs of the chunks its MAS reaches
        text = {n: t for n, t in bafs.items() if n.startswith(f'D2RG{r:02X}')}
        text.update({n: bafs[n] for n in everything if n in bafs})
        text.update({n: t for n, t in dlgs.items() if r in _owners().get(('GPL ', _dialog_chunk(n)), ())})
        code = {n: _code(t) for n, t in text.items()}
        used = {n: c[0] for n, c in code.items()}
        for i in rooms:
            sub = subs[i]
            x, y, w, h = table[r][i].rect
            x0, y0, x1, y1 = ((x - cx) * CELL, (y - cy) * CELL, (x + w - cx) * CELL, (y + h - cy) * CELL)
            here = _names(sub)
            # by their names in the region area: an open room's copies are D2<rr><nn>.. (build_ds2.room_scripts)
            moved = {f'D2RG{r:02X}' + g['script'][6:] for g in sub['regions'] if g.get('script')}
            own = moved | {n for n in here if n in text}
            own |= {a.get('dialog') for a in sub['actors']} - {None}
            todo = list(own)
            while todo:                          # dialogs the room's scripts open, and those they lead to
                n = todo.pop()
                for d in code[n][2] if n in code else ():
                    if d not in own and d in text:
                        own.add(d); todo.append(d)
            bad = collections.defaultdict(set)
            for n, (_, places, _) in code.items():
                for ln, pts, box in places:
                    inside = [x0 <= a < x1 and y0 <= b < y1 for a, b in pts]
                    if n in moved and not all(inside) or n not in moved and (any(inside) or box and n in own):
                        bad['point'].add(f'{n}: {ln}')
                if n in own:
                    bad['names'] |= {f'{n}: {o}' for o in used[n] & (everything - here)}
                else:
                    bad['named'] |= {f'{n}: {o}' for o in used[n] & here}
            out[r, i] = {k: sorted(v) for k, v in bad.items() if v}
    return out


def selftest():
    at, size = submaps.origin((103, 40, 25, 19), (0, 0, 2048, 1568)), (1344, 960)
    assert at == (4800, 1920)
    for a, b in (('MoveToPoint([5736.2088])', 'MoveToPoint([936.168])'),
                 ('Exists(Player1[4848.0.6144.4704])', 'Exists(Player1[48.0.1344.960])'),
                 ('Exists(Player1[0.0.3696.4704])', 'Exists(Player1[0.0.1.1])'),          # outside the room
                 *((s, s) for s in ('LeaveAreaLUA("D2RG42","",[3864.2760],0)', 'MoveViewPoint([936.168],0)',
                                    'CreateCreatureObjectOffset("D1NAR000",Player1,[0.0])', 'FadeFromColor([20.0],0)'))):
        assert rebase(a, at, size) == b, (a, rebase(a, at, size))
    assert submaps.room_at(0x42, 119, 43) == 2 and submaps.room_at(0x42, 80, 57) == 0
    assert submaps.closed_reason(0x42, 33, 103040, 25019) is None and submaps.closed_reason(0x32, 34, 0, 0) is None
    assert 'D24200' in submaps.closed_reason(0x42, 33, 1001, 102097)
    print('submap_rooms selftest ok')


if __name__ == '__main__':
    args = sys.argv[1:]
    if args == ['--selftest']:
        sys.exit(selftest())
    for (r, i), bad in problems(*args[:1]).items():
        s = submaps.table('ds2')[r][i]
        print(f'D2{r:02X}{i:02d} {s.rect} ' + ('fit' if not bad else
              '; '.join(f'{k} {len(v)} ({v[0][:90]})' for k, v in sorted(bad.items()))))
