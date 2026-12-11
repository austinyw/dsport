"""Get FluidSynth and the fallback GM soundfont into paths.FLUIDSYNTH (default ROOT/fluidsynth; in a release the per-user folder's fluidsynth) for the music build.

The build renders DS1's General MIDI score with FluidSynth (tools/music.py). Its instruments are Windows'
own gm.dls where there is one; GeneralUser GS (free, 32 MB) is fetched for machines without it. Neither
is committed or shipped. On Windows this downloads the official FluidSynth release zip; elsewhere
install FluidSynth with the system's package manager (it is then found on PATH).

  fetch_fluidsynth.py [--zip FILE] [--sf2 FILE] [--no-sf2] [--force]

--zip / --sf2 take an already downloaded copy instead of the network (it must match the pinned hash).
"""
import argparse, hashlib, os, shutil, sys, tempfile, urllib.request, zipfile

import paths

FS_URL = 'https://github.com/FluidSynth/fluidsynth/releases/download/v2.6.3/fluidsynth-v2.6.3-win10-x64-cpp11.zip'
FS_SHA256 = '5522023a247de0e7d27c7678733d5abe7a591ef3b5fa400a520b8b50e0ae3791'
SF2_URL = 'https://raw.githubusercontent.com/mrbumpy409/GeneralUser-GS/main/GeneralUser-GS.sf2'
SF2_SHA256 = '9575028c7a1f589f5770fccc8cff2734566af40cd26ed836944e9a5152688cfe'
SF2_NAME = 'GeneralUser-GS.sf2'


def _sha256(p):
    h = hashlib.sha256()
    with open(p, 'rb') as f:
        for b in iter(lambda: f.read(1 << 20), b''):
            h.update(b)
    return h.hexdigest()


def _get(url, local, want, dest):
    """Copy `local` or download `url` to dest, checking its SHA-256."""
    tmp = dest + '.part'
    if local:
        shutil.copyfile(local, tmp)
    else:
        print(f'  downloading {url}')
        with urllib.request.urlopen(url) as r, open(tmp, 'wb') as f:
            shutil.copyfileobj(r, f)
    got = _sha256(tmp)
    if got != want:
        os.remove(tmp)
        raise SystemExit(f'{os.path.basename(dest)}: SHA-256 {got} is not the pinned {want}')
    os.replace(tmp, dest)


def install_command():
    """The package manager command that installs FluidSynth on this (non-Windows) system."""
    if sys.platform == 'darwin':
        return 'brew install fluidsynth'
    for tool, cmd in (('apt-get', 'sudo apt install fluidsynth'), ('dnf', 'sudo dnf install fluidsynth'),
                      ('pacman', 'sudo pacman -S fluidsynth'), ('zypper', 'sudo zypper install fluidsynth')):
        if shutil.which(tool):
            return cmd
    return "your distribution's fluidsynth package"


def main(argv):
    ap = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    ap.add_argument('--zip', help='a downloaded FluidSynth Windows release zip')
    ap.add_argument('--sf2', help='a downloaded GeneralUser-GS.sf2')
    ap.add_argument('--no-sf2', action='store_true', help='skip the fallback soundfont')
    ap.add_argument('--force', action='store_true', help='fetch again even if present')
    a = ap.parse_args(argv)
    root = paths.FLUIDSYNTH
    os.makedirs(root, exist_ok=True)
    exe = os.path.join(root, 'bin', 'fluidsynth.exe')
    if os.name == 'nt' and (a.force or not os.path.isfile(exe)):
        with tempfile.TemporaryDirectory(dir=root) as tmp:
            z = os.path.join(tmp, 'fluidsynth.zip')
            _get(FS_URL, a.zip, FS_SHA256, z)
            with zipfile.ZipFile(z) as zf:
                for info in zf.infolist():
                    parts = info.filename.replace('\\', '/').split('/')
                    if 'bin' not in parts or info.is_dir():
                        continue
                    out = os.path.join(root, 'bin', parts[-1])   # flatten the release's top folder
                    os.makedirs(os.path.dirname(out), exist_ok=True)
                    with zf.open(info) as src, open(out, 'wb') as dst:
                        shutil.copyfileobj(src, dst)
        print(f'  FluidSynth -> {os.path.dirname(exe)}')
    elif os.name != 'nt' and not shutil.which('fluidsynth'):
        print(f'  FluidSynth: not on PATH, so the music uses the OPL2 model; for General MIDI music '
              f'install it ({install_command()}) and build again')
        if not a.sf2:
            a.no_sf2 = True    # the 32 MB soundfont is useless without FluidSynth; the next build fetches it
    sf2 = os.path.join(root, SF2_NAME)
    if not a.no_sf2 and (a.force or not os.path.isfile(sf2)):
        _get(SF2_URL, a.sf2, SF2_SHA256, sf2)
        print(f'  soundfont -> {sf2}')
    import music
    print(f'  music renderer: fluidsynth={music.find_fluidsynth()} soundfont={music.find_soundfont()}')
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
