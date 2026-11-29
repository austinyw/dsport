"""One session = one task = one git worktree. Sessions call this themselves; the user never runs git.

Run from the MAIN checkout (dsport/) with .venv/Scripts/python.exe (under WSL, append < /dev/null):
  session.py start [--task SLUG | --new SLUG]  claim a task and create its worktree; prints WORKTREE and VENV paths.
                     No option: resume an orphaned worktree (idle > 2 h, its session stopped), else claim the first
                     ready task (okf_tasks order) that no session holds and whose `touches` overlap no held task.
                     --task: that task (refused if held or overlapping); --new: a task the session will write itself.
  session.py finish SLUG    merge task/SLUG into main (index.md conflicts regenerated), remove the worktree + branch,
                            release the claim. Leave the worktree and stop any background process holding it as its
                            working directory first: Windows cannot delete a folder held open as a cwd.
  session.py drop SLUG [--force]   give a claim up without merging (--force if the branch has unmerged commits).
  session.py status         claims, their worktrees and idle time (also safe under WSL Linux python3).
Claims live in <main>/.git/dsport-claims.json: shared by every worktree, never committed.
Worktrees default to <main>/.claude/worktrees/<slug> (compatible with Claude Code's worktree tooling); set
DS_WORKTREES to place new worktrees elsewhere (e.g. .worktrees).
"""
import json, os, re, shutil, subprocess, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import paths
import okf_tasks

GITDIR = os.path.join(paths.MAIN, '.git')
CLAIMS = os.path.join(GITDIR, 'dsport-claims.json')
LOCK = os.path.join(GITDIR, 'dsport-claims.lock')
WT_ROOT = os.path.abspath(os.environ.get('DS_WORKTREES') or os.path.join(paths.MAIN, '.claude', 'worktrees'))
ORPHAN_H = 2.0
SKIP_DIRS = {'build', 'work', '__pycache__', '.git', '.venv'}


def git(*args, cwd=paths.MAIN, check=True):
    r = subprocess.run(['git', *args], cwd=cwd, capture_output=True, text=True)
    if check and r.returncode:
        sys.exit(f'git {" ".join(args)} failed:\n{r.stdout}{r.stderr}')
    return r


class Lock:
    def __enter__(self):
        for _ in range(100):
            try:
                os.close(os.open(LOCK, os.O_CREAT | os.O_EXCL | os.O_WRONLY)); return self
            except FileExistsError:
                if time.time() - os.path.getmtime(LOCK) > 120:       # left by a killed call
                    os.remove(LOCK)
                time.sleep(0.2)
        sys.exit(f'claims lock busy: {LOCK}')

    def __exit__(self, *a):
        os.remove(LOCK)


def load():
    claims = json.load(open(CLAIMS, encoding='utf-8')) if os.path.exists(CLAIMS) else {}
    return {s: c for s, c in claims.items() if os.path.isdir(paths.local_path(c['worktree']))}   # worktree gone: claim gone


def save(claims):
    with open(CLAIMS, 'w', encoding='utf-8', newline='\n') as f:
        json.dump(claims, f, indent=1)


def last_activity(c):
    """Newest mtime of the worktree's own files (sources, SESSION.md, harness run, GemRB.log), its git index, or
    the claim/adoption time."""
    wt, t = paths.local_path(c['worktree']), c.get('adopted', c['started'])
    name = os.path.basename(wt)
    for p in (os.path.join(GITDIR, 'worktrees', name, 'index'), os.path.join(wt, 'build', 'harness', 'current'),
              os.path.join(wt, 'build', 'ds1', 'GemRB.log'), os.path.join(wt, 'build', 'build_last.txt')):
        if os.path.exists(p):
            t = max(t, os.path.getmtime(p))
    for root, dirs, files in os.walk(wt):
        dirs[:] = [d for d in dirs if d not in SKIP_DIRS]
        for f in files:
            try:
                t = max(t, os.path.getmtime(os.path.join(root, f)))
            except OSError:
                pass
    return t


def clash(a, b):
    norm = lambda x: x.split(' ')[0].split('*')[0].rstrip('/')
    return any((x == y or x.startswith(y + '/') or y.startswith(x + '/'))
               for x in map(norm, a) for y in map(norm, b))


def held_touches(claims):
    return [p for c in claims.values() for p in c['touches']]


def need_main():
    if os.name == 'posix' and ('WSL_DISTRO_NAME' in os.environ or os.path.exists('/proc/sys/fs/binfmt_misc/WSLInterop')):
        sys.exit('on WSL, run mutating session.py commands with Windows Python so git worktrees and claims keep '
                 'Windows paths:\n  .venv/Scripts/python.exe tools/session.py ... < /dev/null')
    if paths.IS_WORKTREE:
        sys.exit(f'run session.py from the main checkout ({paths.MAIN}); this is a worktree')


def set_in_progress(wt, slug):
    p = os.path.join(wt, '.okf', 'tasks', slug + '.md')
    if os.path.exists(p):
        b = open(p, encoding='utf-8').read()
        with open(p, 'w', encoding='utf-8', newline='\n') as f:
            f.write(re.sub(r'(?m)^task_state: \S+', 'task_state: in-progress', b, count=1))


def start(args):
    need_main()
    with Lock():
        claims = load()
        now = time.time()
        if '--task' not in args and '--new' not in args:
            orphans = sorted((now - last_activity(c), s) for s, c in claims.items())
            orphans = [(age, s) for age, s in orphans if age > ORPHAN_H * 3600]
            if orphans:
                age, slug = orphans[-1]
                claims[slug]['adopted'] = now; save(claims)
                print(f'RESUME {slug} (idle {age / 3600:.1f} h): continue from its SESSION.md')
                print(f'WORKTREE {claims[slug]["worktree"]}')
                print(f'VENV {paths.VENV}')
                return
        tasks = okf_tasks.load()
        if '--new' in args:
            slug = args[args.index('--new') + 1]
            if slug in tasks or slug in claims:
                sys.exit(f'{slug} exists already: use --task')
            touches = []
        else:
            used = held_touches(claims)
            if '--task' in args:
                slug = args[args.index('--task') + 1]
                t = tasks.get(slug) or sys.exit(f'no task {slug}')
                if slug in claims:
                    sys.exit(f'{slug} is held by {claims[slug]["worktree"]}')
                if clash(t['touches'], used):
                    sys.exit(f'{slug} touches files a held task touches: {", ".join(sorted(claims))}')
            else:
                free = [t for t in okf_tasks.ready(tasks) if t['slug'] not in claims and not clash(t['touches'], used)]
                if not free:
                    sys.exit('no free ready task (all held or overlapping): ' + ', '.join(sorted(claims)))
                t = free[0]; slug = t['slug']
            touches = t['touches']
        wt = os.path.join(WT_ROOT, slug)
        if os.path.exists(wt):
            sys.exit(f'{wt} exists but is not claimed: inspect it, then `git worktree remove` it')
        git('worktree', 'add', '-q', '-b', 'task/' + slug, wt, 'HEAD')
        set_in_progress(wt, slug)
        claims[slug] = {'worktree': wt, 'branch': 'task/' + slug, 'touches': touches, 'started': now}
        save(claims)
    print(f'CLAIMED {slug}' + (f': {tasks[slug]["title"]}' if slug in tasks else ' (new task: write its file)'))
    print(f'WORKTREE {wt}')
    print(f'VENV {paths.VENV}')


def remove_worktree(c):
    wt = c['worktree']
    out = os.path.join(wt, 'build')
    if os.path.isdir(out):
        shutil.rmtree(out, ignore_errors=True)
    shutil.rmtree(os.path.join(wt, 'work'), ignore_errors=True)
    r = git('worktree', 'remove', '--force', wt, check=False)
    if r.returncode:
        sys.exit(f'could not remove {wt} (leave the worktree and stop any background process holding it as its '
                 f'working directory):\n{r.stderr}')


def finish(args):
    need_main()
    slug = args[0]
    with Lock():
        claims = load()
        c = claims.get(slug) or sys.exit(f'no claim {slug}')
        dirty = git('status', '--porcelain', '--untracked-files=no', cwd=c['worktree']).stdout.strip()
        if dirty:
            sys.exit(f'{slug}: uncommitted changes in the worktree:\n{dirty}')
        if not git('log', '--oneline', 'HEAD..' + c['branch']).stdout.strip():
            sys.exit(f'{slug}: {c["branch"]} has no commits beyond main (nothing to merge; use drop)')
        # the board is generated: a stale copy in main must not block the merge (it is regenerated below)
        git('restore', '--source=HEAD', '--worktree', '--', '.okf/tasks/index.md', check=False)
        r = git('merge', '--no-ff', '--no-edit', c['branch'], check=False)
        if r.returncode:
            bad = [f for f in git('diff', '--name-only', '--diff-filter=U').stdout.split() if f]
            if not bad:
                sys.exit(f'{slug}: merge refused (nothing merged): main has uncommitted changes in files the branch '
                         f'changes. Ask the user to commit or drop them, then finish again.\n{r.stdout}{r.stderr}')
            if bad and all(f == '.okf/tasks/index.md' for f in bad):
                subprocess.run([sys.executable, os.path.join(paths.HERE, 'okf_tasks.py')], cwd=paths.MAIN,
                               capture_output=True)
                git('add', '.okf/tasks/index.md')
                git('commit', '--no-edit', '-q')
            else:
                git('merge', '--abort', check=False)
                sys.exit(f'{slug}: merge conflict in {", ".join(bad) or "?"}: aborted. In the worktree run '
                         f'`git merge main`, resolve, retest, commit, then finish again.\n{r.stdout}{r.stderr}')
        # the board in main: regenerate so it reflects the merged task states
        subprocess.run([sys.executable, os.path.join(paths.HERE, 'okf_tasks.py')], cwd=paths.MAIN, capture_output=True)
        if git('status', '--porcelain', '--', '.okf/tasks/index.md').stdout.strip():
            git('commit', '-q', '-m', f'task board after merging {slug}', '--', '.okf/tasks/index.md')
        remove_worktree(c)
        git('branch', '-d', c['branch'], check=False)
        del claims[slug]; save(claims)
    print(f'MERGED {slug} into main; worktree and branch removed')


def drop(args):
    need_main()
    slug = args[0]
    with Lock():
        claims = load()
        c = claims.get(slug) or sys.exit(f'no claim {slug}')
        if git('log', '--oneline', 'HEAD..' + c['branch']).stdout.strip() and '--force' not in args:
            sys.exit(f'{slug}: {c["branch"]} has unmerged commits; pass --force to throw them away')
        remove_worktree(c)
        git('branch', '-D', c['branch'], check=False)
        del claims[slug]; save(claims)
    print(f'DROPPED {slug}')


def status(args):
    claims = load()
    now = time.time()
    for s, c in sorted(claims.items()):
        age = (now - last_activity(c)) / 3600
        print(f'{s}: {c["worktree"]}  idle {age:.1f} h{"  (orphan: next start resumes it)" if age > ORPHAN_H else ""}')
    print(f'{len(claims)} claim(s)')


if __name__ == '__main__':
    cmd, rest = (sys.argv[1], sys.argv[2:]) if len(sys.argv) > 1 else ('status', [])
    {'start': start, 'finish': finish, 'drop': drop, 'status': status}.get(cmd, lambda a: sys.exit(__doc__))(rest)
