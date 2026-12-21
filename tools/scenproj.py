"""Scenario positions in DS original pixels (task area-iso-pilot-data).

A scenario with `"ds_px": true` gives its positions as DS original px of its start area; `harness.load_scenario`
projects them through `areaproj` before the run, so one scenario runs on a ds-mode build and on an iso trial build
(`DS_ISO_AREAS=...`, the same env the build saw). Projected:
  start.pos, a step's move / jump / pos ([x, y])           -> Proj.to_px
  "[ds:x.y]" in any step string (MoveViewPoint, ...)        -> "[X.Y]"
  "[ds:l.t.r.b]" in any step string                        -> "[L.T.R.B]", the bounding box of the projected rect
                                                               (exact in ds; in iso an overcover at the corners)
  "Exists(X[ds:l.t.r.b])" not preceded by "!"              -> the same in ds; in iso the largest box inside the
                                                               projected rect (an undercover), so a passing
                                                               Exists means X stands in the DS rect and a passing
                                                               !Exists (bounding box) that it stands outside
The crop and size come from the built area source (WORK/<game>/src/areas/<AREA>.yaml); a size that does not
match the mode (an iso build checked without DS_ISO_AREAS, or the reverse) stops the run.
"""
import json
import os
import re

import areaproj
import paths

_TOKEN = re.compile(r'\[ds:(-?\d+)\.(-?\d+)(?:\.(-?\d+)\.(-?\d+))?\]')


def area_proj(area):
    area = area.upper()
    game = 'ds2' if area.startswith('D2') else 'ds1'
    y = os.path.join(paths.WORK, game, 'src', 'areas', area + '.yaml')
    crop = size = None
    for line in open(y, encoding='utf-8'):
        if line.startswith('crop:'):
            crop = json.loads(line[5:])
        elif line.startswith('size:'):
            size = json.loads(line[5:])
        if crop and size:
            break
    p = areaproj.Proj(crop, iso=areaproj.is_iso(area))
    w, h = p.size()
    if [-(-w // 64) * 64, -(-h // 64) * 64] != list(size):
        raise SystemExit(f'ds_px: {area} is {size[0]}x{size[1]} px in {y}, not the {w}x{h} px of a '
                         f'{"iso" if p.iso else "ds"}-mode build: run with the DS_ISO_AREAS the build used')
    return p


_INNER = re.compile(r'(?<!!)(Exists\(\s*[^\[\)]*?)\[ds:(-?\d+)\.(-?\d+)\.(-?\d+)\.(-?\d+)\]')


def inner_box(p, l, t, r, b):
    """Axis-aligned area box inside the projection of DS rect l,t,r,b: the rect itself in ds; in iso the box
    between the projections of the two points m/2 left and right of the centre (m = the shorter side), shrunk by
    a pixel, as its corners then lie on the rect's edges."""
    if not p.iso:
        (L, T), _r, (R, B), _l = p.rect_to_poly(l, t, r, b)
        return L, T, R, B
    m = min(r - l, b - t)
    cu, cv = (l + r) / 2, (t + b) / 2
    (L, T), (R, B) = p.to_px(cu - m / 2, cv), p.to_px(cu + m / 2, cv)
    return int(L) + 1, int(T) + 1, int(R) - 1, int(B) - 1


def _sub(p, s):
    s = _INNER.sub(lambda m: m.group(1) + '[%d.%d.%d.%d]' % inner_box(p, *map(int, m.groups()[1:])), s)

    def one(m):
        a, b, c, d = m.groups()
        if c is None:
            X, Y = p.to_px(int(a), int(b))
            return f'[{X}.{Y}]'
        poly = p.rect_to_poly(int(a), int(b), int(c), int(d))
        xs, ys = [q[0] for q in poly], [q[1] for q in poly]
        return f'[{min(xs)}.{min(ys)}.{max(xs)}.{max(ys)}]'
    return _TOKEN.sub(one, s)


def project(sc):
    """Rewrite a `ds_px` scenario's positions in place into area px (no-op for other scenarios)."""
    if not sc.get('ds_px'):
        return sc
    p = area_proj(sc['start']['area'])
    if 'pos' in sc['start']:
        sc['start']['pos'] = list(p.to_px(*sc['start']['pos']))
    for st in sc.get('steps', []):
        for k, v in list(st.items()):
            if k in ('move', 'jump', 'pos', 'click') and isinstance(v, list) and len(v) == 2:
                st[k] = list(p.to_px(*v))
            elif isinstance(v, str):
                st[k] = _sub(p, v)
    return sc
