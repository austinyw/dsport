"""Remove this checkout's build output (OUT, default build/) and its work/ folder, and print the space freed.

Usage: clean_build.py [--dry-run] [--main]
Meant for a worktree that is done (run it from the worktree, before `git worktree remove`). In the main checkout
it refuses unless --main is given: the main build takes ~70 s and ~3 GB to make again.
"""
import os, shutil, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import paths


def size(d):
    n = 0
    for root, _, files in os.walk(d):
        for f in files:
            try:
                n += os.path.getsize(os.path.join(root, f))
            except OSError:
                pass
    return n


def main(argv):
    dry = '--dry-run' in argv
    if not paths.IS_WORKTREE and '--main' not in argv:
        sys.exit(f'{paths.CHECKOUT} is the main checkout: pass --main to clean it anyway')
    total = 0
    for d in (paths.OUT, paths.WORK):
        if not os.path.isdir(d):
            continue
        n = size(d)
        total += n
        print(f'{"would remove" if dry else "removing"} {d} ({n / 2**20:.0f} MB)')
        if not dry:
            shutil.rmtree(d)
    print(f'{"would free" if dry else "freed"} {total / 2**20:.0f} MB')


if __name__ == '__main__':
    main(sys.argv[1:])
