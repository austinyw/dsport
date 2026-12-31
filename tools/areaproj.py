"""DS original pixels -> IE area pixels: the one projection every area and script conversion goes through.

A converted area keeps a crop box of the DS region (original pixels, rgn2area.crop_box). Two modes, chosen
per area by name:

  ds   top-down, as DS draws it: area px = (orig px - crop origin) * SCALE (one DS cell = 48x48 area px)
  iso  BG2-style isometric (task area-iso-projection): the DS grid turned 45 degrees and squashed 2:1, so
       one DS cell is a 96x48 diamond. The crop's top-left corner lands on the left edge, its top-right corner
       on the top edge; the area is (w+h)*SCALE x (w+h)*SCALE/2 px for a w x h px crop. Empty corners are
       blocked (rgn2area rasterizes the search map through `from_px`).

Positions go through `to_px`, offsets and distances (a vector in DS px) through `vec`, DS rectangles through
`rect_to_poly` (a diamond-like parallelogram in iso) and, for script box tests (`Exists(obj[l.t.r.b])` is
axis-aligned only), `rect_cover`: rectangles whose union covers the projected rectangle. Ranges measured in
DS cells stay in cells. Clamping into the crop is done in DS pixels by the caller, before projecting.

ISO_AREAS lists the areas built isometric (default: none, every area is ds); the env var DS_ISO_AREAS
(comma-separated area names, e.g. D1RG09,D1RG28) adds to it for a trial build.
"""
import math
import os
import sys

SCALE = 3
CELL = 16                                   # DS cell, original px

ISO_AREAS = frozenset()
_ENV = frozenset(n.strip().upper() for n in os.environ.get('DS_ISO_AREAS', '').split(',') if n.strip())


def is_iso(name):
    return bool(name) and (name in ISO_AREAS or name.upper() in _ENV)


class Proj:
    def __init__(self, crop, scale=SCALE, iso=False):
        self.crop = tuple(crop)
        self.scale = scale
        self.iso = iso

    def __repr__(self):
        return f'Proj({self.crop}, {self.scale}, iso={self.iso})'

    def size(self):
        """Area size in px (before padding to whole 64-px tiles)."""
        x0, y0, x1, y1 = self.crop
        s = self.scale
        if self.iso:
            n = (x1 - x0) + (y1 - y0)
            return n * s, n * s // 2
        return (x1 - x0) * s, (y1 - y0) * s

    def to_px(self, x, y):
        """Original px -> area px (ints; numpy arrays work too)."""
        x0, y0, x1, y1 = self.crop
        s = self.scale
        u, v = x - x0, y - y0
        if self.iso:
            return (u - v + (y1 - y0)) * s, (u + v) * s // 2
        return u * s, v * s

    def vec(self, dx, dy):
        """Offset in original px -> offset in area px."""
        s = self.scale
        if self.iso:
            return (dx - dy) * s, (dx + dy) * s // 2
        return dx * s, dy * s

    def length(self, pixels):
        """Equal-area radius in area px. Both transforms have determinant scale squared."""
        return pixels * self.scale

    def range_units(self, broad=False):
        """Range units per DS cell. Sight uses one axial step, close checks allow
        the longest neighbour (Range includes one extra search square)."""
        x, y = self.vec(CELL, 0)
        if not broad:
            return round(math.hypot(x / 16, y / 12))
        return max(math.ceil(math.hypot(x / 16, y / 12)) - 1
                   for x, y in (self.vec(CELL, dy) for dy in (-CELL, CELL)))

    def from_px(self, X, Y):
        """Area px -> original px (ints, floored; numpy arrays work too). ds: X // SCALE + x0 as rgn2area
        always sampled; iso: the inverse of to_px."""
        x0, y0, x1, y1 = self.crop
        s = self.scale
        if self.iso:
            a = X / s - (y1 - y0)                    # u - v
            b = 2 * Y / s                            # u + v
            u, v = (a + b) / 2, (b - a) / 2
            if hasattr(u, 'astype'):
                import numpy as np
                return np.floor(u).astype(np.int64) + x0, np.floor(v).astype(np.int64) + y0
            return math.floor(u) + x0, math.floor(v) + y0
        return X // s + x0, Y // s + y0

    def inside(self, x, y):
        x0, y0, x1, y1 = self.crop
        return (x0 <= x) & (x < x1) & (y0 <= y) & (y < y1)

    def rect_to_poly(self, l, t, r, b):
        """Original px rect -> area polygon [top-left, top-right, bottom-right, bottom-left] corners (an
        axis-aligned rect in ds, a 2:1 parallelogram in iso)."""
        return [self.to_px(l, t), self.to_px(r, t), self.to_px(r, b), self.to_px(l, b)]

    def rect_cover(self, l, t, r, b):
        """Original px rect -> axis-aligned area rects (l, t, r, b) whose union covers its projection: the rect
        itself in ds, horizontal bands in iso. At any X in a band the polygon contains that X somewhere
        in the band. Moving vertically by scale area pixels changes both inverse coordinates by one
        original pixel, so a band at most CELL * scale high overreaches by at most one cell per axis."""
        poly = self.rect_to_poly(l, t, r, b)
        if not self.iso:
            (L, T), (R, B) = poly[0], poly[2]
            return [(L, T, R, B)]
        ys = [p[1] for p in poly]
        top, bot = min(ys), max(ys)
        height = CELL * self.scale
        out = []
        for ya in range(top, bot, height):
            yb = min(ya + height, bot)
            xs = [p[0] for p in poly if ya <= p[1] <= yb]
            for (ax, ay), (bx, by) in zip(poly, poly[1:] + poly[:1]):
                for yy in (ya, yb):
                    if ay != by and min(ay, by) <= yy <= max(ay, by):
                        xs.append(round(ax + (bx - ax) * (yy - ay) / (by - ay)))
            if xs and yb > ya:
                out.append((min(xs), ya, max(xs), yb))
        return out


# Lengths need no crop. Shared resources use the equal-area scale.
SHARED = Proj((0, 0, CELL, CELL))
ISO = Proj(SHARED.crop, iso=True)


def of(area, scale=SCALE):
    """The projection of a converted area (rgn2area.Area or driver._AreaLite: .name and .crop)."""
    p = getattr(area, 'proj', None)
    if p is not None and p.scale == scale:
        return p
    return Proj(area.crop, scale, is_iso(getattr(area, 'name', None)))


def _selftest():
    assert [p.length(CELL) for p in (SHARED, ISO)] == [48, 48]
    assert [(p.range_units(), p.range_units(True)) for p in (SHARED, ISO)] == [(3, 4), (4, 5)]
    import random
    rnd = random.Random(7)
    for iso in (False, True):
        for _ in range(200):
            x0, y0 = rnd.randrange(0, 50) * CELL, rnd.randrange(0, 50) * CELL
            crop = (x0, y0, x0 + rnd.randrange(5, 60) * CELL, y0 + rnd.randrange(5, 60) * CELL)
            p = Proj(crop, iso=iso)
            w, h = p.size()
            for _ in range(50):
                cx = rnd.randrange(crop[0] // CELL, crop[2] // CELL)
                cy = rnd.randrange(crop[1] // CELL, crop[3] // CELL)
                X, Y = p.to_px(cx * CELL + 8, cy * CELL + 8)          # cell centre round-trips to its cell
                assert 0 <= X <= w and 0 <= Y <= h, (crop, iso, cx, cy, X, Y)
                ox, oy = p.from_px(X, Y)
                assert (ox // CELL, oy // CELL) == (cx, cy), (crop, iso, cx, cy, ox, oy)
                vx, vy = p.vec(CELL, 0)
                assert p.to_px(cx * CELL + 8 + CELL, cy * CELL + 8)[0] - X == vx
            for cx, cy in ((crop[0], crop[1]), (crop[2], crop[1]), (crop[2], crop[3]), (crop[0], crop[3])):
                X, Y = p.to_px(cx, cy)
                assert 0 <= X <= w and 0 <= Y <= h, (crop, iso, X, Y)
            l, t = crop[0] + 2 * CELL, crop[1] + 2 * CELL
            poly = p.rect_to_poly(l, t, l + 3 * CELL, t + 2 * CELL)
            cover = p.rect_cover(l, t, l + 3 * CELL, t + 2 * CELL)
            for X, Y in poly:
                assert any(a <= X <= c and b <= Y <= d for a, b, c, d in cover), (poly, cover)
            # A map-wide test catches a fixed strip cap. The inverse is affine, so extrema
            # over each band occur at its corners. Check the whole perimeter for gaps too.
            r, b = crop[2], crop[3]
            cover = p.rect_cover(l, t, r, b)
            for L, T, R, B in cover:
                for X in (L, R):
                    for Y in (T, B):
                        x, y = p.from_px(X, Y)
                        assert l - CELL <= x <= r + CELL and t - CELL <= y <= b + CELL
            for x in range(l, r + 1, CELL):
                for y in range(t, b + 1, CELL):
                    if x in (l, r) or y in (t, b):
                        X, Y = p.to_px(x, y)
                        assert any(L <= X <= R and T <= Y <= B for L, T, R, B in cover)
    print('areaproj selftest ok')


if __name__ == '__main__':
    if sys.argv[1:] == ['--selftest']:
        _selftest()
    else:
        print(__doc__)
