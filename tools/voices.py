"""Female PC voice sets from Cici Fyre's CC0 "RPG Voice Starter Pack" (https://cicifyre.itch.io/).

The pack's zip stays out of git (EXTRACT/voices/, like other extract/ data); Stage B converts the chosen clips
into the game's sounds/ folder. Credit: female PC voices by Cici Fyre (CC0).

Each of the pack's three voices ("Type 1".."Type 3") becomes a set named female1..female3 (DSCharGenRules
PC_VOICE_SETS). File names follow the demo's male001 scheme: set + the csound.2da letter of the sound slot.
The pack has attack, damaged, healed, jump and spell-name lines only, so the select (f/g/h) and bored (d)
slots stay empty, and the healed and spell lines have no slot.
"""
import array, io, os, struct, sys, wave, zipfile

import paths

ZIP = os.path.join(paths.EXTRACT, 'voices', 'RPG Voice Starter Pack.zip')
SETS = {'female1': 'Type 1', 'female2': 'Type 2', 'female3': 'Type 3'}
# csound.2da letter -> pack clip
SLOTS = {
    'a': 'attack1',    # BATTLE_CRY
    'i': 'attack2',    # SELECT_ACTION1 (the Command slots)
    'j': 'attack3',    # SELECT_ACTION2
    'k': 'jump1',      # SELECT_ACTION3
    'l': 'damaged1',   # DAMAGE
    'e': 'damaged2',   # HURT
    'm': 'damaged3',   # DYING
}


def to_pcm16(data):
    """RIFF WAV bytes (PCM 16 or IEEE float 32) -> 16-bit PCM WAV bytes, which GemRB's WAV reader plays."""
    if data[:4] != b'RIFF' or data[8:12] != b'WAVE':
        raise ValueError('not a RIFF WAVE file')
    pos, fmt, frames = 12, None, None
    while pos + 8 <= len(data):
        cid, size = data[pos:pos + 4], struct.unpack_from('<I', data, pos + 4)[0]
        body = data[pos + 8:pos + 8 + size]
        if cid == b'fmt ':
            fmt = struct.unpack_from('<HHIIHH', body)
        elif cid == b'data':
            frames = body
        pos += 8 + size + (size & 1)
    if fmt is None or frames is None:
        raise ValueError('WAV without fmt or data chunk')
    tag, channels, rate, _, _, bits = fmt
    if tag == 1 and bits == 16:
        samples = array.array('h', frames)
    elif tag == 3 and bits == 32:
        floats = array.array('f', frames[:len(frames) // 4 * 4])
        samples = array.array('h', (int(max(-1.0, min(1.0, v)) * 32767) for v in floats))
    else:
        raise ValueError(f'unsupported WAV format tag {tag} / {bits} bits')
    if sys.byteorder != 'little':
        samples.byteswap()
    out = io.BytesIO()
    with wave.open(out, 'wb') as w:
        w.setnchannels(channels)
        w.setsampwidth(2)
        w.setframerate(rate)
        w.writeframes(samples.tobytes())
    return out.getvalue()


def install(sounds_dir, zip_path=ZIP):
    """Write the female voice sets into sounds_dir; returns the file count (0 and a warning without the zip)."""
    if not os.path.isfile(zip_path):
        print(f'  WARNING: {zip_path} missing: no female PC voices (task pc-voice-female)')
        return 0
    os.makedirs(sounds_dir, exist_ok=True)
    n = 0
    with zipfile.ZipFile(zip_path) as z:
        for name, voice in SETS.items():
            for letter, clip in SLOTS.items():
                data = z.read(f'RPG Voice Starter Pack/{voice}/{clip}.wav')
                with open(os.path.join(sounds_dir, f'{name}{letter}.wav'), 'wb') as f:
                    f.write(to_pcm16(data))
                n += 1
    return n
