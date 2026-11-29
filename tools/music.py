"""DS1 audio conversion: BVOC sound effects -> WAV, GSEQ XMI music -> OPL2 FM WAV + GemRB MUS + songlist.2da.

Pure Python + numpy, using DS1's own STDPATCH.AD (Miles AIL OPL2 FM timbre bank) so builds need no
external synthesizer or soundfont. Each GSEQ track is parsed once (preserving channel state across
sections), synthesized via vectorized 2-op FM, and sliced at its XMIDI branch/loop boundaries into
GemRB .mus playlists (one songlist.2da row per (track, intensity level)).
"""
import io, os, struct, wave
import numpy as np
import gff, voc

XMI_HZ = 120.0
SAMPLE_RATE = 22050
# OPL2 frequency multiplier table (reg 0x20 bits 0..3)
_MULT = (0.5, 1.0, 2.0, 3.0, 4.0, 5.0, 6.0, 7.0, 8.0, 9.0, 10.0, 10.0, 12.0, 12.0, 15.0, 15.0)
# Approximate OPL2 ADSR times in seconds for 4-bit rate values 0..15 (0 = infinite/instant-off)
_ATTACK_S = (10.0, 3.0, 1.8, 1.0, 0.55, 0.30, 0.16, 0.085, 0.045, 0.024, 0.013, 0.007, 0.004, 0.002, 0.001, 0.0005)
_DECAY_S = (30.0, 12.0, 7.0, 4.0, 2.2, 1.2, 0.65, 0.35, 0.19, 0.10, 0.055, 0.030, 0.016, 0.009, 0.005, 0.0025)


def _read_vlq(data, pos):
    v = 0
    while pos < len(data):
        b = data[pos]; pos += 1
        v = (v << 7) | (b & 0x7F)
        if not (b & 0x80):
            break
    return v, pos


def _iter_iff(data, start, end):
    pos = start
    while pos + 8 <= end:
        tag = data[pos:pos + 4]
        sz, = struct.unpack_from('>I', data, pos + 4)
        body_start = pos + 8
        body_end = min(end, body_start + sz)
        yield tag, body_start, body_end
        pos = body_start + sz + (sz & 1)


def parse_xmi(data: bytes) -> dict:
    """Parse a DS1 XMI chunk (FORM XDIR / CAT XMID / FORM XMID / EVNT) into notes, branches, and loops."""
    evnt = None
    # DS1's FORM XDIR declares size covering only INFO; CAT XMID follows as a sibling.
    for tag, s, e in _iter_iff(data, 0, len(data)):
        if tag == b'CAT ' and data[s:s + 4] == b'XMID':
            for t2, s2, e2 in _iter_iff(data, s + 4, e):
                if t2 == b'FORM' and data[s2:s2 + 4] == b'XMID':
                    for t3, s3, e3 in _iter_iff(data, s2 + 4, e2):
                        if t3 == b'EVNT':
                            evnt = data[s3:e3]
                            break
                    if evnt is not None:
                        break
            if evnt is not None:
                break
    if evnt is None:
        raise ValueError('XMI has no EVNT chunk')

    prog = [0] * 16
    vol = [100] * 16
    expr = [127] * 16
    bend = [0.0] * 16   # semitones
    notes = []          # (tick, dur, ch, note, vel, prog, eff_vol, bend)
    branches = []       # (branch_id, tick)
    loops = []          # (start_tick, end_tick)
    loop_stack = []

    tick = 0
    pos = 0
    n = len(evnt)
    while pos < n:
        b = evnt[pos]
        if b < 0x80:
            while pos < n and evnt[pos] < 0x80:
                tick += evnt[pos]
                pos += 1
            continue
        status = b; pos += 1
        if status == 0xFF:
            if pos >= n:
                break
            mtype = evnt[pos]; pos += 1
            mlen, pos = _read_vlq(evnt, pos)
            pos += mlen
            if mtype == 0x2F:
                break
        elif status in (0xF0, 0xF7):
            slen, pos = _read_vlq(evnt, pos)
            pos += slen
        else:
            hi = status & 0xF0
            ch = status & 0x0F
            if hi == 0x90:
                note, vel = evnt[pos], evnt[pos + 1]; pos += 2
                dur, pos = _read_vlq(evnt, pos)
                if vel > 0 and dur > 0:
                    eff_vol = (vol[ch] * expr[ch]) / (127.0 * 127.0)
                    notes.append((tick, dur, ch, note, vel, prog[ch], eff_vol, bend[ch]))
            elif hi == 0xC0:
                prog[ch] = evnt[pos]; pos += 1
            elif hi == 0xD0:
                pos += 1
            elif hi == 0xB0:
                cc, val = evnt[pos], evnt[pos + 1]; pos += 2
                if cc == 7:
                    vol[ch] = val
                elif cc == 11:
                    expr[ch] = val
                elif cc == 121:
                    vol[ch] = 100; expr[ch] = 127; bend[ch] = 0.0
                elif cc == 116:   # XMIDI FOR loop start
                    loop_stack.append(tick)
                elif cc == 117:   # XMIDI NEXT loop end
                    if loop_stack:
                        loops.append((loop_stack.pop(), tick))
                elif cc == 120:   # XMIDI Sequence Branch Index
                    branches.append((val, tick))
            elif hi == 0xE0:
                lo, msb = evnt[pos], evnt[pos + 1]; pos += 2
                bend[ch] = (((msb << 7) | lo) - 8192) * (2.0 / 8192.0)
            elif hi in (0x80, 0xA0):
                pos += 2

    # Deduplicate branch markers by branch id (keep first occurrence)
    seen_b = {}
    for bid, bt in branches:
        if bid not in seen_b:
            seen_b[bid] = bt
    uniq_branches = sorted(seen_b.items(), key=lambda x: x[1])
    return {'total_ticks': tick, 'notes': notes, 'branches': uniq_branches, 'loops': loops}


def load_stdpatch(path: str) -> dict:
    """Read Miles AIL STDPATCH.AD OPL2 global timbre library -> {(bank, patch): params}."""
    raw = open(path, 'rb').read()
    out = {}
    pos = 0
    while pos + 6 <= len(raw):
        patch, bank, off = struct.unpack_from('<BBI', raw, pos)
        if patch == 0xFF and bank == 0xFF:
            break
        pos += 6
        if off + 14 <= len(raw):
            ln, trans, m_ave, m_ksl, m_ad, m_sr, m_ws, fb_cnt, c_ave, c_ksl, c_ad, c_sr, c_ws = \
                struct.unpack_from('<HBBBBBBBBBBBB', raw, off)
            out[(bank, patch)] = (trans, m_ave, m_ksl, m_ad, m_sr, m_ws, fb_cnt, c_ave, c_ksl, c_ad, c_sr, c_ws)
    return out


def _adsr(t: np.ndarray, dur: float, ave: int, ad: int, sr_byte: int) -> np.ndarray:
    """Vectorized OPL2-like ADSR envelope over time array t (seconds)."""
    ar, dr = (ad >> 4) & 0xF, ad & 0xF
    sl, rr = (sr_byte >> 4) & 0xF, sr_byte & 0xF
    sustain_hold = bool(ave & 0x20)
    t_a = _ATTACK_S[ar]
    t_d = _DECAY_S[dr]
    t_r = _DECAY_S[rr]
    s_lvl = 10.0 ** (-3.0 * sl / 20.0) if sl < 15 else 0.0

    # Attack phase: linear ramp 0 -> 1 over [0, t_a]
    env = np.clip(t / t_a, 0.0, 1.0)
    # Decay phase: exponential from 1 -> s_lvl starting at t_a
    after_a = np.maximum(0.0, t - t_a)
    if sustain_hold:
        dec = s_lvl + (1.0 - s_lvl) * np.exp(-3.0 * after_a / t_d)
    else:
        # Percussive (EG_TYP=0): decays to s_lvl, then releases immediately
        dec = np.exp(-3.0 * after_a / max(t_d, 0.005))
    env = np.where(t < t_a, env, dec)
    # Release phase after note-off (t > dur)
    after_off = np.maximum(0.0, t - dur)
    if rr > 0:
        env = np.where(t > dur, env * np.exp(-4.0 * after_off / t_r), env)
    else:
        env = np.where(t > dur, env * np.exp(-4.0 * after_off / 0.5), env)
    return env


def _opl_wave(ws: int, phase: np.ndarray) -> np.ndarray:
    """OPL2 waveform select 0..3."""
    s = np.sin(phase)
    w = ws & 3
    if w == 0:
        return s
    if w == 1:
        return np.maximum(0.0, s)
    if w == 2:
        return np.abs(s)
    # w == 3: quarter-sine pulse (positive only on [0, pi/2) mod pi)
    p = np.mod(phase, np.pi)
    return np.where(p < (0.5 * np.pi), np.abs(s), 0.0)


def render_track(parsed: dict, patches: dict, sr: int = SAMPLE_RATE) -> np.ndarray:
    """Synthesize a parsed XMI track to mono int16 PCM using STDPATCH.AD OPL2 FM patches."""
    total_s = parsed['total_ticks'] / XMI_HZ
    buf = np.zeros(int((total_s + 2.0) * sr), dtype=np.float32)
    two_pi = np.float32(2.0 * np.pi)

    for tick, dur_t, ch, note, vel, prog, eff_vol, bend in parsed['notes']:
        is_drum = (ch == 9)
        p = patches.get((127, note)) if is_drum else patches.get((0, prog))
        if p is None:
            p = patches.get((0, 0))
            if p is None:
                continue
        trans, m_ave, m_ksl, m_ad, m_sr, m_ws, fb_cnt, c_ave, c_ksl, c_ad, c_sr, c_ws = p

        if is_drum:
            midi_note = float(trans if trans > 0 else note)
        else:
            st = trans - 256 if trans >= 128 else trans
            midi_note = float(note + st) + bend
        f0 = 440.0 * (2.0 ** ((midi_note - 69.0) / 12.0))
        f_m = f0 * _MULT[m_ave & 0x0F]
        f_c = f0 * _MULT[c_ave & 0x0F]

        dur_s = dur_t / XMI_HZ
        rr = c_sr & 0x0F
        rel_s = min(1.5, _DECAY_S[rr] * 1.5 if rr > 0 else 0.4)
        if not (c_ave & 0x20):
            # Percussive envelope dies on its own; cap tail
            dur_s = min(dur_s, 0.8)
            rel_s = min(rel_s, 0.6)
        tot_note_s = dur_s + rel_s

        i0 = int(tick / XMI_HZ * sr)
        n_samp = int(tot_note_s * sr)
        if n_samp <= 0 or i0 >= len(buf):
            continue
        i1 = min(len(buf), i0 + n_samp)
        n_samp = i1 - i0
        t = np.arange(n_samp, dtype=np.float32) / np.float32(sr)

        a_m = np.float32(10.0 ** (-0.75 * (m_ksl & 0x3F) / 20.0))
        a_c = np.float32(10.0 ** (-0.75 * (c_ksl & 0x3F) / 20.0) * (vel / 127.0) * eff_vol)
        if a_c < 1e-4:
            continue

        env_m = _adsr(t, dur_s, m_ave, m_ad, m_sr).astype(np.float32)
        env_c = _adsr(t, dur_s, c_ave, c_ad, c_sr).astype(np.float32)

        ph_m = (two_pi * np.float32(f_m)) * t
        fb = (fb_cnt >> 1) & 7
        if fb:
            fb_amt = np.float32(0.06 * (2 ** (fb - 1)))
            mod = a_m * env_m * _opl_wave(m_ws, ph_m + fb_amt * np.sin(ph_m))
        else:
            mod = a_m * env_m * _opl_wave(m_ws, ph_m)

        ph_c = (two_pi * np.float32(f_c)) * t
        if fb_cnt & 1:   # additive
            out = (a_c * env_c) * _opl_wave(c_ws, ph_c) + (np.float32(0.5 * (vel / 127.0) * eff_vol)) * mod
        else:            # FM
            out = (a_c * env_c) * _opl_wave(c_ws, ph_c + np.float32(4.0) * mod)

        buf[i0:i1] += out

    # Trim to track length + short tail, normalize cleanly to int16
    end_idx = min(len(buf), int((total_s + 0.5) * sr))
    buf = buf[:end_idx]
    peak = float(np.max(np.abs(buf))) if len(buf) else 0.0
    if peak > 1e-6:
        # Soft-limit loud peaks while preserving dynamics
        scale = 0.85 / peak if peak > 1.0 else min(0.85 / peak, 1.5)
        buf = np.tanh(buf * np.float32(scale))
    return (buf * 30000.0).astype(np.int16)


def _pcm_to_wav(pcm: np.ndarray, sr: int = SAMPLE_RATE) -> bytes:
    bio = io.BytesIO()
    with wave.open(bio, 'wb') as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(sr)
        w.writeframes(pcm.tobytes())
    return bio.getvalue()


def _write_mus(binm: str, pl_name: str, pcm: np.ndarray, intro_range, loop_range, sr: int = SAMPLE_RATE):
    """Write music/<pl_name>.mus and music/<pl_name>/<pl_name>{A,B}.wav."""
    sub = os.path.join(binm, pl_name)
    os.makedirs(sub, exist_ok=True)
    lines = [pl_name]
    if intro_range is not None:
        i0, i1 = intro_range
        l0, l1 = loop_range
        open(os.path.join(sub, f'{pl_name}A.wav'), 'wb').write(_pcm_to_wav(pcm[i0:i1], sr))
        open(os.path.join(sub, f'{pl_name}B.wav'), 'wb').write(_pcm_to_wav(pcm[l0:l1], sr))
        lines += ['2', 'A', 'B   B   @TAG end']
    else:
        l0, l1 = loop_range
        open(os.path.join(sub, f'{pl_name}A.wav'), 'wb').write(_pcm_to_wav(pcm[l0:l1], sr))
        lines += ['1', 'A   A   @TAG end']
    open(os.path.join(binm, f'{pl_name.lower()}.mus'), 'w', encoding='ascii', newline='\n').write('\n'.join(lines) + '\n')


def _section_slices(parsed: dict, total_samples: int, sr: int = SAMPLE_RATE):
    """Return [(branch_id, intro_slice_or_None, loop_slice)] for a parsed track."""
    def t2s(t):
        return min(total_samples, max(0, int(t / XMI_HZ * sr)))

    branches = parsed['branches']
    loops = parsed['loops']
    tot = parsed['total_ticks']
    out = []
    if branches:
        for idx, (bid, t0) in enumerate(branches):
            t1 = branches[idx + 1][1] if idx + 1 < len(branches) else tot
            # Pick the longest loop falling inside this section
            cands = [(ls, le) for ls, le in loops if ls >= t0 - 20 and le <= t1 + 20 and le > ls]
            if cands:
                ls, le = max(cands, key=lambda x: x[1] - x[0])
            else:
                ls, le = t0, t1
            intro_start = 0 if idx == 0 else t0
            intro = (t2s(intro_start), t2s(ls)) if (ls - intro_start) >= 24 else None
            loop = (t2s(ls), max(t2s(ls) + sr // 4, t2s(le)))
            out.append((bid, intro, loop))
    else:
        if loops:
            ls, le = max(loops, key=lambda x: x[1] - x[0])
        else:
            ls, le = 0, tot
        intro = (0, t2s(ls)) if ls >= 24 else None
        loop = (t2s(ls), max(t2s(ls) + sr // 4, t2s(le)))
        out.append((1, intro, loop))
    return out


def build_audio(ds1_data: str, bino: str, binm: str):
    """Convert DS1 BVOC sound effects and GSEQ music -> bino (WAV + songlist.2da) and binm (MUS + WAV).

    Returns (sound_ids, song_idx, region_tracks, region_songs):
      - sound_ids: set of int BVOC ids written as D1S<nnn>.WAV
      - song_idx: {(track_id, section_id): songlist_row}
      - region_tracks: {region_id: track_id}
      - region_songs: {region_id: [day, night, win, battle, lose]}
    """
    res = gff.GFF(os.path.join(ds1_data, 'RESOURCE.GFF'))
    os.makedirs(bino, exist_ok=True)
    os.makedirs(binm, exist_ok=True)

    # 1. Sound effects: BVOC -> D1S<nnn>.WAV
    sound_ids = set()
    for sid in sorted(res.types.get('BVOC', {})):
        wav = voc.voc_to_wav(res.get('BVOC', sid))
        open(os.path.join(bino, f'D1S{sid:03d}.WAV'), 'wb').write(wav)
        sound_ids.add(sid)

    # 2. Music: GSEQ -> OPL2 FM WAV + .MUS + songlist.2da
    patches = load_stdpatch(os.path.join(ds1_data, 'STDPATCH.AD'))
    song_idx = {}
    rows = ['2DA V1.0', '*', '        Name            RESOURCE', '0       no_music        *']
    row_num = 1
    for tid in sorted(res.types.get('GSEQ', {})):
        parsed = parse_xmi(res.get('GSEQ', tid))
        pcm = render_track(parsed, patches)
        for bid, intro, loop in _section_slices(parsed, len(pcm)):
            pl = f'DM{tid:02d}_{bid}'
            _write_mus(binm, pl, pcm, intro, loop)
            song_idx[(tid, bid)] = row_num
            rows.append(f'{row_num:<8}d1_t{tid:02d}_s{bid:<8}{pl.lower()}.mus')
            row_num += 1
            if tid == 17 and bid == 1:
                # DS1 main menu theme (Start.py loads theme.mus)
                _write_mus(binm, 'THEME', pcm, intro, loop)

    open(os.path.join(bino, 'songlist.2da'), 'w', encoding='ascii', newline='\n').write('\n'.join(rows) + '\n')

    # 3. Region music mapping from RESOURCE.GFF RDAT (+0x2F track, +0x2E default battle level)
    region_tracks = {}
    region_songs = {}
    for rid in sorted(res.types.get('RDAT', {})):
        d = res.get('RDAT', rid)
        if len(d) <= 0x2F:
            continue
        trk = d[0x2F]
        battle_lvl = d[0x2E]
        region_tracks[rid] = trk
        day = song_idx.get((trk, 1), 0)
        battle = song_idx.get((trk, battle_lvl), day) if battle_lvl > 0 else day
        region_songs[rid] = [day, day, 0, battle, 0]

    return sound_ids, song_idx, region_tracks, region_songs
