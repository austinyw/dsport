"""Dark Sun portraits (DS1 and DS2 sets) -> GemRB portrait images + PICTURES.2DA.

Both games keep portraits only as GPLDATA.GFF `PORT` chunks (OpenDS asset-bindings §3); the chunk id is
the portrait id the dialog opcodes pass. DS1: 112 chunks, 32x32 RLE, rows stored bottom-up (decoded
upside-down, so flipped here). DS2: 178 chunks, 72x72 PLNR. Palettes: DS1 GPLDATA PAL 1, DS2 RGN001 PAL 1
(the same choice as dump_assets.py).

Output per portrait, nearest-neighbour upscaled per the art decision (3x) or Lanczos-resized from an
optional local override image in art/portraits/{ds1,ds2}/ (gitignored; override root can also be set via
$DS_PORTRAITS; falls back to the main checkout's art/portraits/ when building in a worktree), else from the
committed L-size paintings in art/portraits-game/{ds1,ds2}/ (what a fresh clone or a player install has):
  D1Pnnn{L,M,S}.bmp / D2Pnnn{L,M,S}.bmp   L = 3x, M = 2x, S = original size; nnn = PORT chunk id
  pictures.2da                          one row per portrait base name (native GemRB chargen table,
                                        bg2 GUICG12 reads it and appends L/M/S)
GENDER comes from portrait_genders.txt (tagged by eye; M=1, F=2, X=0 never offered); rows are written
male, then female, then X, and the build fails if a set lacks either gender or a portrait is untagged.
HAIR/SKIN/MAJOR/MINOR default to 0.
Usage: portraits.py <out override dir> [DS1 dir] [DS2 dir]; a missing install is skipped with a note.
       portraits.py --commit-painted [DS1 dir] [DS2 dir]   (re)write art/portraits-game from the local originals
"""
import os, sys
sys.path.insert(0, os.path.dirname(__file__))
from gff import GFF, game_file
import dsimg, paths

SIZES = (('L', 3), ('M', 2), ('S', 1))
OVERRIDE_EXTS = ('.png', '.jpg', '.jpeg', '.webp', '.bmp')
PREFIX_SUBDIR = {'D1P': 'ds1', 'D2P': 'ds2'}
# Committed painted portraits at L size (portraits-ship-painted), written from the local originals by --commit-painted.
# M and S are Lanczos-scaled from these: checked against M and S scaled from the originals, PSNR >= 52.7 dB (37
# portraits sampled, 2026-12-17), so only L is committed.
GAME_ROOT = os.path.join(paths.CHECKOUT, 'art', 'portraits-game')


def _override_dir(prefix, override_root=None):
    """Directory of optional local painted portraits for `prefix` (D1P -> ds1, D2P -> ds2), or None."""
    sub = PREFIX_SUBDIR.get(prefix.upper())
    if not sub:
        return None
    if override_root is not None:
        return os.path.join(override_root, sub) if override_root else None
    env = os.environ.get('DS_PORTRAITS')
    if env is not None:
        return os.path.join(os.path.abspath(env), sub) if env.strip() else None
    for base in (paths.CHECKOUT, paths.MAIN):
        cand = os.path.join(base, 'art', 'portraits', sub)
        if os.path.isdir(cand):
            return cand
    return None


def _override_index(ov_dir):
    """Map portrait chunk id (int) -> path for `<id>.<ext>` files (00001.jpg, 001.png, 1.png), ignoring *_alt*."""
    if not ov_dir or not os.path.isdir(ov_dir):
        return {}
    by_id = {}
    ext_rank = {e: idx for idx, e in enumerate(OVERRIDE_EXTS)}
    for fname in sorted(os.listdir(ov_dir)):
        stem, ext = os.path.splitext(fname)
        ext_l = ext.lower()
        if ext_l not in ext_rank or not stem.isdigit():
            continue
        pid = int(stem)
        path = os.path.join(ov_dir, fname)
        prev = by_id.get(pid)
        if prev is None or ext_rank[ext_l] < prev[0]:
            by_id[pid] = (ext_rank[ext_l], path)
    return {pid: p for pid, (_, p) in by_id.items()}


def _game_dir(prefix, game_root=None):
    """Committed L-size painted portraits for `prefix` (art/portraits-game/{ds1,ds2}), or None."""
    sub = PREFIX_SUBDIR.get(prefix.upper())
    return os.path.join(game_root or GAME_ROOT, sub) if sub else None


def _load_override(path, crop=True):
    """Open an override image as RGB, center-cropping to square if non-square (unless `crop` is false: a committed
    L-size image already has the PORT chunk's shape, 219x216 for some DS2 ones)."""
    from PIL import Image
    with Image.open(path) as raw:
        im = raw.convert('RGB')
    if crop and im.width != im.height:
        side = min(im.width, im.height)
        left = (im.width - side) // 2
        top = (im.height - side) // 2
        im = im.crop((left, top, left + side, top + side))
    return im


def _first_frame(chunk):
    f = dsimg.decode_upright(chunk, 0, 'PORT')   # DS1's RLE flipped, DS2's PLNR as decoded
    if f.w == 0 or f.h == 0:
        raise ValueError('empty frame')
    return f


def _frames(game_dir):
    """(GPLDATA GFF, {PORT id: first frame}) of a game install; an undecodable chunk is skipped with a note."""
    gpl = GFF(game_file(game_dir, 'GPLDATA.GFF'))
    frames = {}
    for i in sorted(gpl.types.get('PORT', {})):
        try:
            frames[i] = _first_frame(gpl.get('PORT', i))
        except Exception as e:
            print(f'  PORT {i}: skipped ({e})')
    return gpl, frames


def extract(game_dir, prefix, out, override_root=None, game_root=None):
    """Write <prefix>nnn{L,M,S}.bmp for every PORT chunk; return the base names written. Each portrait comes from
    the local original painting if there is one, else the committed L-size painting, else the GFF pixel art."""
    from PIL import Image
    gpl, frames = _frames(game_dir)
    ds2 = os.path.exists(game_file(game_dir, 'OBJEX.GFF'))
    pal_src = GFF(game_file(game_dir, 'RGN001.GFF')) if ds2 else gpl
    pal = dsimg.palette(pal_src.get('PAL ', 1))
    ov_dir = _override_dir(prefix, override_root)
    ov_index = _override_index(ov_dir)
    gm_dir = _game_dir(prefix, game_root)
    gm_index = _override_index(gm_dir)
    local = committed = 0
    names = []
    for i, f in frames.items():
        if i in ov_index or i in gm_index:
            im = _load_override(ov_index[i]) if i in ov_index else _load_override(gm_index[i], crop=False)
            resample = Image.Resampling.LANCZOS
            local, committed = (local + 1, committed) if i in ov_index else (local, committed + 1)
        else:
            im = f.to_image(pal, transparent=None).convert('RGB')
            resample = Image.NEAREST
        base = f'{prefix}{i:03d}'
        for suffix, k in SIZES:
            im.resize((f.w * k, f.h * k), resample).save(os.path.join(out, base + suffix + '.bmp'))
        names.append(base)
    if local or committed:
        print(f'portraits: {prefix} {local + committed}/{len(names)} overridden ({local} from {ov_dir}, '
              f'{committed} from {gm_dir})')
    return names


def commit_painted(ds1_dir, ds2_dir, override_root=None, game_root=None):
    """Write art/portraits-game/{ds1,ds2}/<id>.png at L size from the local originals (rerun after replacing one).
    The L image is exactly what extract() makes from the original, so a build from the committed set has the same L
    and near-identical M and S. Returns {prefix: count written}."""
    from PIL import Image
    done = {}
    for d, prefix in ((ds1_dir, 'D1P'), (ds2_dir, 'D2P')):
        ov_index = _override_index(_override_dir(prefix, override_root))
        if not d or not os.path.exists(game_file(d, 'GPLDATA.GFF')) or not ov_index:
            print(f'portraits: {prefix} not written (no GPLDATA.GFF in {d}, or no local originals)')
            continue
        out = _game_dir(prefix, game_root)
        os.makedirs(out, exist_ok=True)
        _, frames = _frames(d)
        n = 0
        for i, f in frames.items():
            if i in ov_index:
                im = _load_override(ov_index[i]).resize((f.w * 3, f.h * 3), Image.Resampling.LANCZOS)
                im.save(os.path.join(out, f'{i:05d}.png'), optimize=True)
                n += 1
        stale = sorted(p for p in _override_index(out) if p not in ov_index or p not in frames)
        print(f'portraits: {prefix} {n}/{len(frames)} written to {out}'
              + (f'; no original for committed ids {stale}, remove them by hand' if stale else ''))
        done[prefix] = n
    return done


GENDER_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'portrait_genders.txt')
GENDER_CODE = {'M': 1, 'F': 2, 'X': 0}


def load_genders(path=GENDER_FILE):
    """portrait_genders.txt -> {base name: GENDER}; pairs `D1P001 M`, any number per line, # comments."""
    tags = {}
    for line in open(path, encoding='utf-8'):
        words = line.split('#', 1)[0].split()
        if len(words) % 2:
            raise ValueError(f'{path}: odd token count in {line!r}')
        for name, tag in zip(words[::2], words[1::2]):
            tags[name.upper()] = GENDER_CODE[tag.upper()]
    return tags


def gender_rows(names, tags):
    """Sort names male, female, then untagged-for-chargen (0), each in input order; check the counts.

    bg2 GUICG12 finds the first GENDER 2 row as the female start and only offers rows whose GENDER
    equals the PC's, so GENDER 0 rows (creatures, masks) are never shown. Every set with portraits must
    offer both genders, and every portrait must be tagged."""
    missing = [n for n in names if n not in tags]
    if missing:
        raise ValueError(f'portraits without a gender tag in {GENDER_FILE}: {" ".join(missing)}')
    for prefix in sorted({n[:3] for n in names}):
        g = [tags[n] for n in names if n.startswith(prefix)]
        m, f, x = g.count(1), g.count(2), g.count(0)
        print(f'portraits: {prefix} {m} male, {f} female, {x} not offered')
        if not m or not f:
            raise ValueError(f'portraits: {prefix} must offer male and female faces')
    order = {1: 0, 2: 1, 0: 2}
    return sorted(((n, tags[n]) for n in names), key=lambda r: order[r[1]])


def pictures_2da(rows):
    out = ['2DA V1.0', '-1', ' ' * 14 + 'GENDER     HAIR     SKIN     MAJOR    MINOR']
    out += [n.ljust(14) + str(g).ljust(11) + '0        0        0        0' for n, g in rows]
    return '\n'.join(out) + '\n'


def main(out, ds1_dir, ds2_dir):
    names = []
    for d, prefix in ((ds1_dir, 'D1P'), (ds2_dir, 'D2P')):
        if d and os.path.exists(game_file(d, 'GPLDATA.GFF')):
            n = extract(d, prefix, out)
            print(f'portraits: {prefix} {len(n)} from {d}')
            names += n
        else:
            print(f'portraits: {prefix} skipped, no GPLDATA.GFF in {d}')
    open(os.path.join(out, 'pictures.2da'), 'w', encoding='utf-8', newline='\n').write(pictures_2da(gender_rows(names, load_genders())))
    return names


if __name__ == '__main__':
    if sys.argv[1:2] == ['--commit-painted']:
        a = sys.argv[2:] + [None, None]
        commit_painted(a[0] or paths.DS1_DATA, a[1] or paths.DS2_DATA)
    else:
        a = sys.argv[1:] + [None, None]
        main(a[0], a[1], a[2])
