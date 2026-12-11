"""Render Dark Sun Online's GSEQ (XMIDI) tracks to WAV for listening; reference only, nothing is shipped.

dso_music.py [dso_game_dir] [out_dir]   (defaults: paths.EXTRACT/dso/game and paths.EXTRACT/dso/music)

Each track is written whole (dso_tNN_whole.wav) and as the slices tools/music.py makes for DS1
(dso_tNN_sB_intro.wav, dso_tNN_sB_loop.wav with the tail folded onto the start), through the same
FluidSynth route and settings. Prints one line per file: name, seconds, peak, tick range.
"""
import os
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor

import numpy as np

import gff
import music
import paths


def main(argv):
    ext = os.path.join(paths.EXTRACT, 'dso')
    game = argv[0] if argv else os.path.join(ext, 'game')
    out = argv[1] if len(argv) > 1 else os.path.join(ext, 'music')
    os.makedirs(out, exist_ok=True)
    res = gff.GFF(gff.game_file(game, 'RESOURCE.GFF'))
    fs, sf = music.find_fluidsynth(), music.find_soundfont()
    if not (fs and sf):
        sys.exit('no FluidSynth or GM soundfont; run tools/fetch_fluidsynth.py')
    print(f'GM via {fs} with {sf}')
    jobs = []   # (name, events, t0, t1, wrap)
    for tid in sorted(res.types.get('GSEQ', {})):
        data = res.get('GSEQ', tid)
        parsed = music.parse_xmi(data)
        ev = music.xmi_events(data)
        tot = parsed['total_ticks']
        print(f'track {tid}: total {tot} ticks, branches {parsed["branches"]}, loops {parsed["loops"]}')
        jobs.append((f'dso_t{tid:02d}_whole', ev, 0, tot, False))
        for bid, intro, loop in music._section_ranges(parsed):
            if intro:
                jobs.append((f'dso_t{tid:02d}_s{bid}_intro', ev, *intro, False))
            jobs.append((f'dso_t{tid:02d}_s{bid}_loop', ev, *loop, True))
    with tempfile.TemporaryDirectory(prefix='dsomusic-') as tmp, ThreadPoolExecutor(8) as ex:
        pcms = list(ex.map(lambda j: music.render_segment_gm(fs, sf, j[1], j[2], j[3], j[4], tmp, j[0]), jobs))
    lines = [f'{"file":<24}{"seconds":>8}{"peak":>8}  ticks (120/s)']
    for (name, _ev, t0, t1, _w), pcm in zip(jobs, pcms):
        open(os.path.join(out, name + '.wav'), 'wb').write(music._pcm_to_wav(pcm, music.GM_RATE))
        lines.append(f'{name:<24}{len(pcm) / music.GM_RATE:>8.1f}{int(np.abs(pcm).max()):>8}  {t0}-{t1}')
    print('\n'.join(lines))
    plyl = {k: res.get('PLYL', k).hex(' ') for k in sorted(res.types.get('PLYL', {}))}
    readme = [
        "Dark Sun Online GSEQ tracks rendered by tools/dso_music.py (reference only: never ship or commit).",
        f"Route: General MIDI through {os.path.basename(fs)} with {os.path.basename(sf)}, tools/music.py settings,",
        "44.1 kHz stereo. _whole = the track once; _sB_loop = the loop slice with its tail folded onto the start",
        "(music.py's DS1 slicing); _sB_intro only where a track has an intro before its loop.",
        "No DSO track has XMIDI branch or loop markers, so each loop slice is the whole track (tail folded).",
        "Peak 32766 = the mix clips somewhere at the shared -g 0.4 gain.",
        "",
        *lines,
        "",
        "Which region plays which track: not found. DSO's RESOURCE.GFF has no RDAT (DS1 keeps the track at",
        "RDAT +0x2F) and no GPL script names music. RESOURCE.GFF PLYL entries (raw; reads like track-id",
        "lists separated by ff, ending in 00 or 64; track 5 has no GSEQ, perhaps CD audio):",
        *[f'  PLYL {k}: {v}' for k, v in plyl.items()],
    ]
    open(os.path.join(out, 'README.txt'), 'w', encoding='ascii', newline='\n').write('\n'.join(readme) + '\n')


if __name__ == '__main__':
    main(sys.argv[1:])
