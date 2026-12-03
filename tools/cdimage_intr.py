"""Extract INTR*.VOC (Dregoth's region transition lines) from DS2's CD image (GOG game.gog / Steam game.bin, MODE2/2352,
a plain ISO 9660 data track) and convert them to intr<n>.wav, the sounds the translated REQUEST 39 plays
(tools/translate/actions.py; mapping in .okf/engine/area-transition-screens.md). Not yet called by the build: the DS2
Stage A will (ds2-build-intr-speech).
usage: cdimage_intr.py <game.gog | game.bin | DS2 folder> <out dir>
A folder (GOG game folder, Steam games\\Dark Sun 2 or GAME\\RAVAGER, the Steam series root) is searched for the
image with gamedirs.py."""
import os, struct, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from voc import voc_to_wav
import gamedirs

SECTOR, DATA = 2352, 24          # MODE2 Form 1: 12 sync + 4 header + 8 subheader, then 2048 data bytes


def _files(f):
    """(path, data) of every file on the image's ISO 9660 track."""
    def read(lba, n):
        buf = b''
        while len(buf) < n:
            f.seek(lba * SECTOR + DATA)
            buf += f.read(2048)
            lba += 1
        return buf[:n]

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

    pvd = read(16, 2048)
    assert pvd[1:6] == b'CD001', pvd[:8]
    for path, r in walk(pvd[156:190]):
        yield path, lambda r=r: read(struct.unpack_from('<I', r, 2)[0], struct.unpack_from('<I', r, 10)[0])


def find_image(path):
    """The CD image: path itself when a file, else game.gog / game.bin found from the DS2 folder path."""
    if os.path.isfile(path):
        return path
    data = gamedirs.data_dir('ds2', path)
    img = data and gamedirs.cd_image(data)
    if not img:
        raise FileNotFoundError(f'{path}: no DS2 CD image ({" / ".join(gamedirs.CD_IMAGES)})')
    return img


def extract_intr(img, out):
    """Write intr<n>.wav for every INTR<n>.VOC on the image (a file or a DS2 folder); returns the ids written."""
    img = find_image(img)
    os.makedirs(out, exist_ok=True)
    ids = []
    with open(img, 'rb') as f:
        for path, data in _files(f):
            base = path.rsplit('/', 1)[-1].upper()
            if base.startswith('INTR') and base.endswith('.VOC') and base[4:-4].isdigit():
                open(os.path.join(out, base[:-4].lower() + '.wav'), 'wb').write(voc_to_wav(data()))
                ids.append(int(base[4:-4]))
    return sorted(ids)


if __name__ == '__main__':
    ids = extract_intr(*sys.argv[1:3])
    print(len(ids), 'lines', ids, '->', sys.argv[2])
