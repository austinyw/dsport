"""DS1 audio conversion: BVOC sound effects -> WAV, GSEQ XMI music -> WAV + GemRB MUS + songlist.2da.

Music has two renderers. The General MIDI route (the sound the user picked, 2026-12-02) turns each
slice into a standard MIDI file and renders it with FluidSynth through Windows' own GM set
(System32/drivers/gm.dls, the Microsoft GS Wavetable Synth's instruments), or through the free
GeneralUser GS soundfont where gm.dls is missing; see find_fluidsynth / find_soundfont. Neither the
binary nor a soundfont is shipped or committed (tools/fetch_fluidsynth.py downloads them).

Without FluidSynth the build falls back to the OPL2 model: pure Python + numpy, using DS1's own STDPATCH.AD (Miles AIL OPL2 timbre bank) so builds need no
external synthesizer or soundfont. The synth models the YM3812 the way DS1's Miles AIL AdLib driver
drove it: 9 two-operator voices, envelopes in 0.1875 dB steps at the datasheet rates (with key scaling),
key-scale level, waveform select, FM depth and operator feedback as in the chip, and AIL's
velocity/volume -> total-level scaling. Each GSEQ track is sliced at its XMIDI branch/loop points; each
slice is rendered on its own and a loop's release tail is wrapped onto its start, so the loop repeats
without a cut. Run `python tools/music.py <track> [out.wav]` to render one whole track for listening.
"""
import io, os, shutil, struct, subprocess, sys, tempfile, wave
from concurrent.futures import ThreadPoolExecutor
import numpy as np
import gff, voc

XMI_HZ = 120.0           # XMIDI ticks per second (tempo changes are baked into the tick deltas)
SAMPLE_RATE = 22050      # output WAV rate
FS = 44100               # internal synthesis rate (2x, then low-passed and decimated)
OPL_RATE = 49716.0       # YM3812 sample rate (3.579545 MHz / 72): sets the F-number/block split
VOICES = 9               # AIL OPL2 driver: 9 melodic two-operator voices
GAIN = 0.22              # mix level of one full-scale voice; loudest DS1 track (12) peaks near 0.9

# OPL2 frequency multiplier (reg 0x20 bits 0..3)
_MULT = np.array((0.5, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 10, 12, 12, 15, 15), dtype=np.float64)
# Datasheet times at rate value 1 with no key scaling: attack 0 -> max, decay/release 0 dB -> 96 dB
_ATTACK_S_R1 = 2.82624
_DECAY_S_R1 = 39.28064
_MAX_DB = 96.0
_KSL_ROM = (0, 32, 40, 45, 48, 51, 53, 55, 56, 58, 59, 60, 61, 62, 63, 64)
_KSL_SHIFT = (8, 1, 2, 0)
# Miles AIL velocity sensitivity (velocity >> 3 -> 0..127)
_VEL_GRAPH = (82, 85, 88, 91, 94, 97, 100, 103, 106, 109, 112, 115, 118, 121, 124, 127)
_FM_DEPTH = 4095.0 / 1024.0 * 2.0 * np.pi   # full-scale modulator output -> phase offset (radians)
_TAIL_MAX_S = 6.0        # cap on a release tail (rate 0 never releases; the voice is reused first)
_TRI_TREM_HZ, _TRI_VIB_HZ = 3.7, 6.07
_TREM_DB, _VIB_CENTS = 1.0, 7.0   # shallow AM/vibrato depth (reg 0xBD bits 7/6 clear)
_TBL = 1024              # waveform/feedback table length per cycle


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


def _evnt(data: bytes) -> bytes:
    """The EVNT chunk of a DS1 XMI (FORM XDIR / CAT XMID / FORM XMID / EVNT)."""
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
    return evnt


ZERO_DUR_HOLD = int(2 * XMI_HZ)  # longest a duration-0 XMIDI note is held (parse_xmi, xmi_events)


def parse_xmi(data: bytes) -> dict:
    """Parse a DS1 XMI chunk (FORM XDIR / CAT XMID / FORM XMID / EVNT) into notes, branches, and loops.

    Notes are (tick, dur, ch, note, vel, prog, eff_vol, bend, modwheel). Checked against XMI2MID
    conversions of the same music: note content matches and 120 ticks/s gives the right tempo.
    """
    evnt = _evnt(data)
    prog = [0] * 16
    vol = [100] * 16
    expr = [127] * 16
    modw = [0] * 16
    bend = [0.0] * 16   # semitones
    notes = []
    branches = []       # (branch_id, tick)
    loops = []          # (start_tick, end_tick)
    loop_stack = []
    keyed = {}          # (ch, note) -> ticks of its strikes and offs, for duration-0 notes
    zero = []           # indexes into notes of duration-0 note-ons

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
                if vel > 0:
                    eff_vol = (vol[ch] * expr[ch]) / (127.0 * 127.0)
                    k = keyed.setdefault((ch, note), [])
                    k.append(tick)
                    if dur > 0:
                        k.append(tick + dur)
                    else:
                        zero.append(len(notes))
                    notes.append((tick, dur, ch, note, vel, prog[ch], eff_vol, bend[ch], modw[ch]))
            elif hi == 0xC0:
                prog[ch] = evnt[pos]; pos += 1
            elif hi == 0xD0:
                pos += 1
            elif hi == 0xB0:
                cc, val = evnt[pos], evnt[pos + 1]; pos += 2
                if cc == 1:
                    modw[ch] = val
                elif cc == 7:
                    vol[ch] = val
                elif cc == 11:
                    expr[ch] = val
                elif cc == 121:
                    vol[ch] = 100; expr[ch] = 127; bend[ch] = 0.0; modw[ch] = 0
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
            elif hi == 0x80:
                keyed.setdefault((ch, evnt[pos]), []).append(tick)
                pos += 2
            elif hi == 0xA0:
                pos += 2

    # Duration-0 notes are real hits (drums, accents): hold each until its key's next strike or off on
    # that channel, at most ZERO_DUR_HOLD ticks, the rule xmi_events uses for the General MIDI route.
    for i in zero:
        nt = notes[i]
        end = min([nt[0] + ZERO_DUR_HOLD, *(t for t in keyed[(nt[2], nt[3])] if t > nt[0])])
        notes[i] = (nt[0], end - nt[0]) + nt[2:]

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


# ---------------------------------------------------------------- OPL2 model

def _wave_tables() -> np.ndarray:
    """OPL2 waveforms 0..3 over one cycle (_TBL points): sine, half sine, abs sine, pulse (quarter) sine."""
    ph = np.arange(_TBL) * (2.0 * np.pi / _TBL)
    s = np.sin(ph)
    q = (np.arange(_TBL) * 4 // _TBL) & 1          # quarter 1 and 3 of the cycle
    return np.stack([s, np.maximum(s, 0.0), np.abs(s), np.where(q == 0, np.abs(s), 0.0)]).astype(np.float32)


_WAVES = _wave_tables()
_FB_LEVELS = np.arange(0.0, _MAX_DB + 0.75, 0.75)   # modulator attenuation steps for the feedback tables
_FB_TABLES = {}


def _feedback_table(fb: int, ws: int) -> np.ndarray:
    """Steady-state output of a self-feedback operator: [attenuation step, phase] -> output.

    The chip feeds (out[n-1] + out[n-2]) >> (9 - fb) back into the operator's phase. That recurrence
    cannot be vectorised over time, so it is run once per (fb, waveform) for every attenuation step,
    over one cycle sampled _TBL times, until it settles; notes then read it like a waveform table.
    """
    key = (fb, ws)
    if key not in _FB_TABLES:
        amp = (10.0 ** (-_FB_LEVELS / 20.0))[:, None]
        beta = _FM_DEPTH / (2 ** (9 - fb))
        wave = _WAVES[ws].astype(np.float64)
        o1 = np.zeros((len(amp), 1)); o2 = np.zeros_like(o1)
        out = np.zeros((len(amp), _TBL))
        two_pi = 2.0 * np.pi
        for cyc in range(4):
            for k in range(_TBL):
                ph = k * two_pi / _TBL + beta * (o1 + o2)
                idx = (np.floor(ph * (_TBL / two_pi)).astype(np.int64)) % _TBL
                o = amp * wave[idx]
                o2, o1 = o1, o
                if cyc == 3:
                    out[:, k] = o[:, 0]
        _FB_TABLES[key] = out.astype(np.float32)
    return _FB_TABLES[key]


_FB_SEQ_CACHE = {}
_FB_CHAOS_GAIN = 1.0     # loop gain above which feedback turns noisy and must be run sample by sample


def _feedback_seq(fb: int, ws: int, att_db: np.ndarray, step: float) -> np.ndarray:
    """Run a self-feedback operator sample by sample (phase step in 1/1024 cycles per sample).

    Needed where the loop gain is high: drum patches use a full-level modulator with feedback 5..7,
    which the chip turns into noise (hi-hats, snares). Integer phase/output as in the chip.
    """
    amp = (4084.0 * 10.0 ** (-att_db / 20.0)).tolist()
    w = _WAVES[ws].tolist()
    shift = 9 - fb
    o1 = o2 = 0
    ph = 0.0
    out = [0] * len(amp)
    for k, a in enumerate(amp):
        o = int(a * w[(int(ph) + ((o1 + o2) >> shift)) & 1023])
        out[k] = o
        o2 = o1; o1 = o
        ph += step
    return np.array(out, dtype=np.float32) * np.float32(1.0 / 4084.0)


def _freq_block(f: float):
    """F-number and block AIL would program for frequency f (F-number kept in its top octave half)."""
    base = f * (1 << 20) / OPL_RATE
    block = int(np.clip(np.floor(np.log2(max(base, 1e-9) / 343.0)), 0, 7))
    fnum = int(min(1023, round(base / (1 << block))))
    return fnum, block


def _rate_speed(r_eff: int) -> float:
    """Envelope speed relative to rate value 1 for an effective rate 4*R + key-scale offset (0..63)."""
    return (2.0 ** ((r_eff >> 2) - 1)) * (4 + (r_eff & 3)) / 4.0


def _envelope_db(n: int, kon: int, ave: int, ad: int, sr_b: int, keycode: int):
    """Attenuation in dB over n samples for one operator keyed on for kon samples, and the sample
    count after which it stays silent (>= 96 dB)."""
    rof = keycode if (ave & 0x10) else keycode >> 2
    ar, dr = ad >> 4, ad & 15
    sl, rr = sr_b >> 4, sr_b & 15
    if ar == 0:                      # attack rate 0: the operator never sounds
        return np.zeros(0, dtype=np.float32), 0

    def slope(r):                    # decay/release dB per second (0 = holds)
        return 0.0 if r == 0 else _MAX_DB * _rate_speed(min(63, 4 * r + rof)) / _DECAY_S_R1

    ra = min(63, 4 * ar + rof)
    t_a = 0.0 if ra >= 60 else _ATTACK_S_R1 / _rate_speed(ra)
    sl_db = 93.0 if sl == 15 else 3.0 * sl
    d_sl, r_sl = slope(dr), slope(rr)

    def key_on(t):
        # Attack: the chip steps attenuation by (att + 1) / 8 per tick, so (att + 1) falls geometrically
        # from 512 units (96 dB) to 1 unit over the attack time.
        # t is ascending: split it at the end of the attack instead of computing both curves everywhere
        k = int(np.searchsorted(t, t_a))
        out = np.empty(len(t), dtype=np.float32)
        if k:
            out[:k] = (512.0 * np.exp(np.float32(-np.log(512.0) / t_a) * t[:k]) - 1.0) * 0.1875
        u = t[k:] - np.float32(t_a)
        if d_sl > 0.0:
            t_d = sl_db / d_sl
            att_d = np.minimum(u * np.float32(d_sl), np.float32(sl_db))
            if not (ave & 0x20) and r_sl > 0.0:
                # EG type 0 (percussive): after reaching the sustain level it keeps falling at the release rate
                att_d += np.maximum(u - np.float32(t_d), 0.0) * np.float32(r_sl)
            out[k:] = att_d
        else:
            out[k:] = 0.0
        return out

    kon_s = np.float32(kon / FS)
    lvl_off = float(key_on(np.array([kon_s], dtype=np.float32))[0])

    def curve(t):                     # release from wherever the key-off found the envelope
        k = int(np.searchsorted(t, kon_s))
        out = np.empty(len(t), dtype=np.float32)
        out[:k] = key_on(t[:k])
        out[k:] = np.float32(lvl_off) + (t[k:] - kon_s) * np.float32(r_sl)
        return np.clip(out, 0.0, _MAX_DB, out=out)

    # Find where it falls silent on a 1 ms grid first, then evaluate per sample only up to there.
    step = FS // 1000
    coarse = curve(np.arange(0, n, step, dtype=np.float32) / np.float32(FS))
    loud = np.nonzero(coarse < _MAX_DB - 0.01)[0]
    end = min(n, (int(loud[-1]) + 2) * step) if len(loud) else 0
    att = curve(np.arange(end, dtype=np.float32) / np.float32(FS))
    loud = np.nonzero(att < _MAX_DB - 0.01)[0]
    end = int(loud[-1]) + 1 if len(loud) else 0
    return att[:end], end


def _ksl_db(ksl_reg: int, fnum: int, block: int) -> float:
    ksl = (_KSL_ROM[fnum >> 6] << 2) - ((8 - block) << 5)
    if ksl <= 0:
        return 0.0
    return (ksl >> _KSL_SHIFT[ksl_reg & 3]) * 0.1875


def _phase_index(n, f_hz, vib, t0):
    """Phase (in table steps) of an operator starting at 0 on key-on, with optional chip vibrato."""
    step = f_hz * _TBL / FS
    if not vib:
        return np.arange(n, dtype=np.float64) * step
    t = (t0 + np.arange(n)) / FS
    tri = 2.0 * np.abs(2.0 * ((t * _TRI_VIB_HZ) % 1.0) - 1.0) - 1.0
    ratio = 2.0 ** (_VIB_CENTS * tri / 1200.0)
    return np.concatenate(([0.0], np.cumsum(step * ratio[:-1])))


def _tremolo_db(n, t0):
    t = (t0 + np.arange(n)) / FS
    return (_TREM_DB * np.abs(2.0 * ((t * _TRI_TREM_HZ) % 1.0) - 1.0)).astype(np.float32)


def _scaled_tl(tl: int, vol127: int) -> int:
    """AIL: output level (63 - TL) scales linearly with the composite channel volume."""
    return 63 - ((63 - tl) * vol127) // 127


def _allocate(events):
    """AIL-style voice allocation over (start, end) sample pairs sorted by start.

    A keyed-off voice is reused first (the one released longest ago); with none free the oldest
    sounding note is stolen. Returns, per note, the sample where its voice is taken (or None).
    """
    voices = []              # [key_off, start, note_index]
    cut = [None] * len(events)
    for i, (s, e) in enumerate(events):
        free = [v for v in voices if v[0] <= s]
        if free:
            v = min(free, key=lambda v: v[0])
        elif len(voices) < VOICES:
            v = None
        else:
            v = min(voices, key=lambda v: v[1])
        if v is not None:
            cut[v[2]] = s
            voices.remove(v)
        voices.append([e, s, i])
    return cut


def _render_note(note, patches, n_max, t0):
    """Render one note (sample-aligned to t0 = its start sample) for at most n_max samples."""
    tick, dur_t, ch, key, vel, prog, eff_vol, bend, modw = note
    is_drum = ch == 9
    p = patches.get((127, key)) if is_drum else patches.get((0, prog))
    if p is None:
        p = patches.get((0, 0))
        if p is None:
            return None
    trans, m_ave, m_ksl, m_ad, m_sr, m_ws, fb_cnt, c_ave, c_ksl, c_ad, c_sr, c_ws = p
    if is_drum:
        midi_note = float(trans if trans > 0 else key)
    else:
        midi_note = key + (trans - 256 if trans >= 128 else trans) + bend
    f0 = 440.0 * 2.0 ** ((midi_note - 69.0) / 12.0)
    fnum, block = _freq_block(f0)
    keycode = (block << 1) | ((fnum >> 9) & 1)

    vol = (_VEL_GRAPH[vel >> 3] * eff_vol)          # 0..127, AIL composite volume
    vol127 = int(round(vol))
    additive = bool(fb_cnt & 1)
    tl_m = m_ksl & 0x3F
    tl_c = _scaled_tl(c_ksl & 0x3F, vol127)
    if additive:
        tl_m = _scaled_tl(tl_m, vol127)
    if tl_c >= 63 and (not additive or tl_m >= 63):
        return None
    if modw >= 64:                       # AIL: mod wheel switches chip vibrato on
        m_ave |= 0x40; c_ave |= 0x40

    kon = int(round(dur_t / XMI_HZ * FS))
    n = kon + int(_TAIL_MAX_S * FS)
    env_c, end_c = _envelope_db(n, kon, c_ave, c_ad, c_sr, keycode)
    env_m, end_m = _envelope_db(n, kon, m_ave, m_ad, m_sr, keycode)
    n_nat = max(end_c, end_m if additive else 0)       # natural length, before the voice is retaken
    n = min(n_max, n_nat)
    if n <= 0:
        return None
    pad = lambda e: np.pad(e[:n_nat], (0, n_nat - min(len(e), n_nat)), constant_values=_MAX_DB)
    env_c, env_m = pad(env_c), pad(env_m)

    att_c = env_c[:n] + np.float32(tl_c * 0.75 + _ksl_db(c_ksl >> 6, fnum, block))
    att_m = env_m + np.float32(tl_m * 0.75 + _ksl_db(m_ksl >> 6, fnum, block))
    if c_ave & 0x80:
        att_c = att_c + _tremolo_db(n, t0)
    if m_ave & 0x80:
        att_m = att_m + _tremolo_db(n_nat, t0)

    f_m = f0 * _MULT[m_ave & 15]
    ph_c = _phase_index(n, f0 * _MULT[c_ave & 15], c_ave & 0x40, t0)
    fb = (fb_cnt >> 1) & 7
    loop_gain = 2.0 * _FM_DEPTH / (2 ** (9 - fb)) * 10.0 ** (-tl_m * 0.75 / 20.0) if fb else 0.0
    if loop_gain >= _FB_CHAOS_GAIN and not (m_ave & 0xC0):
        # Same feedback, pitch and modulator envelope always give the same output: cache it (drums
        # repeat; a hit whose envelope dies before key-off is the same whatever the note length).
        key = (fb, m_ws & 3, round(f_m, 3), hash(att_m.tobytes()))
        mod = _FB_SEQ_CACHE.get(key)
        if mod is None:
            # Sample by sample only while the loop gain stays >= 1; the quieter rest is periodic,
            # so the steady-state table (indexed by the same phase) is exact enough there.
            hot = np.nonzero(att_m <= 20.0 * np.log10(loop_gain / _FB_CHAOS_GAIN) + tl_m * 0.75)[0]
            k = int(hot[-1]) + 1 if len(hot) else 0
            m_idx = _phase_index(n_nat, f_m, 0, t0).astype(np.int64) & (_TBL - 1)
            lvl = np.minimum((att_m / 0.75 + 0.5).astype(np.int64), len(_FB_LEVELS) - 1)
            mod = _feedback_table(fb, m_ws & 3)[lvl, m_idx]
            if k:
                mod[:k] = _feedback_seq(fb, m_ws & 3, att_m[:k], f_m * _TBL / FS)
            _FB_SEQ_CACHE[key] = mod
        mod = mod[:n]
    else:
        att_m = att_m[:n]
        m_idx = _phase_index(n, f_m, m_ave & 0x40, t0).astype(np.int64) & (_TBL - 1)
        if fb:
            lvl = np.minimum((att_m / 0.75 + 0.5).astype(np.int64), len(_FB_LEVELS) - 1)
            mod = _feedback_table(fb, m_ws & 3)[lvl, m_idx]
        else:
            mod = _WAVES[m_ws & 3][m_idx] * (10.0 ** (-att_m / 20.0)).astype(np.float32)
    amp_c = (10.0 ** (-att_c / 20.0)).astype(np.float32)
    if additive:
        out = amp_c * _WAVES[c_ws & 3][ph_c.astype(np.int64) & (_TBL - 1)] + mod
    else:
        c_idx = (ph_c + mod * (_FM_DEPTH * _TBL / (2.0 * np.pi))).astype(np.int64) & (_TBL - 1)
        out = amp_c * _WAVES[c_ws & 3][c_idx]
    return out.astype(np.float32)


def _decimate(buf: np.ndarray) -> np.ndarray:
    """Low-pass (windowed sinc at 10 kHz) and halve the sample rate FS -> SAMPLE_RATE."""
    k = np.arange(-48, 49)
    h = np.sinc(2.0 * 10000.0 / FS * k) * np.blackman(len(k))
    h /= h.sum()
    return np.convolve(buf, h.astype(np.float32), mode='same')[::2]


def render_segment(parsed: dict, patches: dict, t0: int, t1: int, wrap: bool = False) -> np.ndarray:
    """Render the notes starting in ticks [t0, t1) to int16 PCM at SAMPLE_RATE.

    wrap=True treats the segment as a loop: release tails that run past t1 are added onto its start,
    as they would sound when the loop repeats. Otherwise the tails are cut at t1.
    """
    notes = sorted((nt for nt in parsed['notes'] if t0 <= nt[0] < t1), key=lambda x: x[0])
    length = max(1, int(round((t1 - t0) / XMI_HZ * FS)))
    starts = [int(round((nt[0] - t0) / XMI_HZ * FS)) for nt in notes]
    offs = [s + int(round(nt[1] / XMI_HZ * FS)) for s, nt in zip(starts, notes)]
    cuts = _allocate(list(zip(starts, offs)))
    buf = np.zeros(length + int(_TAIL_MAX_S * FS) + 1, dtype=np.float32)
    for nt, s, c in zip(notes, starts, cuts):
        n_max = (c - s) if c is not None else len(buf) - s
        if n_max <= 0:
            continue
        out = _render_note(nt, patches, n_max, s + int(round(t0 / XMI_HZ * FS)))
        if out is None:
            continue
        if c is not None and len(out) >= c - s:
            # The voice is retaken here: the chip would re-attack from this level; fade over 1 ms
            # instead of jumping to silence.
            f = min(len(out), int(0.001 * FS))
            out[len(out) - f:] *= np.linspace(1.0, 0.0, f, dtype=np.float32)
        buf[s:s + len(out)] += out
    seg = buf[:length].copy()
    if wrap:
        tail = buf[length:]
        for k in range(0, len(tail), length):
            part = tail[k:k + length]
            seg[:len(part)] += part
    pcm = _decimate(seg * np.float32(GAIN))
    return (np.clip(pcm, -1.0, 1.0) * 32767.0).astype(np.int16)


# ---- General MIDI route: XMI slice -> standard MIDI file -> FluidSynth -> 44.1 kHz stereo -------------
GM_RATE = 44100
# The user's pick (2026-12-02, music-gm-reverb-choice): light reverb, no chorus, gain 0.4.
FS_ARGS = ('-R', '1', '-C', '0', '-g', '0.4',
           '-o', 'synth.reverb.level=0.25', '-o', 'synth.reverb.room-size=0.2', '-o', 'synth.reverb.damp=0.5')
GM_TAIL_S = 3.0          # rendered past a slice's end: note releases plus the light reverb
_SMF_DIVISION = 60       # ticks per quarter; at 500000 us per quarter this is XMI_HZ (120 ticks/s)
_XMI_CC = range(110, 121)   # XMIDI's own controllers (loops, branches, callbacks): no GM meaning
_RESET_CC = (1, 11, 64, 65, 66, 67)   # what controller 121 (reset all controllers) clears in GM


def xmi_events(data: bytes):
    """XMI -> [(tick, order, midi_bytes)] channel events in absolute ticks, note-offs made explicit.

    XMIDI note-ons carry their duration instead of a note-off; order puts note-offs before
    anything else at the same tick so a re-struck note is not cut by its predecessor's off.
    """
    evnt = _evnt(data)
    out = []
    zero = []   # indexes of note-ons with duration 0
    tick = pos = 0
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
            continue
        if status in (0xF0, 0xF7):
            slen, pos = _read_vlq(evnt, pos)
            pos += slen
            continue
        hi = status & 0xF0
        if hi == 0x90:
            note, vel = evnt[pos], evnt[pos + 1]; pos += 2
            dur, pos = _read_vlq(evnt, pos)
            if vel > 0 and dur > 0:
                out.append((tick, 1, bytes((status, note, vel))))
                out.append((tick + dur, 0, bytes((0x80 | (status & 0x0F), note, 0))))
            elif vel > 0:
                zero.append(len(out))
                out.append((tick, 1, bytes((status, note, vel))))
        elif hi in (0xC0, 0xD0):
            out.append((tick, 1, bytes((status, evnt[pos])))); pos += 1
        elif hi == 0xB0:
            cc, val = evnt[pos], evnt[pos + 1]; pos += 2
            if cc not in _XMI_CC:
                out.append((tick, 1, bytes((status, cc, val))))
        else:   # 0x80, 0xA0, 0xE0
            out.append((tick, 1, bytes((status, evnt[pos], evnt[pos + 1])))); pos += 2
    # Duration-0 notes are real hits (GSEQ 2's crash cymbals, snares and toms). A General MIDI player
    # lets them ring like the user's pick (general_midi_mid on the Microsoft synth): hold each until its
    # key's next strike or off on that channel, at most ZERO_DUR_HOLD ticks.
    if zero:
        keyed = {}
        for tk, _o, m in out:
            if m[0] & 0xE0 == 0x80:   # note on or off
                keyed.setdefault((m[0] & 0x0F, m[1]), []).append(tk)
        for i in zero:
            tk, _o, m = out[i]
            later = [t for t in keyed[(m[0] & 0x0F, m[1])] if t > tk]
            out.append((min([tk + ZERO_DUR_HOLD, *later]), 0, bytes((0x80 | (m[0] & 0x0F), m[1], 0))))
    out.sort(key=lambda e: (e[0], e[1]))
    return out


def _vlq(v: int) -> bytes:
    b = [v & 0x7F]
    v >>= 7
    while v:
        b.append(0x80 | (v & 0x7F))
        v >>= 7
    return bytes(reversed(b))


def slice_smf(events, t0: int, t1: int, tail: int) -> bytes:
    """A format-0 MIDI file of the notes starting in ticks [t0, t1), with their offs, lasting t1 - t0 + tail.

    Each channel's program, controllers and pitch bend as they stand at t0 are set at the start, so
    a slice sounds as it does in the middle of the whole track.
    """
    prog, ccs, bend = {}, {}, {}
    for tk, _o, m in events:
        if tk >= t0:
            break
        hi, ch = m[0] & 0xF0, m[0] & 0x0F
        if hi == 0xC0:
            prog[ch] = m
        elif hi == 0xE0:
            bend[ch] = m
        elif hi == 0xB0:
            if m[1] == 121:
                for c in _RESET_CC:
                    ccs.pop((ch, c), None)
                bend.pop(ch, None)
            elif m[1] < 120:
                ccs[(ch, m[1])] = m
    body = [(0, m) for m in (*ccs.values(), *prog.values(), *bend.values())]
    sounding = set()
    for tk, _o, m in events:
        hi = m[0] & 0xF0
        key = (m[0] & 0x0F, m[1]) if hi in (0x80, 0x90) else None
        if t0 <= tk < t1:
            if hi == 0x90:
                sounding.add(key)
            elif hi == 0x80 and key not in sounding:
                continue   # the off of a note struck before the slice
            body.append((tk - t0, m))
        elif tk >= t1 and hi == 0x80 and key in sounding:
            sounding.discard(key)
            # The slice's own notes are let go when they would end, but no later than the tail: a note
            # held far past the slice end would otherwise be folded onto a loop's start several times.
            body.append((min(tk, t1 + tail // 2) - t0, m))
    body.sort(key=lambda e: e[0])
    trk = bytearray(b'\x00\xff\x51\x03\x07\xa1\x20')   # tempo 500000 us per quarter
    last = 0
    for dt, m in body:
        trk += _vlq(dt - last) + m
        last = dt
    trk += _vlq(max(0, t1 - t0 + tail - last)) + b'\xff\x2f\x00'
    return (b'MThd' + struct.pack('>IHHH', 6, 0, 1, _SMF_DIVISION) +
            b'MTrk' + struct.pack('>I', len(trk)) + bytes(trk))


def find_fluidsynth():
    """The fluidsynth executable: $DS_FLUIDSYNTH, then paths.FLUIDSYNTH (what fetch_fluidsynth.py
    unpacks), then PATH, then on macOS Homebrew's prefixes (a build started outside Terminal often has no
    /opt/homebrew/bin on PATH and fell back to OPL2 silently; checked 2026-12-12). None if there is none.
    Only this system's binary name is looked for: under WSL the shared ROOT/fluidsynth holds the Windows
    fluidsynth.exe, which a Linux build must not pick."""
    import paths
    exe = 'fluidsynth.exe' if os.name == 'nt' else 'fluidsynth'
    cands = [os.environ.get('DS_FLUIDSYNTH'), os.path.join(paths.FLUIDSYNTH, 'bin', exe), shutil.which('fluidsynth')]
    if sys.platform == 'darwin':
        cands += HOMEBREW_FLUIDSYNTH
    return next((c for c in cands if c and os.path.isfile(c)), None)


# Homebrew's fluidsynth on Apple Silicon, then on Intel Macs: tried after PATH (find_fluidsynth).
HOMEBREW_FLUIDSYNTH = ['/opt/homebrew/bin/fluidsynth', '/usr/local/bin/fluidsynth']


def _selftest_find_fluidsynth():
    """find_fluidsynth with a faked platform, PATH and file system: the Homebrew prefixes are tried on
    darwin only, after PATH, and Apple Silicon's before Intel's. Returns a list of failures."""
    from unittest import mock
    import paths
    bad = []
    cases = [   # (platform, which() result, files that exist, expected)
        ('darwin', None, {'/opt/homebrew/bin/fluidsynth', '/usr/local/bin/fluidsynth'}, '/opt/homebrew/bin/fluidsynth'),
        ('darwin', None, {'/usr/local/bin/fluidsynth'}, '/usr/local/bin/fluidsynth'),
        ('darwin', '/x/bin/fluidsynth', {'/x/bin/fluidsynth', '/opt/homebrew/bin/fluidsynth'}, '/x/bin/fluidsynth'),
        ('darwin', None, set(), None),
        ('linux', None, {'/opt/homebrew/bin/fluidsynth', '/usr/local/bin/fluidsynth'}, None),
    ]
    env = {k: v for k, v in os.environ.items() if k != 'DS_FLUIDSYNTH'}
    for plat, which, files, want in cases:
        with mock.patch.object(sys, 'platform', plat), mock.patch.dict(os.environ, env, clear=True), \
                mock.patch.object(paths, 'FLUIDSYNTH', '/nonexistent-fs'), \
                mock.patch.object(shutil, 'which', lambda name, w=which: w), \
                mock.patch.object(os.path, 'isfile', lambda p, f=files: p in f):
            got = find_fluidsynth()
        if got != want:
            bad.append(f'{plat} which={which} files={sorted(files)}: got {got}, want {want}')
    return bad


def selftest():
    bad = _selftest_find_fluidsynth()
    print('music selftest:', 'FAIL ' + '; '.join(bad) if bad else 'ok')
    return 1 if bad else 0


def find_soundfont():
    """The GM instrument set: $DS_SOUNDFONT, then Windows' gm.dls, then GeneralUser GS from
    fetch_fluidsynth.py. None if there is none."""
    import paths
    windir = os.environ.get('SystemRoot') or os.environ.get('WINDIR') or r'C:\Windows'
    cands = [os.environ.get('DS_SOUNDFONT'), os.path.join(windir, 'System32', 'drivers', 'gm.dls'),
             os.path.join(paths.FLUIDSYNTH, 'GeneralUser-GS.sf2')]
    return next((c for c in cands if c and os.path.isfile(c)), None)


def _fluidsynth_render(fs: str, sf: str, smf: bytes, tmp: str, name: str) -> np.ndarray:
    """Render one MIDI file -> (n, 2) float32 at GM_RATE."""
    mid = os.path.join(tmp, name + '.mid')
    wav = os.path.join(tmp, name + '.wav')
    open(mid, 'wb').write(smf)
    r = subprocess.run([fs, '-ni', '-q', '-r', str(GM_RATE), '-T', 'wav', '-O', 's16', '-F', wav, *FS_ARGS, sf, mid],
                       stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
    if r.returncode != 0 or not os.path.isfile(wav):
        raise RuntimeError(f'fluidsynth failed on {name}: {r.stdout.strip()[-400:]}')
    with wave.open(wav, 'rb') as w:
        ch = w.getnchannels()
        a = np.frombuffer(w.readframes(w.getnframes()), dtype='<i2').astype(np.float32) / 32768.0
    return a.reshape(-1, ch) if ch == 2 else np.repeat(a[:, None], 2, axis=1)


def render_segment_gm(fs: str, sf: str, events, t0: int, t1: int, wrap: bool, tmp: str, name: str) -> np.ndarray:
    """Render ticks [t0, t1) through FluidSynth -> (n, 2) int16 at GM_RATE; wrap as in render_segment."""
    tail = int(GM_TAIL_S * XMI_HZ)
    buf = _fluidsynth_render(fs, sf, slice_smf(events, t0, t1, tail), tmp, name)
    length = max(1, int(round((t1 - t0) / XMI_HZ * GM_RATE)))
    if len(buf) < length:
        buf = np.concatenate([buf, np.zeros((length - len(buf), 2), np.float32)])
    seg = buf[:length].copy()
    if wrap:
        rest = buf[length:]
        for k in range(0, len(rest), length):
            part = rest[k:k + length]
            seg[:len(part)] += part
    return (np.clip(seg, -1.0, 1.0) * 32767.0).astype(np.int16)


def _pcm_to_wav(pcm: np.ndarray, sr: int = SAMPLE_RATE) -> bytes:
    """int16 PCM, mono (n,) or stereo (n, 2) -> 16-bit stereo WAV (mono goes to both channels).

    Must be stereo: GemRB's MusicLoop::Load hard-codes 2 channels for every music stream
    ("GetChannels may report garbage"), so a mono WAV plays at twice its rate, an octave high.
    """
    bio = io.BytesIO()
    with wave.open(bio, 'wb') as w:
        w.setnchannels(2)
        w.setsampwidth(2)
        w.setframerate(sr)
        frames = pcm if pcm.ndim == 2 else np.repeat(pcm[:, None], 2, axis=1)
        w.writeframes(np.ascontiguousarray(frames, dtype='<i2').tobytes())
    return bio.getvalue()


def _write_mus(binm: str, pl_name: str, intro_pcm, loop_pcm, sr: int = SAMPLE_RATE):
    """Write music/<pl_name>.mus and music/<pl_name>/<pl_name>{A,B}.wav."""
    sub = os.path.join(binm, pl_name)
    os.makedirs(sub, exist_ok=True)
    lines = [pl_name]
    if intro_pcm is not None:
        open(os.path.join(sub, f'{pl_name}A.wav'), 'wb').write(_pcm_to_wav(intro_pcm, sr))
        open(os.path.join(sub, f'{pl_name}B.wav'), 'wb').write(_pcm_to_wav(loop_pcm, sr))
        lines += ['2', 'A', 'B   B   @TAG end']
    else:
        open(os.path.join(sub, f'{pl_name}A.wav'), 'wb').write(_pcm_to_wav(loop_pcm, sr))
        lines += ['1', 'A   A   @TAG end']
    open(os.path.join(binm, f'{pl_name.lower()}.mus'), 'w', encoding='ascii', newline='\n').write('\n'.join(lines) + '\n')


def _section_ranges(parsed: dict):
    """Return [(branch_id, intro_ticks_or_None, loop_ticks)] for a parsed track."""
    branches = parsed['branches']
    loops = parsed['loops']
    tot = parsed['total_ticks']
    min_loop = int(XMI_HZ / 4)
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
            intro = (intro_start, ls) if (ls - intro_start) >= 24 else None
            out.append((bid, intro, (ls, max(ls + min_loop, le))))
    else:
        if loops:
            ls, le = max(loops, key=lambda x: x[1] - x[0])
        else:
            ls, le = 0, tot
        intro = (0, ls) if ls >= 24 else None
        out.append((1, intro, (ls, max(ls + min_loop, le))))
    return out


def sound_effects(game_dir: str, bino: str, prefix: str = 'D1S') -> set:
    """RESOURCE.GFF BVOC sound effects -> bino/<prefix><nnn>.WAV; -> the set of BVOC ids written.
    DS1 writes D1S<nnn> (translate/actions.py plays those), the DS2 build D2S<nnn> (build_ds2.extract)."""
    res = gff.GFF(gff.game_file(game_dir, 'RESOURCE.GFF'))
    os.makedirs(bino, exist_ok=True)
    sound_ids = set()
    for sid in sorted(res.types.get('BVOC', {})):
        open(os.path.join(bino, f'{prefix}{sid:03d}.WAV'), 'wb').write(voc.voc_to_wav(res.get('BVOC', sid)))
        sound_ids.add(sid)
    return sound_ids


def build_audio(ds1_data: str, bino: str, binm: str):
    """Convert DS1 BVOC sound effects and GSEQ music -> bino (WAV + songlist.2da) and binm (MUS + WAV).

    Returns (sound_ids, song_idx, region_tracks, region_songs):
      - sound_ids: set of int BVOC ids written as D1S<nnn>.WAV
      - song_idx: {(track_id, section_id): songlist_row}
      - region_tracks: {region_id: track_id}
      - region_songs: {region_id: [day, night, win, battle, lose]}
    """
    res = gff.GFF(gff.game_file(ds1_data, 'RESOURCE.GFF'))
    os.makedirs(bino, exist_ok=True)
    os.makedirs(binm, exist_ok=True)

    # 1. Sound effects: BVOC -> D1S<nnn>.WAV
    sound_ids = sound_effects(ds1_data, bino)

    # 2. Music: GSEQ -> WAV + .MUS + songlist.2da, through FluidSynth's GM set if there is one, else OPL2
    fs, sf = find_fluidsynth(), find_soundfont()
    gm = bool(fs and sf) and os.environ.get('DS_MUSIC', '').lower() != 'opl'
    if gm:
        print(f'  music: General MIDI via {fs} with {sf}')
    else:
        why = 'DS_MUSIC=opl' if fs and sf else f'no {"FluidSynth" if not fs else "GM soundfont"}; run tools/fetch_fluidsynth.py'
        print(f'  music: OPL2 model ({why})')
    patches = None if gm else load_stdpatch(os.path.join(ds1_data, 'STDPATCH.AD'))
    jobs = []   # (tid, bid, pl, intro, loop, source)
    for tid in sorted(res.types.get('GSEQ', {})):
        data = res.get('GSEQ', tid)
        parsed = parse_xmi(data)
        src = xmi_events(data) if gm else parsed
        for bid, intro, loop in _section_ranges(parsed):
            jobs.append((tid, bid, f'DM{tid:02d}_{bid}', intro, loop, src))

    def render(job, tmp=None):
        tid, bid, pl, intro, loop, src = job
        if gm:
            ip = render_segment_gm(fs, sf, src, *intro, False, tmp, pl + 'A') if intro else None
            return ip, render_segment_gm(fs, sf, src, *loop, True, tmp, pl + 'B')
        ip = render_segment(src, patches, *intro) if intro else None
        return ip, render_segment(src, patches, *loop, wrap=True)

    if gm:
        with tempfile.TemporaryDirectory(prefix='dsmusic-') as tmp,                 ThreadPoolExecutor(max_workers=max(1, min(8, (os.cpu_count() or 2)))) as ex:
            pcms = list(ex.map(lambda j: render(j, tmp), jobs))
    else:
        pcms = [render(j) for j in jobs]
    sr = GM_RATE if gm else SAMPLE_RATE
    song_idx = {}
    rows = ['2DA V1.0', '*', '        Name            RESOURCE', '0       no_music        *']
    row_num = 1
    for (tid, bid, pl, _i, _l, _s), (intro_pcm, loop_pcm) in zip(jobs, pcms):
        _write_mus(binm, pl, intro_pcm, loop_pcm, sr)
        song_idx[(tid, bid)] = row_num
        rows.append(f'{row_num:<8}d1_t{tid:02d}_s{bid:<8}{pl.lower()}.mus')
        row_num += 1
        if tid == 17 and bid == 1:
            # DS1 main menu theme (Start.py loads theme.mus)
            _write_mus(binm, 'THEME', intro_pcm, loop_pcm, sr)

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


def main(argv):
    """Render one whole GSEQ track to a WAV for listening: music.py [--opl] <track> [out.wav] [ds1_dir].
    music.py --selftest checks find_fluidsynth's search order (no game data needed).

    Uses FluidSynth's GM set when find_fluidsynth / find_soundfont find one, the OPL2 model otherwise or with --opl.
    """
    import paths
    opl = '--opl' in argv
    argv = [a for a in argv if a != '--opl']
    tid = int(argv[0])
    out = argv[1] if len(argv) > 1 else f'dm{tid:02d}.wav'
    ds1 = argv[2] if len(argv) > 2 else paths.DS1_DATA
    res = gff.GFF(gff.game_file(ds1, 'RESOURCE.GFF'))
    data = res.get('GSEQ', tid)
    parsed = parse_xmi(data)
    fs, sf = find_fluidsynth(), find_soundfont()
    if fs and sf and not opl:
        with tempfile.TemporaryDirectory(prefix='dsmusic-') as tmp:
            pcm = render_segment_gm(fs, sf, xmi_events(data), 0, parsed['total_ticks'], False, tmp, f'dm{tid:02d}')
        sr, how = GM_RATE, f'GM ({os.path.basename(sf)})'
    else:
        pcm = render_segment(parsed, load_stdpatch(os.path.join(ds1, 'STDPATCH.AD')), 0, parsed['total_ticks'])
        sr, how = SAMPLE_RATE, 'OPL2'
    open(out, 'wb').write(_pcm_to_wav(pcm, sr))
    print(f'track {tid} {how}: {len(pcm) / sr:.1f} s, peak {int(np.abs(pcm).max())} -> {out}')


if __name__ == '__main__':
    if sys.argv[1:] == ['--selftest']:
        sys.exit(selftest())
    main(sys.argv[1:])
