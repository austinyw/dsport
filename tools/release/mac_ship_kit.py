"""Make the Mac kit for building our `ship` GemRB on the user's Mac (task mac-gemrb-ship-build).

    python tools/release/mac_ship_kit.py [--ref ship] [--out DIR]

Writes into DIR (default ROOT\\gemrb-build\\mac-ship-build):
    gemrb-ship.tar.gz    `git archive` of the GemRB clone's <ref> (ROOT\\gemrb; the repo has no remote)
    SHIP_COMMIT          the archived commit (hash and subject)
    66c8970f4.patch      upstream Darwin visibility fix when missing from the archived history
    mac_build_gemrb.sh   the build script, with LF line endings
Copy DIR to the Mac and run `bash mac_build_gemrb.sh` there; it writes mac_build.log and prints the
GemRB.app path for `install.py --gemrb`. A test tool for that Mac only: never shipped to players.
"""
import argparse
import os
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import paths  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
CLONE = os.path.join(paths.ROOT, 'gemrb')
SCRIPT = 'mac_build_gemrb.sh'


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    ap.add_argument('--ref', default='ship')
    ap.add_argument('--out', default=os.path.join(paths.ROOT, 'gemrb-build', 'mac-ship-build'))
    a = ap.parse_args(argv)
    commit = subprocess.run(['git', '-C', CLONE, 'log', '-1', '--format=%H %s', a.ref], check=True,
                            capture_output=True, text=True, encoding='utf-8').stdout.strip()
    a.out = os.path.abspath(a.out)
    os.makedirs(a.out, exist_ok=True)
    sha = commit.split()[0]
    fix = '66c8970f4'
    ancestor = subprocess.run(['git', '-C', CLONE, 'merge-base', '--is-ancestor', fix, sha])
    patch = os.path.join(a.out, fix + '.patch')
    if ancestor.returncode == 1:
        data = subprocess.check_output(['git', '-C', CLONE, 'show', '--format=', fix])
        with open(patch, 'wb') as f:
            f.write(data)
    else:
        ancestor.check_returncode()
        if os.path.isfile(patch):
            os.remove(patch)
    tarball = os.path.join(a.out, 'gemrb-ship.tar.gz')
    subprocess.run(['git', '-C', CLONE, 'archive', '--format=tar.gz', '--prefix=gemrb-ship/',
                    '-o', tarball, sha], check=True)
    with open(os.path.join(a.out, 'SHIP_COMMIT'), 'w', encoding='utf-8', newline='\n') as f:
        f.write(f'{a.ref} {commit}\n')
        if ancestor.returncode == 1:
            f.write(f'{fix}.patch\n')
    with open(os.path.join(HERE, SCRIPT), 'rb') as f:
        body = f.read().replace(b'\r\n', b'\n')
    with open(os.path.join(a.out, SCRIPT), 'wb') as f:
        f.write(body)
    print(f'{a.ref} = {commit}')
    print(f'kit: {a.out} ({os.path.getsize(tarball) // 1024} KiB tarball)')
    print(f'on the Mac, in the copied folder:  bash {SCRIPT}')
    return 0


if __name__ == '__main__':
    sys.exit(main())
