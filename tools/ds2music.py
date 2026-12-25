"""DS2 music: the original's CD tracks (GOG MUSIC\\TrackNN.ogg) as GemRB MUS playlists, chosen like DJ.DAT.

DS2 plays CD audio, so nothing is synthesised: the OGGs (44.1 kHz stereo) are copied once to
music/DS2/DS2Tnn.ogg and every playlist names them (MUSImporter plays <PLName>/<PLName><entry>,
and PLName is the first line of the .mus, so all playlists share one folder). Rules
(/engine/ds2-cd-audio.md): track = song + 1, every track loops until something else plays.

  DJ.DAT: byte count, word 1000, then count records of 6 bytes:
          A region (0xFF = any), B chance, C intensity bucket 1-3, D class word (1 explore,
          2 post-theme pool, dead in 1.10, 3 combat), E song.

Playlists written (ds2*.mus; GemRB has one day/night slot and one battle slot per area, no pool):
  ds2x<rr>  exploration for DJ region rr (hex): the region's class-1 theme, or for a region without
            one a theme from the 0xFF pool (songs 11-20, chosen by region so areas differ), then the
            class-2 songs (region-matched records, else the 0xFF ones; user decision 2026-12-02 to
            keep tracks 22-36), then back to the theme.
  ds2b<c>   combat, bucket C = 1 low, 2 mid, 3 high: that bucket's class-3 songs in turn.
  ds2title  track 02 (song 1, after the startup cinematic); also written as theme.mus, the
            start-menu playlist the shared darksun Start.py loads (not a songlist.2da row).
  ds2fli<n> the cinematic n.FLI: track n + 36.

`python tools/ds2music.py <DS2 dir> <music dir>` writes them; `--selftest` checks the table and
the plan against the user's DJ.DAT ($DS_DS2) without copying audio.
"""
import os, shutil, struct, sys, tempfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import gamedirs

PL = 'DS2'                     # shared playlist folder / file prefix
POOL = 0xFF


def parse_dj(data: bytes) -> list:
    """DJ.DAT -> [dict(region, chance, bucket, cls, song)]."""
    count = data[0]
    recs = []
    for k in range(count):
        a, b, c, d, e = struct.unpack_from('<BBBHB', data, 3 + 6 * k)
        recs.append(dict(region=a, chance=b, bucket=c, cls=d, song=e))
    return recs


def track(song: int) -> int:
    return song + 1


def _songs(recs, cls, region=None, bucket=None):
    out = []
    for r in recs:
        if r['cls'] != cls or (region is not None and r['region'] != region):
            continue
        if bucket is not None and r['bucket'] != bucket:
            continue
        if r['song'] not in out:
            out.append(r['song'])
    return out


def regions(recs) -> list:
    """DJ regions that have their own record (class 1 or 2)."""
    return sorted({r['region'] for r in recs if r['region'] != POOL and r['cls'] in (1, 2)})


def explore_songs(recs, region: int) -> list:
    """Theme, then the class-2 pool, for one DJ region (POOL = a region with no records)."""
    own = _songs(recs, 1, region)
    if own:
        theme = own[0]
    else:
        pool = _songs(recs, 1, POOL)
        theme = pool[region % len(pool)] if region != POOL else pool[0]
    extra = _songs(recs, 2, region) or _songs(recs, 2, POOL)
    return [theme] + [s for s in extra if s != theme]


def plan(recs) -> dict:
    """Playlist name -> [CD track numbers]."""
    out = {}
    pool = _songs(recs, 1, POOL)
    for i, s in enumerate(pool):                       # one per pool theme, for regions without records
        out[f'ds2x{i:02d}'] = [track(x) for x in [s] + [y for y in _songs(recs, 2, POOL) if y != s]]
    for rg in regions(recs):
        out[f'ds2r{rg:02x}'] = [track(x) for x in explore_songs(recs, rg)]
    for c in (1, 2, 3):
        out[f'ds2b{c}'] = [track(x) for x in _songs(recs, 3, bucket=c)]
    out['ds2title'] = [track(1)]
    for n in range(1, 6):
        out[f'ds2fli{n}'] = [track(n + 35)]
    return out


def mus_text(tracks: list) -> str:
    """A MUS playlist over DS2/DS2Tnn: entries play in order, the last wraps to the first."""
    lines = [PL, str(len(tracks))] + [f'T{t:02d}' for t in tracks]
    return '\n'.join(lines) + '\n'


TITLE_ALIAS = 'theme'                      # start-menu playlist name Start.py loads (ds2-start-menu-music)


def write(ds2_dir: str, music_dir: str, copy: bool = True) -> dict:
    """Write every ds2*.mus into music_dir and copy the tracks they use to music_dir/DS2/."""
    recs = parse_dj(open(os.path.join(ds2_dir, 'DJ.DAT'), 'rb').read())
    pls = plan(recs)
    sub = os.path.join(music_dir, PL)
    os.makedirs(sub, exist_ok=True)
    used = sorted({t for ts in pls.values() for t in ts})
    for t in used:
        name = f'MUSIC/Track{t:02d}.ogg'      # GOG beside the data; Steam TRACKnn.OGG two levels up
        src = gamedirs.cd_file(ds2_dir, name)
        dst = os.path.join(sub, f'{PL}T{t:02d}.ogg')
        if not src or not os.path.isfile(src):
            raise FileNotFoundError(os.path.join(ds2_dir, name))
        if copy and (not os.path.isfile(dst) or os.path.getsize(dst) != os.path.getsize(src)):
            shutil.copyfile(src, dst)
    for name, ts in pls.items():
        with open(os.path.join(music_dir, name + '.mus'), 'w', encoding='ascii', newline='\n') as f:
            f.write(mus_text(ts))
    # the shared darksun Start.py plays theme.mus on the start menu (DS1 ships one): DS2's is ds2title.
    # Not a playlist of plan(), so songlist.2da rows stay as they are.
    with open(os.path.join(music_dir, TITLE_ALIAS + '.mus'), 'w', encoding='ascii', newline='\n') as f:
        f.write(mus_text(pls['ds2title']))
    return pls


SHARED_REGION = {0x39: 0x38, 0x3A: 0x38}   # RGN files whose DJ region is another's (ds2-cd-audio.md table)
BUCKETS = ('ds2b1', 'ds2b2', 'ds2b3')      # combat songs by REQUEST 52's level (translate.ds2req sets the battle slot)
BATTLE = BUCKETS[0]                        # the slot in the ARE: a new game's level is 1, the low bucket


def dj_region(rgn: int) -> int:
    """RGN file number -> DJ.DAT region id (the region number, but for the RGN files that share one)."""
    return SHARED_REGION.get(rgn, rgn)


def explore_playlist(pls: dict, rgn: int) -> str:
    """The exploration playlist of one RGN: its own ds2r<rr>, else the pool theme ds2x<region % pool size>."""
    rg = dj_region(rgn)
    own = f'ds2r{rg:02x}'
    if own in pls:
        return own
    npool = len([p for p in pls if p.startswith('ds2x')])
    return f'ds2x{rg % npool:02d}'


def songlist(pls: dict) -> tuple:
    """songlist.2da text over every playlist (row 0 = no music) and {playlist: row} for the ARE song slots."""
    rows = ['2DA V1.0', '*', '        Name            RESOURCE', '0       no_music        *']
    idx = {}
    for k, name in enumerate(pls, 1):
        idx[name] = k
        rows.append(f'{k:<8}{name:<16}{name}.mus')
    return '\n'.join(rows) + '\n', idx


def area_songs(idx: dict, pls: dict, rgn: int) -> list:
    """ARE song slots (day, night, win, battle, lose) for one RGN."""
    ex = idx[explore_playlist(pls, rgn)]
    return [ex, ex, 0, idx[BATTLE], 0]


def selftest(ds2_dir: str) -> int:
    recs = parse_dj(open(os.path.join(ds2_dir, 'DJ.DAT'), 'rb').read())
    p = plan(recs)
    checks = [
        (len(recs) == 38, '38 DJ records'),
        (_songs(recs, 3) == list(range(1, 11)), 'combat songs 1-10'),
        (_songs(recs, 1, POOL) == [s for s in range(11, 21) if s != 18], 'pool songs 11-20 minus 18'),
        (p['ds2r01'][0] == 19, 'region 1 theme = track 19'),
        (p['ds2r01'][1:] == [35, 36], 'region 1 class-2 = tracks 35, 36'),
        (p['ds2r38'] == [p['ds2x%02d' % (0x38 % 9)][0], 30, 31], 'region 0x38: pool theme + tracks 30, 31'),
        (p['ds2r42'][1:] == [32, 33], 'region 0x42 class-2 = tracks 32, 33'),
        (sorted(p['ds2b1'] + p['ds2b2'] + p['ds2b3']) == list(range(2, 12)), 'combat buckets cover tracks 2-11'),
        (p['ds2b3'] == [2, 4, 6], 'high bucket = tracks 2, 4, 6'),
        (p['ds2fli1'] == [37] and p['ds2fli5'] == [41], 'n.FLI = track n + 36'),
        (all(22 <= t <= 36 for t in p['ds2x00'][1:]) and len(p['ds2x00']) == 10, 'pool playlist: theme + 9 class-2'),
        (explore_playlist(p, 0x3A) == 'ds2r38' and explore_playlist(p, 0x01) == 'ds2r01', 'RGN03A, RGN001 own lists'),
        (explore_playlist(p, 0x10) == 'ds2x%02d' % (0x10 % 9), 'region without records: pool theme'),
    ]
    sl, idx = songlist(p)
    checks.append((area_songs(idx, p, 0x42) == [idx['ds2r42']] * 2 + [0, idx['ds2b1'], 0], 'RGN042 ARE song slots'))
    checks.append((sl.count('.mus') == len(p), 'songlist.2da: one row per playlist'))
    with tempfile.TemporaryDirectory() as td:
        write(ds2_dir, td, copy=False)
        txt = open(os.path.join(td, 'ds2r01.mus'), encoding='ascii').read()
        checks.append((txt == 'DS2\n3\nT19\nT35\nT36\n', 'ds2r01.mus text'))
        checks.append((len([f for f in os.listdir(td) if f.endswith('.mus')]) == len(p) + 1,
                       'one .mus per playlist, plus the theme alias'))
        alias = open(os.path.join(td, TITLE_ALIAS + '.mus'), encoding='ascii').read()
        checks.append((alias == open(os.path.join(td, 'ds2title.mus'), encoding='ascii').read(),
                       'theme.mus is ds2title.mus'))
    bad = [msg for ok, msg in checks if not ok]
    for name, ts in p.items():
        print(f'{name:9s} ' + ' '.join(f'{t:02d}' for t in ts))
    print('selftest:', 'FAIL ' + '; '.join(bad) if bad else f'ok ({len(checks)} checks)')
    return 1 if bad else 0


if __name__ == '__main__':
    if len(sys.argv) >= 2 and sys.argv[1] == '--selftest':
        sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
        from paths import DS2_DATA
        sys.exit(selftest(sys.argv[2] if len(sys.argv) > 2 else DS2_DATA))
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    for name, ts in write(sys.argv[1], sys.argv[2]).items():
        print(name, ts)
