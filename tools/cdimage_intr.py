"""Extract INTR*.VOC (Dregoth's region transition lines) from DS2's GOG CD image (game.gog, MODE2/2352, a plain
ISO 9660 data track) and convert them to WAV. A first cut for ds2-region-entry-speech, not yet part of the build.
usage: cdimage_intr.py <game.gog> <out dir> <dsport tools dir>"""
import os, struct, sys

img, out, tools = sys.argv[1:4]
sys.path.insert(0, tools)
from voc import voc_to_wav

SECTOR, DATA = 2352, 24          # MODE2 Form 1: 12 sync + 4 header + 8 subheader, then 2048 data bytes
f = open(img, 'rb')


def read(lba, n):
    buf = b''
    while len(buf) < n:
        f.seek(lba * SECTOR + DATA)
        buf += f.read(2048)
        lba += 1
    return buf[:n]


pvd = read(16, 2048)
assert pvd[1:6] == b'CD001', pvd[:8]
root = pvd[156:190]


def entries(rec):
    lba, size = struct.unpack_from('<I', rec, 2)[0], struct.unpack_from('<I', rec, 10)[0]
    d, i = read(lba, size), 0
    while i < len(d):
        n = d[i]
        if n == 0:
            i = (i // 2048 + 1) * 2048
            continue
        r = d[i:i + n]
        name = r[33:33 + r[32]].decode('ascii', 'replace').split(';')[0]
        if name not in ('\x00', '\x01'):
            yield name, r
        i += n


def walk(rec, path=''):
    for name, r in entries(rec):
        if r[25] & 2:
            yield from walk(r, path + name + '/')
        else:
            yield path + name, r


os.makedirs(out, exist_ok=True)
n = 0
for path, r in walk(root):
    base = path.rsplit('/', 1)[-1].upper()
    if base.startswith('INTR') and base.endswith('.VOC'):
        lba, size = struct.unpack_from('<I', r, 2)[0], struct.unpack_from('<I', r, 10)[0]
        wav = voc_to_wav(read(lba, size))
        open(os.path.join(out, base[:-4].lower() + '.wav'), 'wb').write(wav)
        n += 1
        print(path, size)
print(n, 'files ->', out)
