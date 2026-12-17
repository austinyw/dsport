"""Delete everything in Claude Code's temp folder (%TEMP%\\claude: every session's scratchpad and task output).

Usage: clean_temp.py [--dry-run] [--force]
Nothing else removes these folders, and a worker's test builds can leave gigabytes there. Run it by hand from a plain
PowerShell window when no Claude session or worker is active: it does not tell live sessions from dead ones. It
refuses while a Claude or workers.py process runs, or any process whose command line names the folder; --force skips
that check. --dry-run only counts. Transcripts (~/.claude/projects) are not touched.
"""
import os, stat, sys, tempfile
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import worker_status


def blockers(table, root, me):
    """[(pid, name, why)] of the processes that may be using ROOT."""
    root, out = root.lower().replace('/', '\\'), []
    for pid, p in table.items():
        cmd = p['cmd'].lower().replace('/', '\\')
        if pid == me:
            continue
        if p['name'] in ('claude.exe', 'claude') or 'claude-code\\cli.js' in cmd:
            out.append((pid, p['name'], 'Claude session'))
        elif p['name'].startswith('python') and 'workers.py' in cmd:
            out.append((pid, p['name'], 'workers.py'))
        elif root in cmd:
            out.append((pid, p['name'], 'uses the folder'))
    return out


def is_link(e):
    return e.is_symlink() or e.is_junction()


def clear(d, dry, total):
    """Delete what is in D, adding to TOTAL [files, bytes, errors]. A link or junction is removed, never followed."""
    try:
        with os.scandir(d) as it:
            entries = list(it)
    except OSError as e:
        total[2].append(str(e))
        return
    for e in entries:
        try:
            if is_link(e):
                if not dry:
                    (os.rmdir if os.path.isdir(e.path) or e.is_junction() else os.unlink)(e.path)
            elif e.is_dir(follow_symlinks=False):
                failed = len(total[2])
                clear(e.path, dry, total)
                if not dry and len(total[2]) == failed:
                    os.rmdir(e.path)
            else:
                n = e.stat(follow_symlinks=False).st_size
                if not dry:
                    try:
                        os.unlink(e.path)
                    except PermissionError:     # read-only, as git's object files are
                        os.chmod(e.path, stat.S_IWRITE)
                        os.unlink(e.path)
                total[0] += 1
                total[1] += n
        except OSError as err:
            total[2].append(str(err))


def main(argv):
    bad = [a for a in argv if a not in ('--dry-run', '--force')]
    if bad:
        sys.exit(f'unknown argument {bad[0]}\n{__doc__}')
    dry = '--dry-run' in argv
    root = os.path.realpath(os.path.join(tempfile.gettempdir(), 'claude'))
    if not os.path.isdir(root):
        print(f'{root} does not exist: nothing to clean')
        return
    if not dry and '--force' not in argv:
        table = worker_status.process_table()
        if not table:
            sys.exit('REFUSED: could not list the running processes (--force skips this check)')
        found = blockers(table, root, os.getpid())
        if found:
            sys.exit('REFUSED: still running (close them, or --force to delete anyway):\n' +
                     '\n'.join(f'  {pid} {name}: {why}' for pid, name, why in found))
    print(f'{"counting" if dry else "deleting"} everything in {root} ...', flush=True)
    total = [0, 0, []]
    clear('\\\\?\\' + root if os.name == 'nt' else root, dry, total)     # \\?\: paths over 260 characters
    print(f'{"would free" if dry else "freed"} {total[1] / 2**30:.2f} GB ({total[0]} files)')
    if total[2]:
        print(f'{len(total[2])} could not be {"read" if dry else "deleted"}, first ones:\n  ' +
              '\n  '.join(total[2][:10]))
        sys.exit(1)


if __name__ == '__main__':
    main(sys.argv[1:])
