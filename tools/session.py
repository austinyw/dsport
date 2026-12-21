"""One session = one task = one git worktree. Sessions call this themselves; the user never runs git.

Run from the MAIN checkout (dsport/) with .venv/Scripts/python.exe (under WSL, append < /dev/null):
  session.py start [--task SLUG | --new SLUG] [--agent claude|gemini|codex] [--worker] [--dry-run]
                     claim a task and create its worktree; prints WORKTREE and VENV paths, BUILD (whether the
                     task's touches need a game build and runs: buildstamp.touched_inputs) and BASELINE (main's
                     last harness.py --all, see mainbuild.py), then up to four READ FIRST pages (kb.read_first:
                     the task's `reads:`, then concept, GemRB bundle and pitfalls matches). Main's Stage A output of a
                     game is copied in on its first build or stale check (ensure_seeded), so that build is b.
                     No option: resume a parked worktree (session.py park), else a suspended one the user answered,
                     else an orphaned one (its worker's process is gone, see worker_run.py; any other
                     session: idle > 2 h), else claim the first
                     ready task (okf_tasks order) that no session holds. Sharing `touches` with a held task does not
                     block a claim (claims-allow-overlap): start prints `SHARED <path> with <slug>`, the picker takes
                     a non-sharing task before a sharing one of the same priority, and gate merges main first. Only
                     EXCLUSIVE paths (regenerated files) and any path of a needs-quiet task still refuse a claim.
                     Suspended: a claim whose worktree committed task_state: needs-user and sat idle 15 min keeps its
                     worktree and slug but releases its `touches`. Set task_state: open in the worktree's task file to
                     answer it; the resume waits until no held task blocks it, then merges main into the branch first.
                     --task: that task (refused if held or blocked; resumes a parked, suspended or interrupted
                     worker's claim, and an unanswered one only in an interactive session); --new: a task the session will write itself.
                     Tasks tagged `claude-only` / `gemini-only` / `codex-only` go only to that harness: --agent names the caller,
                     else it is detected (CLAUDECODE env = Claude Code; ANTIGRAVITY_AGENT env or launched from WSL =
                     Antigravity, CODEX_THREAD_ID = Codex). Tasks tagged `needs-quiet` are never taken by an
                     unattended worker (--worker, or CLAUDE_HEADLESS_WORKER=1 as workers.py sets).
                     --dry-run prints what start would do and changes nothing.
                     An unattended worker's start (dry run too) passes over a task that fails its preflight
                     (worker_preflight.py: task fields, `reads:` pages, worktree and branch) and names the reasons.
  session.py preflight [SLUG]   print what that check finds for every ready task (or one); exit 1 if anything.
  session.py gate [SLUG] [--build] [--missing] [--no-merge]   IN THE WORKTREE, before finish: merge main into
                     the branch first (tracked changes must be committed; a conflict is aborted and printed as
                     RECONCILE FIRST, exit 3: resolve it with `git merge main`, commit, gate again; a conflict in
                     .okf/tasks/index.md is regenerated, never named, and alone merges), then run
                     `harness.py --gate SLUG [--ds2]` for every game finish will want a receipt for (a scenario file: its own game; any other build
                     input, test or run tool: every game, so a tools/ change gates DS1 and DS2). A missing or stale
                     game build is built first with --build, else its build command is printed (exit 2).
                     A fail of a scenario main changed with a Stage A input after a seeded Stage A
                     (buildstamp.seed_gap) rebuilds that game's Stage A (ab) once and gates it again.
                     --missing (workers.py runs it after a worker's `done`): build, gate and prove only what
                     finish's check still lacks on the committed HEAD; nothing to do ends in seconds.
  session.py finish SLUG [--no-build] [--force "REASON"]   merge task/SLUG into main (index.md conflicts
                            regenerated), but only past the suite gate (tools/receipt.py: a branch changing a build
                            input, test or run tool needs a matching passing `harness.py --gate SLUG [--ds2]` receipt
                            per touched game — tests/smoke.json, verify: scenarios, and any scenario added or edited —
                            and a task `verify:` or `verify_none:`; --force is the user's alone, logged in
                            work/force.log), and only when the branch's task file is in a finish state (done,
                            needs-user, rejected, later, open, proposed; never in-progress: REFUSED task-state, not
                            overridden by --force), remove the worktree + branch, release the claim, then, only when the merge changed a build input,
                            a scenario or the harness (mainbuild.request_reason), queue a rebuild of main's game and return
                            (tools/mainbuild.py: one detached rebuilder builds main's latest sources into build/.next,
                            Stage A+B when tools/ changed, else B, log build/build_last.txt, and swaps the game in;
                            concurrent finishes coalesce into one more build). Leave the worktree and stop any
                            background process holding it as its working directory first: Windows cannot delete a
                            folder held open as a cwd.
  session.py drop SLUG [--force]   give a claim up without merging (--force if the branch has unmerged commits).
  session.py park SLUG      a worker stopped by work/workers.stop: commit the worktree's uncommitted work as a signed
                            WIP commit, mark the claim parked (held, never offered to others; finish refuses it). The
                            next plain start, or start --task SLUG, resumes a parked claim first, with no idle wait.
  session.py rebuild [--wait]   queue a rebuild of main's game, as finish does (--wait: build in this process).
  session.py --selftest     check the finish task-state gate (task_state_problem) on sample task files.
  session.py worktrees      every worktree with its size (largest first), claim and idle time, to pick one to drop.
                            start refuses a new claim (nothing changed, the sizes printed) when the drive cannot hold
                            another worktree (diskspace.py); a resume is not checked.
  session.py status         claims, their worktrees and idle time, and main's rebuild state (Windows)
                            (also safe under WSL Linux python3).
Claims live in <main>/.git/dsport-claims.json: shared by every worktree, never committed.
Worktrees default to <main>/.claude/worktrees/<slug> (compatible with Claude Code's worktree tooling); set
DS_WORKTREES to place new worktrees elsewhere (e.g. .worktrees).
"""
import json, os, re, shutil, subprocess, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import diskspace
import paths
import stageseed
import okf_tasks
import worker_preflight
import worker_run

GITDIR = os.path.join(paths.MAIN, '.git')
CLAIMS = os.path.join(GITDIR, 'dsport-claims.json')
LOCK = os.path.join(GITDIR, 'dsport-claims.lock')
WT_ROOT = os.path.abspath(os.environ.get('DS_WORKTREES') or os.path.join(paths.MAIN, '.claude', 'worktrees'))
ORPHAN_H = 2.0
SUSPEND_H = 0.25        # a needs-user worktree idle this long is suspended (its session may still be finishing)
GONE = 'its worker is gone'
SKIP_DIRS = {'build', 'work', '__pycache__', '.git', '.venv'}


def git(*args, cwd=paths.MAIN, check=True, wsl=False):
    cmd = ['wsl.exe', 'git', *args] if (wsl and os.name == 'nt') else ['git', *args]
    r = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True)
    if check and r.returncode:
        prefix = 'wsl.exe git' if (wsl and os.name == 'nt') else 'git'
        sys.exit(f'{prefix} {" ".join(args)} failed:\n{r.stdout}{r.stderr}')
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


def load(prune_missing=True):
    claims = json.load(open(CLAIMS, encoding='utf-8')) if os.path.exists(CLAIMS) else {}
    if not prune_missing:
        return claims
    now = time.time()
    return {
        s: c for s, c in claims.items()
        if os.path.isdir(paths.local_path(c['worktree']))
        or (c.get('creating') and now - c['started'] < 120)
    }


def save(claims):
    with open(CLAIMS, 'w', encoding='utf-8', newline='\n') as f:
        json.dump(claims, f, indent=1)


def _norm(p):
    return os.path.normcase(os.path.normpath(paths.local_path(p)))


def _is_wsl():
    return os.name == 'posix' and ('WSL_DISTRO_NAME' in os.environ or os.path.exists('/proc/sys/fs/binfmt_misc/WSLInterop'))


def _launched_from_wsl():
    """True on WSL Linux Python or when Windows Python was invoked from WSL (e.g. Antigravity)."""
    if _is_wsl():
        return True
    if os.name != 'nt':
        return False
    if 'ANTIGRAVITY_AGENT' in os.environ:
        return True
    try:
        procs = worker_run.processes()
        pid = os.getpid()
        for _ in range(12):
            if pid not in procs:
                break
            ppid, name = procs[pid]
            if name in ('wsl.exe', 'wslhost.exe'):
                return True
            if ppid == pid:
                break
            pid = ppid
    except Exception:
        pass
    return False


def registered_worktrees():
    """Normalized local paths of worktrees currently registered with git."""
    if _is_wsl():
        # Linux git treats Windows D:/... gitdir paths as relative; inspect .git/worktrees/*/gitdir directly.
        out = set()
        wt_dir = os.path.join(GITDIR, 'worktrees')
        if os.path.isdir(wt_dir):
            for name in os.listdir(wt_dir):
                gd = os.path.join(wt_dir, name, 'gitdir')
                if os.path.isfile(gd):
                    wt = os.path.dirname(paths.local_path(open(gd, encoding='utf-8').read().strip()))
                    if os.path.isfile(os.path.join(wt, '.git')):
                        out.add(_norm(wt))
        return out
    r = git('worktree', 'list', '--porcelain', check=False)
    if r.returncode:
        return set()
    return {_norm(line[9:].strip()) for line in r.stdout.splitlines() if line.startswith('worktree ')}


def branch_exists(branch):
    return git('rev-parse', '--verify', '--quiet', 'refs/heads/' + branch, check=False).returncode == 0


def is_merged_branch(branch):
    """True if branch does not exist or its tip was merged into HEAD via a merge commit (--no-ff)."""
    r = git('rev-parse', '--verify', '--quiet', 'refs/heads/' + branch, check=False)
    if r.returncode:
        return True
    tip = r.stdout.strip()
    has_parent = git('rev-parse', '--verify', '--quiet', tip + '~1', check=False).returncode == 0
    rev_range = f'{tip}~1..HEAD' if has_parent else 'HEAD'
    merges = git('log', '--merges', '--format=%P', rev_range, check=False).stdout.splitlines()
    return any(tip in line.split()[1:] for line in merges)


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


def wt_state(c, slug):
    """task_state in the claim's worktree copy of its task file, or None (no file, no state)."""
    p = os.path.join(paths.local_path(c['worktree']), '.okf', 'tasks', slug + '.md')
    try:
        with open(p, encoding='utf-8') as f:
            m = re.search(r'(?m)^task_state:[ \t]*([^\r\n]*)', f.read())
    except OSError:
        return None
    return okf_tasks._scalar(m.group(1)) if m else None


def waits_on_user(c, slug):
    """The claim's worktree copy of its task says task_state: needs-user (workers.py's verifier sent it back
    twice): not an orphan to resume, the user decides."""
    return wt_state(c, slug) == 'needs-user'


def answered_unmarked(c, slug):
    """The user answered (task_state: open) before any start saved the suspended mark: the last other state committed
    on the branch is needs-user. Commits up to the last resume (`reconciled`) do not count: that question is closed.
    workers.py's own `open` commits (a failed gate, a refused finish, a verifier fail) are no answer: after one, only an
    uncommitted edit of the task file or a later commit of it counts (gate-fail-not-answer, 2026-12-20)."""
    if wt_state(c, slug) != 'open':
        return False
    wt, rel = paths.local_path(c['worktree']), f'.okf/tasks/{slug}.md'
    skip = ['^' + git('rev-parse', 'HEAD').stdout.strip()] + (['^' + c['reconciled']] if c.get('reconciled') else [])
    machine = re.compile(rf'docs\(tasks\): {re.escape(slug)}: (?:(?:gate failed|finish refused) \(\d+\)|verifier fail \d+), '
                         r'task_state open$')
    user = git('diff', '--quiet', 'HEAD', '--', rel, cwd=wt, check=False).returncode != 0    # uncommitted edit
    touched = set(git('log', '--format=%H', 'HEAD', *skip, '--', rel, cwd=wt, check=False).stdout.split())
    log = git('log', '--format=%H %s', 'HEAD', *skip, cwd=wt, check=False).stdout.splitlines()
    for rev, _, subject in (line.partition(' ') for line in log):
        m = re.search(r'(?m)^task_state:[ \t]*([^\r\n]*)', git('show', f'{rev}:{rel}', cwd=wt, check=False).stdout)
        state = okf_tasks._scalar(m.group(1)) if m else None
        if state != 'open':
            return state == 'needs-user' and user
        user = user or (rev in touched and not machine.match(subject))
    return False


def mark_suspended(claims, now):
    """Mark `suspended` every claim that stopped for the user: needs-user in its worktree, nothing uncommitted and
    idle > SUSPEND_H; or already answered (no idle wait). The mark stays until resume(), so an answered claim is
    still reconciled. Returns new slugs."""
    new = []
    for s, c in claims.items():
        if not c.get('suspended') and not c.get('creating') and answered_unmarked(c, s):
            c['suspended'] = now
            new.append(s)
            continue
        if (c.get('suspended') or c.get('creating') or not waits_on_user(c, s)
                or now - last_activity(c) <= SUSPEND_H * 3600):
            continue
        # no optional locks: a plain status rewrites the index, which last_activity reads as work in the worktree
        r = git('--no-optional-locks', 'status', '--porcelain', '--untracked-files=no',
                cwd=paths.local_path(c['worktree']), check=False)
        if not r.returncode and not r.stdout.strip():
            c['suspended'] = now
            new.append(s)
    return new


def answered(c, slug):
    """A suspended claim the user handed back (task_state: open in its worktree): resumable without an idle wait."""
    return bool(c.get('suspended')) and wt_state(c, slug) == 'open'


def released(c, slug):
    """A suspended claim reserves no files until it is resumed. Any other state (in-progress, done) means somebody
    works in the worktree again: its files count as held."""
    return bool(c.get('suspended')) and wt_state(c, slug) in ('needs-user', 'open')


def conflicts(claims, touches, skip=None):
    """{held task: [shared paths]} for every claim but SKIP that holds files in TOUCHES."""
    both = {s: okf_tasks.touches_overlap(touches, c['touches']) for s, c in sorted(claims.items())
            if s != skip and not released(c, s)}
    return {s: shared for s, shared in both.items() if shared}


# claims-allow-overlap (user, 2026-12-18): sharing a touched file with a held task no longer refuses a claim. Most
# edits to one file touch different lines; a conflict costs a merge and one gate (gate merges main first), while a
# refusal kept a ready task waiting for the holder's whole run, and touches were guesses that never prevented the
# conflicts anyway (58 conflict lines in summary.log with file claims in place). These paths still refuse: files
# tools/gen_ids.py regenerates whole, where a merged pair of regenerations is neither task's output.
EXCLUSIVE = ('gemrb/override/action.ids', 'gemrb/override/trigger.ids', 'gemrb/override/object.ids',
             'gemrb/override/svtriobj.ids')


def _exclusive(path):
    return any(path == e or path.startswith(e + '/') or e.startswith(path + '/') for e in EXCLUSIVE)


def blocking(found, tasks, slug=None):
    """The part of conflicts() FOUND that refuses a claim of SLUG: EXCLUSIVE paths, and every shared path when SLUG or
    the holder is tagged needs-quiet (it wants the machine and its files to itself)."""
    quiet = lambda s: QUIET_TAG in tasks.get(s, {}).get('tags', ())
    out = {s: shared if quiet(slug) or quiet(s) else [p for p in shared if _exclusive(p)] for s, shared in found.items()}
    return {s: shared for s, shared in out.items() if shared}


def print_shared(found):
    """SHARED lines for a claim that shares files with held tasks: finish may meet a conflict there."""
    for s, shared in found.items():
        for p in shared:
            print(f'SHARED {p} with {s}')


def blockers(claims, slug):
    """What still refuses suspended claim SLUG its files back (blocking conflicts): it waits while there are any."""
    return blocking(conflicts(claims, claims[slug]['touches'], slug), okf_tasks.load(), slug)


def describe(found):
    """conflicts() as text: `task-a (tools/x.py, tools/y.py); task-b (tests/z.json)`."""
    return '; '.join(f'{s} ({", ".join(shared)})' for s, shared in found.items())


# claim-conflict-metrics: claim overlap events for tools/conflict_report.py, one line each in the main checkout's
# work/worker-logs/claims.log: `<date> <time> <KIND> <slug> <other> <path,path>`. BLOCKED: a ready task refused for
# files HOLDER holds (seen by every start, dry runs too: workers poll with them; the same line at most once per
# BLOCKED_EVERY_MIN, so the report adds up the gaps between sightings). SHARED: a claim made sharing files with a
# holder. GATE-MERGED / GATE-CONFLICT: the gate merged a moved main into the branch (other = `main`, paths = the
# conflicting files or `-`).
CLAIMS_LOG = os.path.join(paths.MAIN, 'work', 'worker-logs', 'claims.log')
BLOCKED_EVERY_MIN = 5


def log_claim_event(kind, slug, found, now=None):
    """Append one claims.log line per holder in FOUND ({holder: [paths]}); never fails the caller."""
    now = now or time.time()
    lines = [f'{kind} {slug} {other} {",".join(p) or "-"}' for other, p in found.items()]
    try:
        os.makedirs(os.path.dirname(CLAIMS_LOG), exist_ok=True)
        recent = set()
        if kind == 'BLOCKED' and os.path.exists(CLAIMS_LOG):
            with open(CLAIMS_LOG, 'rb') as f:
                f.seek(max(0, os.path.getsize(CLAIMS_LOG) - 32768))
                for old in f.read().decode('utf-8', 'replace').splitlines():
                    try:
                        at = time.mktime(time.strptime(old[:19], '%Y-%m-%d %H:%M:%S'))
                    except ValueError:
                        continue
                    if now - at < BLOCKED_EVERY_MIN * 60:
                        recent.add(old[20:])
        stamp = time.strftime('%Y-%m-%d %H:%M:%S', time.localtime(now))
        with open(CLAIMS_LOG, 'a', encoding='utf-8') as f:
            f.writelines(f'{stamp} {x}\n' for x in lines if x not in recent)
    except OSError:
        pass


def need_main():
    if _is_wsl():
        sys.exit('on WSL, run mutating session.py commands with Windows Python so git worktrees and claims keep '
                 'Windows paths:\n  .venv/Scripts/python.exe tools/session.py ... < /dev/null')
    if paths.IS_WORKTREE:
        sys.exit(f'run session.py from the main checkout ({paths.MAIN}); this is a worktree')


def agent(opts):
    """Identify the caller. An explicit selection wins over inherited environment markers."""
    if opts.get('--agent'):
        return opts['--agent']
    if os.environ.get('CLAUDECODE'):
        return 'claude'
    if os.environ.get('CODEX_THREAD_ID'):
        return 'codex'
    if 'ANTIGRAVITY_AGENT' in os.environ or _launched_from_wsl():
        return 'gemini'
    return None


MAX_BLOCKED = 10            # blocked ready tasks `start` lists when no task is free
QUIET_TAG = 'needs-quiet'  # the task needs a machine with no other GemRB running (timing, calibration)


def is_worker(opts):
    """An unattended workers.py session (--worker, or CLAUDE_HEADLESS_WORKER=1 that workers.py sets): it never
    takes a `needs-quiet` task, since other workers run GemRB beside it."""
    return '--worker' in opts or os.environ.get('CLAUDE_HEADLESS_WORKER') == '1'


def parse(args, flags=(), values=(), choices=None, positional=0):
    """Options of a subcommand: an unknown option, -h/--help or a missing value prints the usage and exits 2."""
    opts, pos, i = {}, [], 0
    while i < len(args):
        a = args[i]
        if a in flags:
            opts[a] = True
        elif a in values and i + 1 < len(args) and not args[i + 1].startswith('-'):
            opts[a] = args[i + 1]; i += 1
            if choices and a in choices and opts[a] not in choices[a]:
                usage(f'{a} must be one of {", ".join(choices[a])}')
        elif not a.startswith('-') and len(pos) < positional:
            pos.append(a)
        else:
            usage(None if a in ('-h', '--help') else f'unexpected or incomplete argument: {a}')
        i += 1
    if len(pos) < positional:
        usage('missing task slug')
    return opts, pos


def usage(err=None):
    print(__doc__, file=sys.stderr)
    if err:
        print(f'error: {err}', file=sys.stderr)
    sys.exit(2)


def set_in_progress(wt, slug):
    p = os.path.join(wt, '.okf', 'tasks', slug + '.md')
    if os.path.exists(p):
        b = open(p, encoding='utf-8').read()
        with open(p, 'w', encoding='utf-8', newline='\n') as f:
            f.write(re.sub(r'(?m)^task_state: \S+', 'task_state: in-progress', b, count=1))


class LowDisk(Exception):
    """start: the drive cannot hold another worktree (the task's slug, what is free and needed)."""


def start(args):
    try:
        _start(args)
    except LowDisk as e:                            # nothing claimed; sized here, after the claims lock is released
        diskspace.refuse(f'a worktree for {e.args[0]}', e.args[1])


def _start(args):
    opts, _ = parse(args, flags=('--dry-run', '--worker'), values=('--task', '--new', '--agent'),
                    choices={'--agent': ('claude', 'gemini', 'codex')})
    if '--task' in opts and '--new' in opts:
        usage('--task and --new exclude each other')
    dry = '--dry-run' in opts
    me = agent(opts)
    worker = is_worker(opts)
    if not dry:                                     # a dry run changes nothing: fine from a worktree too
        need_main()
    with Lock():
        claims = load()
        now = time.time()
        reg = registered_worktrees()
        tasks = okf_tasks.load()
        quiet = lambda slug: worker and QUIET_TAG in tasks.get(slug, {}).get('tags', ())
        mine = lambda slug: (me is None or tasks.get(slug, {}).get('harness') in (None, me)) and not quiet(slug)
        live = lambda s, c: _norm(c['worktree']) in reg and mine(s) and not waits_on_user(c, s)


        def fit(slug):
            """An unattended worker's preflight, for a claim or a resume: False (and why, on stderr) if it fails."""
            return not (worker and preflight_problems(slug, claims, reg, say=True))
        if mark_suspended(claims, now) and not dry:
            save(claims)
        named = claims.get(opts.get('--task'))
        if named and _norm(named['worktree']) in reg and not fit(opts['--task']):
            sys.exit(f'{opts["--task"]} fails the worker preflight')
        if named and named.get('suspended') and _norm(named['worktree']) in reg and mine(opts['--task']):
            slug = opts['--task']
            if waits_on_user(named, slug) and worker:
                sys.exit(f'{slug} waits for the user (needs-user in {named["worktree"]})')
            if released(named, slug):
                if blockers(claims, slug):
                    sys.exit(f'{slug} is suspended and held tasks now use its files: '
                             f'{describe(blockers(claims, slug))}; resume it when they finish')
                if dry:
                    print(f'WOULD RESUME {slug} (suspended; agent {me or "unknown"})'); return
                return resume(claims, slug, now, 'suspended')
        if named and named.get('parked') and not named.get('suspended') and live(opts['--task'], named):
            slug = opts['--task']
            if dry:
                print(f'WOULD RESUME {slug} (parked; agent {me or "unknown"})'); return
            return resume(claims, slug, now, 'parked')
        if (named and live(opts['--task'], named) and not released(named, opts['--task'])
                and not (named.get('suspended') and blockers(claims, opts['--task'])) and worker_run.interrupted(named)):
            slug = opts['--task']
            if dry:
                print(f'WOULD RESUME {slug} ({GONE}; agent {me or "unknown"})'); return
            return resume(claims, slug, now, GONE)
        if '--task' not in opts and '--new' not in opts:
            parked = sorted((c['parked'], s) for s, c in claims.items()
                            if c.get('parked') and not c.get('suspended') and live(s, c) and fit(s))
            if parked:                              # parked on a stop request: resume at once, oldest first
                slug = parked[0][1]
                if dry:
                    print(f'WOULD RESUME {slug} (parked; agent {me or "unknown"})'); return
                return resume(claims, slug, now, 'parked')
            back = sorted((c['suspended'], s) for s, c in claims.items()
                          if answered(c, s) and live(s, c) and not blockers(claims, s) and fit(s))
            if back:                                # the user answered: resume at once, oldest first
                slug = back[0][1]
                if dry:
                    print(f'WOULD RESUME {slug} (suspended, answered; agent {me or "unknown"})'); return
                return resume(claims, slug, now, 'suspended, answered')
            orphans = sorted((worker_run.interrupted(c), now - last_activity(c), s) for s, c in claims.items()
                             if live(s, c) and not released(c, s)
                             and not (c.get('suspended') and blockers(claims, s)))
            orphans = [o for o in orphans if (o[0] or o[1] > ORPHAN_H * 3600) and fit(o[2])]
            if orphans:                             # a gone worker's claim first, then the longest idle
                quick, age, slug = orphans[-1]
                why = GONE if quick else f'idle {age / 3600:.1f} h'
                if dry:
                    print(f'WOULD RESUME {slug} ({why}; agent {me or "unknown"})'); return
                return resume(claims, slug, now, why)
        if '--new' in opts:
            slug = opts['--new']
            if slug in tasks or slug in claims:
                sys.exit(f'{slug} exists already: use --task')
            touches, shared = [], {}
        else:
            if '--task' in opts:
                slug = opts['--task']
                t = tasks.get(slug) or sys.exit(f'no task {slug}')
                if quiet(slug):
                    sys.exit(f'{slug} is tagged {QUIET_TAG} (no other GemRB may run): an unattended worker never '
                             'takes it; run it from an interactive session')
                if not mine(slug):
                    sys.exit(f'{slug} is tagged {t["harness"]}-only; this session is {me} (--agent overrides detection)')
                if slug in claims:
                    sys.exit(f'{slug} is held by {claims[slug]["worktree"]}')
                shared = conflicts(claims, t['touches'])
                found = blocking(shared, tasks, slug)
                if found:
                    log_claim_event('BLOCKED', slug, found)
                    sys.exit(f'{slug} touches files held by: {describe(found)}')
                if not fit(slug):
                    sys.exit(f'{slug} fails the worker preflight')
            else:
                todo = [(t, conflicts(claims, t['touches'])) for t in okf_tasks.ready(tasks)
                        if t['slug'] not in claims and mine(t['slug'])]
                todo = [(t, both, blocking(both, tasks, t['slug'])) for t, both in todo]
                for t, _, found in todo:
                    if found:
                        log_claim_event('BLOCKED', t['slug'], found)
                # a task sharing no file first among the same priority: workers spread out when they can
                free = sorted((t for t, both, found in todo if not found),
                              key=lambda t: (t['prio'], bool(conflicts(claims, t['touches']))))
                if not free:
                    todo = [x for x in todo if x[2]]
                    more = f'\n  and {len(todo) - MAX_BLOCKED} more' if len(todo) > MAX_BLOCKED else ''
                    sys.exit(f'no free ready task for agent {me or "unknown"} (all held, blocked or for the other '
                             'harness' + (f', or {QUIET_TAG} for a worker' if worker else '') + '); held: '
                             + (', '.join(sorted(claims)) or 'none')
                             + ''.join(f'\n  {t["slug"]} blocked by: {describe(found)}'
                                       for t, _, found in todo[:MAX_BLOCKED]) + more)
                while not fit((t := prefer_no_build(free))['slug']):
                    free.remove(t)
                    if not free:
                        sys.exit('no free ready task: each one fails the worker preflight (session.py preflight)')
                slug = t['slug']
                shared = conflicts(claims, t['touches'])
            touches = t['touches']
        needs = [(WT_ROOT, diskspace.WORKTREE)]
        if short := diskspace.shortage(needs):
            raise LowDisk(slug, short)
        if dry:
            print(f'WOULD CLAIM {slug} (agent {me or "unknown"})')
            print_shared(shared)
            print_read_first(slug); return
        wt = os.path.join(WT_ROOT, slug)
        if os.path.isdir(wt) and _norm(wt) not in reg and not os.listdir(wt):
            try:
                os.rmdir(wt)
            except OSError:
                pass
        if os.path.exists(wt):
            sys.exit(f'{wt} exists but is not claimed: inspect it, then remove it '
                     f'(if empty, a shell or a background task started in it may still hold it as cwd)')
        claims[slug] = {
            'worktree': wt,
            'branch': 'task/' + slug,
            'touches': touches,
            'started': now,
            'creating': True,
        }
        worker_run.take(claims[slug], os.environ.get(worker_run.ENV))
        save(claims)

    r = git('worktree', 'add', '-q', '-b', 'task/' + slug, wt, 'HEAD', check=False)
    if r.returncode:
        with Lock():
            claims = load(prune_missing=False)
            claims.pop(slug, None)
            save(claims)
        sys.exit(f'git worktree add failed:\n{r.stdout}{r.stderr}')

    set_in_progress(wt, slug)
    with Lock():
        claims = load(prune_missing=False)
        if slug in claims:
            claims[slug].pop('creating', None)
            save(claims)
    print(f'CLAIMED {slug}' + (f': {tasks[slug]["title"]}' if slug in tasks else ' (new task: write its file)'))
    print_shared(shared)
    log_claim_event('SHARED', slug, shared)
    print(f'WORKTREE {wt}')
    print(f'VENV {paths.VENV}')
    print_build_need(touches, slug in tasks)
    print_read_first(slug)
    print_task_brief(wt, slug)
    print('SEED on first build: build_game.py / build_ds2.py b (or the first harness.py / session.py gate check) '
          "copies main's Stage A of that game into work/<game>/src, so the first build is b (~1-1.5 min)")


def preflight_problems(slug, claims, reg, say=False):
    """What worker_preflight finds for SLUG, as a resume when a session holds it. SAY: name it on stderr."""
    if slug in claims:
        found = worker_preflight.resume_problems(slug, claims[slug], git)
    else:
        wt = os.path.join(WT_ROOT, slug)
        found = worker_preflight.claim_problems(slug, wt, _norm(wt) in reg, git)
    if found and say:
        print(f'PREFLIGHT {slug} refused: {"; ".join(found)}', file=sys.stderr)
    if say and slug not in claims and not found:
        notes = worker_preflight.claim_notes(slug, git)
        if notes:
            print(f'PREFLIGHT {slug} note: {"; ".join(notes)}', file=sys.stderr)
    return found


def preflight(args):
    _, pos = parse(args, positional=1 if args else 0)
    claims, reg, tasks = load(), registered_worktrees(), okf_tasks.load()
    if pos and pos[0] not in tasks:
        sys.exit(f'no task {pos[0]}')
    slugs = pos or [t['slug'] for t in okf_tasks.ready(tasks) if t['slug'] not in claims]
    bad = [s for s in slugs if preflight_problems(s, claims, reg, say=True)]
    print(f'preflight: {len(slugs)} task(s) checked, {len(bad)} refused')
    sys.exit(1 if bad else 0)


def build_slots_held(bs=None):
    """(held, total) Stage A slots: the local pool (buildslots.busy, DS_POOL_SLOTS) plus every lane of each remote
    host in the build pool (`pool` first/last in tools/remote_hosts.json) that is not marked down; None when local
    slots are off here (prefer-no-build-remote-slots, 2026-12-19: only the 3 local slots were counted, so workers
    turned to no-build tasks while the Mac's and the Linux box's lanes sat free). BS: buildslots (a fake in tests)."""
    if bs is None:
        import buildslots as bs
    held = bs.busy()
    if held is None:
        return None
    total = bs.SLOTS
    for name, h, _ in bs.remote_hosts():
        if not bs.remote_down(name):
            total += h['lanes']
            held += bs.remote_held(name, h['lanes'])
    return held, total


def prefer_no_build(free, slots=None):
    """The task start claims from the ready free tasks (best first): free[0], unless every Stage A slot, local and
    remote (build_slots_held), is held and free[0] is P3 or lower; then the first task whose `touches` need no build,
    so the worker works at once instead of queueing behind the held slots (start-prefer-no-build-when-slots-busy).
    A task with no touches counts as needing a build. SLOTS: build_slots_held() (tests pass their own)."""
    first = free[0]
    if len(free) < 2 or first['prio'] <= 2:
        return first
    held = build_slots_held() if slots is None else slots
    if held is None or held[0] < held[1]:
        return first
    import buildstamp
    modules = buildstamp.build_modules()
    if first['touches'] and not buildstamp.touched_inputs(first['touches'], modules):
        return first
    for t in free[1:]:
        if t['touches'] and not buildstamp.touched_inputs(t['touches'], modules):
            print(f'PREFERRED {t["slug"]} (P{t["prio"]}, needs no build) over {first["slug"]} (P{first["prio"]}): '
                  f'all {held[1]} Stage A slots (local and remote) are held')
            return t
    return first


def print_build_need(touches, known):
    """BUILD and BASELINE lines (scoped-baseline): whether the task's `touches` need a game build and runs at all,
    and main's last `harness.py --all` result, which stands in for the session's own run before its first change."""
    import buildstamp
    if not known:
        print('BUILD unknown (new task): build and run only if the touches you write include build inputs, '
              'scenarios or GemRB-run tools (buildstamp.touched_inputs)')
    elif not touches:
        print('BUILD needed (the task lists no touches, so nothing rules it out)')
    else:
        hits = buildstamp.touched_inputs(touches)
        print(f'BUILD needed (touches {", ".join(hits)})' if hits else
              'BUILD not needed: no touched path is a build input, scenario or GemRB-run tool; '
              'skip the build and the suite unless the work turns out to need them (then add the path to touches)')
    if os.name == 'nt':
        import mainbuild
        print(f'BASELINE {mainbuild.describe_baseline()}')
        if mainbuild.ds2_present():
            print(f'BASELINE DS2 {mainbuild.describe_baseline(paths.DS2)}')


def print_read_first(slug):
    """Up to four READ FIRST lines (start-read-first): the task's `reads:` pages, then kb.py matches from both OKF
    bundles and pitfalls.md. Agents open what start prints and rarely search on their own. Never fails start."""
    try:
        import kb
        for line in kb.read_first(slug):
            print(line)
    except Exception as e:
        print(f'READ FIRST unavailable ({type(e).__name__}: {e}): run tools/kb.py --for-task {slug}')


def print_task_brief(wt, slug):
    """The claimed task's actionable sections (kb.task_brief), so the worker needn't read its task file whole.
    Never fails start."""
    rel = f'.okf/tasks/{slug}.md'
    try:
        import kb
        for line in kb.task_brief(os.path.join(wt, rel), rel):
            print(line)
    except Exception as e:
        print(f'TASK brief unavailable ({type(e).__name__}: {e}): read {rel}')


_build_cmd = stageseed.build_cmd


def _build_exit_why(game, rc):
    """The gate's line for a failed build: its exit code, and what a code with no Python error above it means."""
    why = f'GATE {game}: build exited {rc}'
    if rc == diskspace.REFUSED:    # gate-disk-refusal-message: diskspace.refuse, not a kill
        why += ': refused: not enough disk space (see the free/needed line above)'
    elif rc == 1:    # taskkill /F and Popen.kill (TerminateProcess(h, 1)) end a process with 1 and no output
        why += ('; no Python error above it means the build was killed from outside (taskkill /F or Popen.kill; '
                'gate-build-silent-exit: another session took this gate for its own)')
    elif rc in (0xFFFFFFFF, -1):   # Stop-Process (Process.Kill: TerminateProcess(h, -1)), measured 2026-12-19
        why += ': killed from outside (Stop-Process)'
    elif rc in (0xC000013A, -1073741510):
        why += ': interrupted (Ctrl+C or the console closed)'
    elif rc & 0xC0000000 == 0xC0000000:
        why += f' (0x{rc & 0xFFFFFFFF:08X}: a native crash or the system ended it)'
    return why


def _build_failed(game, rc):
    """The gate's `failed:` entry for a build: names a disk refusal, so summary.log's tail says disk, not killed."""
    return f'{game} build' + (' (refused: no disk space)' if rc == diskspace.REFUSED else '')


def remove_worktree(c):
    """Unregister and remove a worktree. Returns True if the folder is gone, False if a leftover folder remains."""
    wt = c['worktree']
    if os.path.isdir(wt):
        for sub in ('build', 'work'):
            p = os.path.join(wt, sub)
            if os.path.isdir(p):
                shutil.rmtree(p, ignore_errors=True)
    git('worktree', 'prune', check=False)
    if _norm(wt) in registered_worktrees():
        r = git('worktree', 'remove', '--force', wt, check=False)
        if r.returncode:
            still_reg = _norm(wt) in registered_worktrees()
            not_wt = 'is not a working tree' in (r.stderr or '').lower()
            if still_reg and not not_wt:
                sys.exit(f'could not remove {wt} (leave the worktree and stop any background task started in it — '
                         f'a background task started in the worktree is still running):\n{r.stderr}')
    if os.path.exists(wt):
        shutil.rmtree(wt, ignore_errors=True)
    if os.path.exists(wt):
        print(f'WARNING: worktree unregistered, but folder left on disk: {wt}\n'
              f'  Likely cause: a shell or a background task started in the worktree is still running.\n'
              f'  Stop it and delete the empty folder once nothing holds it open.', file=sys.stderr)
        return False
    return True


def _refused_lines(problems):
    """Machine-readable REFUSED lines for workers.py (verifier-gate-refusal-retry)."""
    lines = []
    for p in problems:
        m = re.match(r'^(\w+): no suite receipt ', p)
        if m:
            lines.append(f'REFUSED receipt-missing {m.group(1)}')
            continue
        m = re.match(r'^(\w+): gate receipt is missing scenario\(s\):', p)
        if m:
            lines.append(f'REFUSED receipt-missing {m.group(1)}')
            continue
        m = re.match(r'^(\w+): the suite receipt of .+ is stale ', p)
        if m:
            lines.append(f'REFUSED receipt-stale {m.group(1)}')
            continue
        m = re.match(r'^(\w+): failing in gate receipt: ([^\(]+)', p)
        if m:
            for sc in m.group(2).split(','):
                sc = sc.strip()
                if sc:
                    lines.append(f'REFUSED gate-failed {m.group(1)} {sc}')
            continue
        m = re.match(r'^new scenario (\S+)', p)
        if m:
            lines.append(f'REFUSED prove-missing {m.group(1).rstrip(":")}')
            continue
        m = re.match(r'^(?:verify: (\S+)|task (\S+) has no `verify:)', p)
        if m:
            lines.append(f'REFUSED verify-missing {m.group(1) or m.group(2)}')
            continue
        lines.append(f'REFUSED other {p[:120]}')
    return lines


def gate_plan(base='main', rev='HEAD', cwd=None, slug=''):
    """worker-gate-every-game: the games finish will want a gate receipt for (receipt.touched_games over
    base...rev: a file proven to reach one game asks for that game, any other in-scope path for every game main builds).
    The task's `output_neutral:` modules are left out (gate-output-neutral)."""
    import mainbuild
    import receipt
    games = [lay.name for lay in mainbuild.games()]
    cwd = cwd or paths.CHECKOUT
    neutral = receipt.neutral_paths(rev, slug, cwd)[0]
    return receipt.touched_games(base, rev, games, cwd=cwd, neutral=neutral)


def merge_main_for_gate(slug, cwd=None):
    """claims-allow-overlap: before a gate, merge main into the branch, so the gate runs once on what finish will merge
    (tasks may share files now, so main often moved under them). Tracked changes must be committed first; a conflict
    is aborted and the gate stops (exit 3) with RECONCILE FIRST for the session to resolve, then gate again."""
    cwd = cwd or paths.CHECKOUT
    if not git('merge-base', '--is-ancestor', 'main', 'HEAD', cwd=cwd, check=False).returncode:
        return
    if git('status', '--porcelain', '--untracked-files=no', cwd=cwd).stdout.strip():
        sys.exit(f'GATE {slug}: uncommitted changes to tracked files: commit them first (gate merges main into the '
                 'branch before it runs; --no-merge skips that)')
    note, bad = reconcile(cwd, slug, 'main', why='before its gate', wip=False)
    print(f'GATE {slug}: {note}', flush=True)
    log_claim_event('GATE-CONFLICT' if bad else 'GATE-MERGED', slug, {'main': list(bad)})
    if bad:
        print(f'RECONCILE FIRST: in the worktree run `git merge main`, resolve {", ".join(bad)}, commit, '
              f'then run the gate again', flush=True)
        sys.exit(3)


# a gate's build runs Stage B with the case check (casecheck.py, case-sensitive-stage-b-check): a tool reading a file
# by another case than the one on disk fails the gate, not a player's Linux install; about +20 s per Stage B
GATE_BUILD_ENV = dict(os.environ, DS_CASE_CHECK='1', DS_DIALOG_CACHE='off')   # a gate takes no reused dialogs


def gate(args):
    """session.py gate [SLUG] [--build]: run `harness.py --gate SLUG [--ds2]` for every game the branch touches
    (gate_plan), in this checkout. A game whose build is missing or stale is built first with --build
    (buildstamp.stale's stage), else the exact build command is printed and nothing runs (exit 2).
    --missing (worker-automated-gate; workers.py's own gate, implies --build): run only what finish's check still
    lacks on the committed HEAD: the games without a good receipt, then the proofs of the branch's new scenarios."""
    import buildstamp
    opts, pos = parse(args, flags=('--build', '--missing', '--no-merge'),
                      positional=1 if any(not a.startswith('-') for a in args) else 0)
    slug = pos[0] if pos else ''
    if not slug:
        br = git('rev-parse', '--abbrev-ref', 'HEAD', cwd=paths.CHECKOUT).stdout.strip()
        slug = br[len('task/'):] if br.startswith('task/') else ''
    if not slug:
        usage('no slug given and the branch is not task/<slug>')
    if not opts.get('--no-merge'):
        head = git('rev-parse', 'HEAD', cwd=paths.CHECKOUT).stdout.strip()
        merge_main_for_gate(slug)
        if git('rev-parse', 'HEAD', cwd=paths.CHECKOUT).stdout.strip() != head:
            # the merge may have changed tools/ under this process (buildstamp is already imported, receipt is not
            # yet: 2026-12-18 AttributeError scope_rules), so run the gate again on the merged code
            sys.stdout.flush()
            sys.exit(subprocess.run([sys.executable, os.path.abspath(__file__), 'gate', slug, *(a for a in args if a != slug),
                                     '--no-merge']).returncode)
    games = gate_plan(slug=slug)
    if not games:
        print(f'GATE {slug}: no game needs a receipt (no build input, test or run tool changed, '
              'or only the task\'s output_neutral modules)')
        finish_precheck(slug)               # a bad output_neutral declaration shows here, not at finish
        return
    missing, proofs = opts.get('--missing'), []
    if missing:
        if git('status', '--porcelain', '--untracked-files=no', cwd=paths.CHECKOUT).stdout.strip():
            sys.exit(f'GATE {slug}: uncommitted changes to tracked files: commit them, finish merges the commit only')
        problems = finish_problems(slug)[0]
        bad = unrunnable(problems, games)
        if bad:
            sys.exit(f'GATE {slug}: nothing run, these need an edit, not a run:\n  ' + '\n  '.join(bad))
        games = [g for g in games if any(p.startswith(g + ': ') for p in problems)]
        proofs = missing_proofs(problems)
    gated = list(games)
    games += sorted({scenario_game(n) for n in proofs} - set(games))      # built for their proofs only
    print(f'GATE {slug}: receipts needed for {", ".join(gated) or "no game"}'
          + (f'; proofs: {", ".join(proofs)}' if proofs else ''), flush=True)
    # gate-build-silent-exit: another session took a slugless `session.py gate --build` for its own and
    # taskkill'ed it (exit 1, nothing printed). The pid and worktree name this gate in its log and process list.
    print(f'GATE {slug}: pid {os.getpid()} in {paths.CHECKOUT}', flush=True)
    lays = {lay.name: lay for lay in (paths.DS1, paths.DS2)}
    stale = {g: buildstamp.stale(ignore_gui=True, lay=lays[g], full=True, clean=True)   # no partial, no reused dialogs
             for g in games}
    full = lambda st: [st] + (['--full'] if 'a' in st else [])   # a worktree's a/ab is partial without it
    if not (opts.get('--build') or missing) and any(stale.values()):
        for g, s in stale.items():
            if s:
                print(f'GATE {g}: build missing or stale ({s["why"]})\n  build: & "{paths.VENV}" '
                      f'tools/{_build_cmd(lays[g])} {" ".join(full(s["stage"]))}   (or: session.py gate {slug} --build)')
        sys.exit(2)
    failed = []
    gate_env = dict(GATE_BUILD_ENV, DSPORT_BUILD_REASON='gate')   # partialstage.reason: the timing row's `gate`
    for g in games:
        if stale[g]:
            print(f'GATE {g}: building ({stale[g]["why"]})', flush=True)
            # the script by its absolute path: the process list shows whose worktree the build is
            r = subprocess.run([paths.VENV, os.path.join(paths.CHECKOUT, 'tools', _build_cmd(lays[g])),
                                *full(stale[g]['stage'])], cwd=paths.CHECKOUT, env=gate_env)
            if r.returncode:
                print(_build_exit_why(g, r.returncode), flush=True)
                failed.append(_build_failed(g, r.returncode))
                continue
        if g not in gated:
            continue
        cmd = [paths.VENV, os.path.join('tools', 'harness.py'), '--gate', slug] + ([] if g == 'ds1' else ['--' + g])
        print(f'GATE {g}: {" ".join(cmd[1:])}', flush=True)
        if subprocess.run(cmd, cwd=paths.CHECKOUT).returncode:
            hit = _seed_gap_failed(lays[g])
            if hit:   # stage-a-seed-gap-fail-hint: once; the rebuilt Stage A is no seed any more
                print(f'GATE {g}: {", ".join(hit)} failed with a seeded Stage A older than a change of main to it: '
                      f'rebuilding Stage A ({_build_cmd(lays[g])} ab --full) and running the gate again', flush=True)
                rc = subprocess.run([paths.VENV, os.path.join(paths.CHECKOUT, 'tools', _build_cmd(lays[g])), 'ab',
                                     '--full'], cwd=paths.CHECKOUT, env=gate_env).returncode
                if rc:
                    print(_build_exit_why(g, rc), flush=True)
                    failed.append(_build_failed(g, rc))
                    continue
                print(f'GATE {g}: {" ".join(cmd[1:])}', flush=True)
                if not subprocess.run(cmd, cwd=paths.CHECKOUT).returncode:
                    continue
            if _main_fail_only(slug, g):
                continue
            failed.append(g)
    if missing and not failed:          # last, asked again: a build above makes an older proof stale
        for n in missing_proofs(finish_problems(slug)[0]):
            cmd = [paths.VENV, os.path.join('tools', 'harness.py'), '--prove', n]
            print(f'GATE {slug}: {" ".join(cmd[1:])}', flush=True)
            rc = subprocess.run(cmd, cwd=paths.CHECKOUT).returncode
            if rc == 2:                 # no entry written: main's game was rebuilt meanwhile, or a run broke off
                rc = subprocess.run(cmd, cwd=paths.CHECKOUT).returncode
            if rc:
                failed.append(f'proof of {n}')
    if failed:
        sys.exit(f'GATE {slug}: failed: {", ".join(failed)}')
    print(f'GATE {slug}: passed for {", ".join(gated) or "no game (receipts were good)"}')
    finish_precheck(slug)
    freed = diskspace.clear_prove(paths.OUT)
    if freed:
        print(f'GATE {slug}: deleted build/prove-base ({freed:.1f} GB)')


def _main_fail_only(slug, game, out=None, base='main', cwd=None, main_out=None):
    """gate-excuse-main-failures: after a failed `harness.py --gate`, mark the receipt's failures main's latest complete
    baseline also fails (receipt.main_fails: not the branch's own or `verify:` scenarios) as MAIN-FAIL: print each line
    and record them in the receipt (`main_fail`) for finish and the verifier. True when every failure is excused
    (or quarantined), so the game's gate passes; False with any other failure, or no failure in the receipt at all
    (the run broke for another reason)."""
    import receipt
    cwd = cwd or paths.CHECKOUT
    path = receipt.receipt_file(game, out or paths.OUT)
    try:
        r = json.load(open(path, encoding='utf-8'))
    except (OSError, ValueError):
        return False
    failed = r.get('failed') or []
    if not failed:
        return False
    try:
        fork = git('merge-base', base, 'HEAD', cwd=cwd).stdout.strip()
        quar = receipt._quarantine_for(base, 'HEAD', fork, cwd)
        excused = receipt.main_fails(base, 'HEAD', slug, game, [n for n in failed if n not in quar], cwd,
                                     main_out=main_out)
    except (RuntimeError, subprocess.CalledProcessError) as e:
        print(f'GATE {game}: main baseline check failed: {e}', flush=True)
        return False
    if not excused:
        return False
    for line in excused.values():
        print(f'GATE {game}: {line}', flush=True)
    r['main_fail'] = excused
    with open(path, 'w', encoding='utf-8') as f:
        json.dump(r, f, indent=1)
    rest = [n for n in failed if n not in excused and n not in quar]
    if rest:
        print(f'GATE {game}: still the branch\'s: {", ".join(rest)}', flush=True)
    return not rest


def _seed_gap_failed(lay):
    """The scenarios the last gate receipt of `lay` failed that buildstamp.seed_gap lists (main changed them with a
    Stage A input after the seeded Stage A); [] when none, not seeded, or no receipt."""
    import buildstamp
    import receipt
    try:
        failed = json.load(open(receipt.receipt_file(lay.name), encoding='utf-8')).get('failed', [])
    except (OSError, ValueError):
        return []
    return buildstamp.seed_gap_lines(failed, lay=lay)[1]


def finish_problems(slug):
    """(problems, notes) of finish's own suite-gate check (receipt.check) on this checkout's committed HEAD."""
    import mainbuild
    import receipt
    return receipt.check('main', 'HEAD', slug, paths.OUT, [lay.name for lay in mainbuild.games()], cwd=paths.CHECKOUT)


def scenario_game(name):
    """The game of suite scenario NAME at HEAD; None when there is no such file."""
    import receipt
    return receipt._scenario_game('HEAD', f'tests/scenarios/{name}.json', paths.CHECKOUT)


def missing_proofs(problems):
    """The new scenarios whose prove entry is missing or stale. One whose current entry shows a bad result is not
    listed: the same run would say the same again."""
    return [m.group(1) for p in problems if (m := re.match(r'new scenario ([^\s:,]+):? (?:has no|its) prove entry', p))]


def unrunnable(problems, games):
    """The problems no build, gate or proof mends: no `verify:` line, a `verify:` name that is no suite scenario of
    GAMES (the gated ones), an unreadable new scenario."""
    out = []
    for p in problems:
        m = re.match(r'verify: (\S+) is in no receipt ', p)
        if m and scenario_game(m.group(1)) not in games or re.match(
                r'task \S+ has no `verify:|verify: \S+ is .*does not run, so no|new scenario \S+: unreadable', p):
            out.append(p)
    return out


def finish_precheck(slug):
    """gate-finish-precheck: run finish's own suite-gate check (receipt.check) on the committed HEAD, so a worker
    sees a missing `verify:` line, prove entry or receipt before it ends, not as a FINISH-REFUSED afterwards
    (six such refusals on 2026-12-10, each a verifier session spent for nothing)."""
    problems, notes = finish_problems(slug)
    for n in notes:
        print(f'GATE {slug}: {n}')
    if problems:
        sys.exit(f'GATE {slug}: finish would still refuse this commit (fix each, commit, then gate again):\n  '
                 + '\n  '.join(problems))
    print(f'GATE {slug}: finish precheck passed (verify:, prove entries, receipts on the committed HEAD)')


def suite_gate(slug, c, force):
    """finish-suite-gate (suite-gate-targeted): a branch that changes a build input, a test or a run tool merges
    only with a passing gate receipt per touched game (receipt.check); `--force "<reason>"` (the user only) skips it."""
    import mainbuild
    import receipt
    out = os.path.join(paths.local_path(c['worktree']), 'build')
    games = [lay.name for lay in mainbuild.games()]
    problems, notes = receipt.check('HEAD', c['branch'], slug, out, games,
                                    harness_cmd=lambda g: (f'& "{os.path.join(paths.MAIN, ".venv", "Scripts", "python.exe")}" '
                                                           f'tools/harness.py --gate {slug}' + ('' if g == 'ds1' else ' --' + g)))
    for n in notes:
        print(f'{slug}: {n}')
    if not problems or force:     # once per merge, not per refused attempt
        receipt.log_flaky(slug, out, games, os.path.join(paths.MAIN, 'work', 'flaky.log'))
        for n in notes:           # gate-output-neutral: every receipt a declaration spared, for the user to audit
            if n.startswith('output-neutral: '):
                with open(os.path.join(paths.MAIN, 'work', 'neutral.log'), 'a', encoding='utf-8') as f:
                    f.write(f'{time.strftime("%Y-%m-%d %H:%M")} {slug} {n[len("output-neutral: "):]}\n')
    if problems and force:
        with open(os.path.join(paths.MAIN, 'work', 'force.log'), 'a', encoding='utf-8') as f:
            f.write(f'{time.strftime("%Y-%m-%d %H:%M")} {slug} {force} | {" / ".join(problems)}\n')
        print(f'{slug}: suite gate overridden (--force: {force}):\n  ' + '\n  '.join(problems), file=sys.stderr)
    elif problems:
        for line in _refused_lines(problems):
            print(line, file=sys.stderr)
        sys.exit(f'{slug}: merge refused (nothing merged), the suite gate (finish-suite-gate):\n  '
                 + '\n  '.join(problems))


def worker_followups_to_proposed(slug, c):
    """An unattended worker (CLAUDE_HEADLESS_WORKER=1) files its follow-ups `proposed` (the inbox the user
    promotes from). Turn any task file the branch adds with `task_state: open` and no `suite-fix` tag
    into `proposed`, in a commit on the branch before the merge. Returns the slugs changed."""
    if os.environ.get('CLAUDE_HEADLESS_WORKER') != '1':
        return []
    wt = c['worktree']
    added = git('diff', '--name-only', '--diff-filter=A', 'HEAD...' + c['branch'], '--', '.okf/tasks/',
                check=False).stdout.split()
    tasks_dir = os.path.join(wt, '.okf', 'tasks')
    fixed = []
    for f in added:
        name = os.path.basename(f)
        if not name.endswith('.md') or name == 'index.md' or name[:-3] == slug:
            continue
        p = os.path.join(tasks_dir, name)
        if not os.path.isfile(p):
            continue
        m = re.match(r'---\r?\n(.*?)\r?\n---\r?\n', open(p, encoding='utf-8', newline='').read(), re.S)
        fm = dict(re.findall(r'(?m)^([a-z_]+):[ \t]*([^\r\n]*)', m.group(1))) if m else {}
        if okf_tasks._scalar(fm.get('task_state', '')) != 'open' or 'suite-fix' in okf_tasks._list(fm.get('tags', '')):
            continue
        okf_tasks.set_fields(name[:-3], tasks_dir=tasks_dir, task_state='proposed')
        fixed.append(name[:-3])
    if fixed:
        files = [f'.okf/tasks/{s}.md' for s in fixed]
        git('commit', '-q', '-m', f'docs(tasks): {slug}: worker follow-ups filed proposed', '--', *files, cwd=wt)
        print(f'PROPOSED (a worker files follow-ups proposed unless tagged suite-fix): {", ".join(fixed)}')
    return fixed


# task states a branch may reach main with (finish-requires-done-state): `open`/`proposed` cover a task handed back
# unfinished (analysis notes, back to open) or a split-off; `in-progress` is only ever set by start, in the worktree.
FINISH_STATES = ('done', 'needs-user', 'rejected', 'later', 'open', 'proposed')


def task_state_problem(text, slug):
    """Why the task file `text` (the branch's copy) must not reach main, or None. None for a missing file too:
    a slug with no task file has no board state to get wrong."""
    if text is None:
        return None
    m = re.search(r'(?m)^task_state:[ \t]*([^\r\n]*)', text)
    state = okf_tasks._scalar(m.group(1)) if m else ''
    if state in FINISH_STATES:
        return None
    return (f'task {slug}: task_state is {state or "missing"!r} on the branch; it must not reach main as that. '
            f'Set `task_state: done` and add a Result line (or needs-user / open with the reason), '
            f'commit in the worktree, then finish again.')


def task_state_gate(slug, c):
    """finish-requires-done-state: refuse the merge while the branch's task file still says in-progress."""
    r = git('show', f'{c["branch"]}:.okf/tasks/{slug}.md', check=False)
    p = task_state_problem(r.stdout if not r.returncode else None, slug)
    if p:
        print(f'REFUSED task-state {slug}', file=sys.stderr)
        sys.exit(f'{slug}: merge refused (nothing merged): {p}')


def conflict_checks():
    """start() with tasks sharing files (claims-allow-overlap): a shared path is claimed with SHARED lines; an EXCLUSIVE
    path or a needs-quiet holder refuses, naming the holder and the blocking paths only: [(name, ok)]."""
    import contextlib, io
    from unittest.mock import patch
    task = lambda s, *touches, prio=2, tags=(): {'slug': s, 'touches': list(touches), 'title': s, 'tags': tags,
                                                 'harness': None, 'prio': prio}
    claims = {'holder': {'worktree': 'w1', 'touches': ['tools/a.py', 'tools/sub', 'tests/scenarios']},
              'second': {'worktree': 'w2', 'touches': ['docs/x.md']},
              'bystander': {'worktree': 'w3', 'touches': ['other.py']}}
    tasks = {}

    def run(*a):
        buf = io.StringIO()
        try:
            with contextlib.redirect_stdout(buf):
                start(['--dry-run', '--agent', 'claude', *a])
        except SystemExit as e:
            return str(e.code)
        return buf.getvalue()

    def given(*ts):
        tasks.clear(); tasks.update({t['slug']: t for t in ts})

    mod = {'load': lambda *a, **k: claims, 'registered_worktrees': lambda: set(), 'mark_suspended': lambda *a: [],
           'Lock': lambda: patch.dict({}, {}), 'print_read_first': lambda *a: None, 'prefer_no_build': lambda f: f[0],
           'EXCLUSIVE': ('docs/x.md',)}
    # not a worker: worker() reads CLAUDE_HEADLESS_WORKER too, and inside a workers.py session its preflight and
    # needs-quiet rule would refuse these made-up tasks (session-selftest-worker-env)
    with patch.dict(os.environ, {'CLAUDE_HEADLESS_WORKER': ''}), patch.dict(globals(), mod), \
            patch.object(okf_tasks, 'load', lambda: tasks), \
            patch.object(okf_tasks, 'ready', lambda t: sorted(t.values(), key=lambda x: (x['prio'], x['slug']))):
        given(task('one', 'tools/a.py', 'tools/ab.py', 'tests/scenarios'), task('two', 'docs', 'tools/sub/b.py'))
        out = [('overlap: --task claims a shared file and names it',
                run('--task', 'one').splitlines()[:2] == ['WOULD CLAIM one (agent claude)', 'SHARED tools/a.py with holder']),
               ('overlap: an exclusive path refuses, naming only the blocking path',
                run('--task', 'two') == 'two touches files held by: second (docs/x.md)')]
        given(task('one', 'tools/a.py'), task('three', 'new.py'))
        out.append(('overlap: the picker takes a non-sharing task of the same priority first',
                    run().startswith('WOULD CLAIM three')))
        given(task('one', 'tools/a.py'), task('three', 'new.py', prio=3))
        out.append(('overlap: a higher priority sharing task still goes before a lower free one',
                    run().startswith('WOULD CLAIM one') and 'SHARED tools/a.py with holder' in run()))
        given(task('one', 'tools/a.py'), task('holder', 'tools/a.py', tags=(QUIET_TAG,)))
        out.append(('overlap: a needs-quiet holder blocks every shared path',
                    run('--task', 'one') == 'one touches files held by: holder (tools/a.py)'))
        given(task('one', 'tools/a.py', tags=(QUIET_TAG,)))
        out.append(('overlap: a needs-quiet task is blocked by any shared path',
                    run('--task', 'one') == 'one touches files held by: holder (tools/a.py)'))
        given(task('two', 'docs/x.md'), task('four', 'docs'))
        lines = run().splitlines()
        out.append(('overlap: no free task lists what blocks each ready one', lines[0].startswith('no free ready task')
                    and lines[1:] == ['  four blocked by: second (docs/x.md)', '  two blocked by: second (docs/x.md)']))
        with patch.dict(globals(), MAX_BLOCKED=1):
            out.append(('overlap: a long list is cut', run().splitlines()[2:] == ['  and 1 more']))
    return out


def suspend_checks():
    """Suspended reservations, on a throwaway repo with its own claims file: [(name, ok)], through start() itself."""
    import contextlib, io, tempfile
    from unittest.mock import patch
    out = []
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
        main, wts, cfg = (os.path.join(tmp, n) for n in ('main', 'wts', 'gitconfig'))
        os.makedirs(os.path.join(main, '.okf', 'tasks'))
        with open(cfg, 'w') as f:                   # throwaway commits: no user config, so no signing key needed
            f.write('[user]\n name = t\n email = t@example.invalid\n[core]\n autocrlf = false\n')
        real_git = git

        def g(*a, cwd=main, check=True, wsl=False):
            return real_git(*a, cwd=cwd, check=check)

        def put(root, rel, text):
            with open(os.path.join(root, *rel.split('/')), 'w', encoding='utf-8', newline='\n') as f:
                f.write(text)

        task = lambda state, f: f'---\ntype: task\ntask_state: {state}\ntouches: [{f}]\n---\n'
        claims = os.path.join(main, '.git', 'dsport-claims.json')

        def tasks():
            return {s: {'slug': s, 'touches': ['a.txt'], 'title': s, 'tags': (), 'harness': None, 'prio': 2} for s in ('s', 'n')}

        def run(*a):
            buf = io.StringIO()
            try:
                with contextlib.redirect_stdout(buf), contextlib.redirect_stderr(io.StringIO()):
                    start(list(a))
            except SystemExit as e:
                return f'EXIT {e}'      # a diskspace refusal's code is REFUSED, its str() the text
            return buf.getvalue()

        env = {'GIT_CONFIG_GLOBAL': cfg, 'GIT_CONFIG_NOSYSTEM': '1', 'CLAUDE_HEADLESS_WORKER': '',
               worker_run.ENV: ''}
        mod = {'git': g, 'GITDIR': os.path.join(main, '.git'), 'CLAIMS': claims, 'WT_ROOT': wts, 'need_main': lambda: None,
               'LOCK': claims + '.lock', 'print_build_need': lambda *a: None, 'print_read_first': lambda *a: None,
               'print_task_brief': lambda *a: None, 'prefer_no_build': lambda f: f[0],
               'EXCLUSIVE': ('a.txt',)}               # these checks are about held files: keep a.txt exclusive
        with patch.dict(os.environ, env), patch.dict(globals(), mod), patch.object(okf_tasks, 'load', tasks), \
                patch.object(okf_tasks, 'ready', lambda t: list(t.values())), \
                patch.object(diskspace, 'free', lambda p: 100), patch.object(diskspace, 'worktrees', lambda: [main]):
            g('init', '-q', '-b', 'main')
            put(main, 'a.txt', 'one\n'); put(main, 'b.txt', 'one\n')
            for s in ('s', 'n'):
                put(main, f'.okf/tasks/{s}.md', task('open', 'a.txt'))
            g('add', '-A'); g('commit', '-q', '-m', 'base')
            wt = os.path.join(wts, 's')
            state = lambda st: put(wt, '.okf/tasks/s.md', task(st, 'a.txt'))

            def age(h):
                c, t = load(), time.time() - h * 3600
                c['s'].update(started=t); c['s'].pop('adopted', None); save(c)
                for p in (os.path.join(main, '.git', 'worktrees', 's', 'index'),
                          *(os.path.join(r, f) for r, _, fs in os.walk(wt) for f in fs)):
                    os.utime(p, (t, t))

            for a in ('--task', 's'), ('--new', 'z'):
                with patch.object(diskspace, 'free', lambda p: 0.3):
                    said = run(*a)
                out.append((f'low disk: {a[0]} refused with the sizes, nothing claimed', 'EXIT a worktree for ' in said
                            and '0.3 GB free, 7.0 GB needed' in said and f'GB  {main}' in said and not load()
                            and not os.path.exists(os.path.join(wts, a[1])) and not os.path.exists(claims + '.lock')))
            out.append(('suspend: claim', 'CLAIMED s' in run('--task', 's')))
            with patch.object(diskspace, 'free', lambda p: 0.3):
                said = io.StringIO()
                with contextlib.redirect_stdout(said):
                    worktrees([])
                out.append(('worktrees: size, claim and free space', f'GB  {os.path.join(wts, "s")}  s  idle 0.0 h'
                            in said.getvalue() and '0.3 GB free' in said.getvalue()))
            put(wt, 'b.txt', 'task\n'); state('needs-user')
            age(1)
            out.append(('suspend: uncommitted needs-user keeps its files', 'touches files' in run('--task', 'n', '--dry-run')))
            g('commit', '-qam', 'ask', cwd=wt)
            out.append(('suspend: a fresh needs-user keeps its files', 'touches files' in run('--task', 'n', '--dry-run')))
            age(1)
            before = open(claims).read()
            out.append(('suspend: idle needs-user releases its files', 'WOULD CLAIM n' in run('--dry-run')))
            out.append(('suspend: dry run saves no mark', open(claims).read() == before))
            out.append(('suspend: a worker cannot resume it unanswered', 'waits for the user' in run('--task', 's', '--worker')))
            out.append(('suspend: overlapping task claimed', 'CLAIMED n' in run()))
            state('open')
            out.append(('suspend: answered but blocked is not resumed', 'no free ready task' in run()
                        and 'held tasks now use its files: n (a.txt);' in run('--task', 's')))
            g('worktree', 'remove', '--force', os.path.join(wts, 'n')); g('branch', '-D', 'task/n')
            c = load(); c.pop('n', None); save(c)
            put(main, 'a.txt', 'two\n'); g('commit', '-qam', 'other task')
            r = run()
            out.append(('suspend: answered resumes with main merged', 'RESUME s' in r and 'main merged' in r
                        and open(os.path.join(wt, 'a.txt')).read() == 'two\n'
                        and open(os.path.join(wt, 'b.txt')).read() == 'task\n'))
            out.append(('suspend: resumed claim holds its files', wt_state(load()['s'], 's') == 'in-progress'
                        and 'suspended' not in load()['s'] and 'touches files' in run('--task', 'n')))
            state('needs-user'); g('commit', '-qam', 'ask again', cwd=wt); age(1)
            put(main, 'b.txt', 'main\n'); g('commit', '-qam', 'conflicting task')
            r = run('--task', 's')
            out.append(('suspend: interactive --task resumes; a conflict is reported and aborted',
                        'RECONCILE FIRST' in r and 'b.txt' in r and open(os.path.join(wt, 'b.txt')).read() == 'task\n'
                        and not g('diff', '--name-only', '--diff-filter=U', cwd=wt).stdout))
            state('open')
            out.append(('suspend: a resumed session handing back (open) is not taken for a new answer',
                        not mark_suspended(load(), time.time())))

            # answered before any start saved the mark: resumed at once, main merged (uncommitted, then committed)
            put(wt, 'b.txt', 'main\n')
            for n, commit in enumerate((False, True)):
                state('needs-user'); g('commit', '-qam', f'ask {n}', cwd=wt)
                g('commit', '-q', '--allow-empty', '-m', 'later work', cwd=wt)
                state('open')
                if commit:
                    g('commit', '-qam', 'answer', cwd=wt)
                put(main, 'a.txt', f'main {n}\n'); g('commit', '-qam', f'other task {n}')
                unmarked, r = 'suspended' not in load()['s'], run()
                out.append((f'suspend: answered before a mark was saved ({"" if commit else "un"}committed answer) '
                            'resumes at once with main merged', unmarked and 'RESUME s (suspended, answered)' in r
                            and 'main merged' in r and open(os.path.join(wt, 'a.txt')).read() == f'main {n}\n'))

            # a failed gate on a needs-user commit (workers.record_finish_refusal sets open) is no answer;
            # the user's edit of the task file after it, uncommitted or committed, is
            state('needs-user'); g('commit', '-qam', 'ask gated', cwd=wt)
            state('open'); g('commit', '-qam', 'docs(tasks): s: gate failed (1), task_state open', cwd=wt)
            gated = not answered_unmarked(load()['s'], 's')
            put(wt, '.okf/tasks/s.md', task('open', 'a.txt') + 'Answer: yes\n')
            edited = answered_unmarked(load()['s'], 's')
            g('commit', '-qam', 'answer after gate', cwd=wt)
            out.append(('suspend: a failed gate on a needs-user commit is no answer; a later user edit is',
                        gated and edited and answered_unmarked(load()['s'], 's')))

            # a marked claim set to in-progress by hand: an orphan, but not while another task holds its files
            state('needs-user'); g('commit', '-qam', 'ask last', cwd=wt); age(1)
            out.append(('suspend: overlapping task claimed again', 'CLAIMED n' in run('--task', 'n')))
            state('in-progress'); age(3)
            out.append(('suspend: in-progress orphan is not resumed while blocked', 'suspended' in load()['s']
                        and 'RESUME' not in run() and 'suspended' in load()['s']))
            g('worktree', 'remove', '--force', os.path.join(wts, 'n')); g('branch', '-D', 'task/n')
            c = load(); c.pop('n', None); save(c)
            put(main, 'a.txt', 'last\n'); g('commit', '-qam', 'n done')
            r = run()
            out.append(('suspend: unblocked in-progress orphan resumes with main merged', 'RESUME s (idle' in r
                        and 'main merged' in r and open(os.path.join(wt, 'a.txt')).read() == 'last\n'))
            out += interrupt_checks(run, g, wt, os.path.join(tmp, 'runs'))
    return out


def interrupt_checks(run, g, wt, runs):
    """A worker's claim is resumed as soon as its worker is gone, with real processes (suspend_checks' repo)."""
    if os.name != 'nt':
        return []
    out, body = [], 'half-done work\n'
    sleeper = lambda: subprocess.Popen([sys.executable, '-c', 'input()'], stdin=subprocess.PIPE)
    read = lambda f: json.load(open(f, encoding='utf-8'))

    def record(name, sup, ses):
        f = os.path.join(runs, name)
        worker_run.begin(f); worker_run.session(f, ses.pid)
        worker_run._write(f, dict(read(f), supervisor=[sup.pid, worker_run.created(sup.pid)]))
        return f

    def stop(p):
        p.kill(); p.wait()

    def held_by(f):
        c = load(); c['s']['run'] = f; save(c)

    procs = [sleeper() for _ in range(4)]
    try:
        a, b = record('a', *procs[:2]), record('b', *procs[2:])
        held_by(a)
        with open(os.path.join(wt, 'b.txt'), 'w', newline='\n') as f:
            f.write(body)
        head = g('rev-parse', 'HEAD', cwd=wt).stdout
        quiet = lambda: 'RESUME' not in run('--dry-run') and 'is held by' in run('--task', 's', '--dry-run')
        out.append(('interrupt: a running worker keeps its claim', quiet()))
        stop(procs[1])
        out.append(('interrupt: session ended, supervisor at work (verifier, retry): kept', quiet()))
        stop(procs[0])
        out.append(('interrupt: both gone: offered at once', f'WOULD RESUME s ({GONE}' in run('--dry-run')
                    and 'WOULD RESUME s' in run('--task', 's', '--dry-run') and load()['s']['run'] == a))
        with patch_env(b):
            r = run()
        c = load()['s']
        out.append(('interrupt: resumed by the next worker, work untouched', f'RESUME s ({GONE})' in r
                    and 'KEPT 1 uncommitted file(s): b.txt' in r and open(os.path.join(wt, 'b.txt')).read() == body
                    and g('rev-parse', 'HEAD', cwd=wt).stdout == head and c['run'] == b and c['interrupts'] == 1
                    and not os.path.exists(a)))
        stop(procs[2])
        out.append(('interrupt: supervisor killed, session alive: kept', quiet()))
        worker_run.end(b, held=True, limited=True)
        out.append(('interrupt: a run its supervisor ended is resumed', f'RESUME s ({GONE})' in run()))
        c = load()['s']
        out.append(('interrupt: a usage limit is not counted; an interactive resume has no run',
                    c['interrupts'] == 1 and 'run' not in c and quiet()))
        b = record('b', procs[3], procs[3]); worker_run.end(b, held=True)
        c = load(); c['s'].update(run=b, interrupts=worker_run.QUICK_RESUMES); save(c)
        out.append(('interrupt: a task that keeps losing its workers waits for the idle rule', quiet()))
        held_by(os.path.join(runs, 'missing'))
        c = load(); c['s'].pop('interrupts'); save(c)
        out.append(('interrupt: no record: the idle rule applies', quiet()))
        # a dead session whose child (a build) still runs
        parent = subprocess.Popen([sys.executable, '-c', 'import subprocess, sys; p = subprocess.Popen([sys.executable,'
                                   ' "-c", "import time; time.sleep(60)"]); print(p.pid, flush=True); input()'],
                                  stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True)
        procs.append(parent)
        child = int(parent.stdout.readline())
        # a venv python.exe is a launcher: the process whose child is CHILD is the one to record
        mid = worker_run.processes()[child][0]
        f = os.path.join(runs, 'c'); worker_run.begin(f); worker_run.session(f, mid)
        dead_pid = procs[0]
        worker_run._write(f, dict(read(f), supervisor=[dead_pid.pid, 1]))
        held_by(f)
        subprocess.run(['taskkill', '/F', '/PID', str(mid)], capture_output=True); parent.wait()
        out.append(('interrupt: a surviving child process keeps the claim', quiet()))
        subprocess.run(['taskkill', '/F', '/T', '/PID', str(child)], capture_output=True)
        for _ in range(50):
            if worker_run.gone(f):
                break
            time.sleep(0.1)
        out.append(('interrupt: freed when the child ends', f'WOULD RESUME s ({GONE}' in run('--dry-run')))
    finally:
        for p in procs:
            stop(p)
    return out


def gate_rerun_checks():
    """gate-merge-stale-modules: a gate whose merge of main moved HEAD must not go on in this process (its modules,
    e.g. buildstamp, are the pre-merge ones), but rerun `session.py gate` once in a fresh one with --no-merge (no
    loop) and the same args, and pass its exit code on; a merge that left HEAD alone goes on in-process: [(name, ok)]"""
    from unittest.mock import patch
    out = []
    for moved in (True, False):
        heads = iter(['aaa', 'bbb' if moved else 'aaa'])
        fake = lambda *a, **k: subprocess.CompletedProcess(a, 0, next(heads) + '\n' if a[:1] == ('rev-parse',) else '')
        calls, planned = [], []
        run = lambda argv, **k: calls.append(argv) or subprocess.CompletedProcess(argv, 7)
        code = None
        with patch.dict(globals(), {'git': fake, 'merge_main_for_gate': lambda slug: None,
                                    'gate_plan': lambda **k: planned.append(1) or [],
                                    'finish_precheck': lambda slug: None}), \
                patch.object(subprocess, 'run', run):
            try:
                gate(['t', '--missing'])
            except SystemExit as e:
                code = e.code
        if moved:
            ok = (code == 7 and not planned and len(calls) == 1 and calls[0][0] == sys.executable
                  and os.path.basename(calls[0][1]) == 'session.py' and calls[0][2:] == ['gate', 't', '--missing',
                                                                                          '--no-merge'])
            out.append((f'gate rerun: a merge that moved HEAD reruns the gate fresh with --no-merge, once ({calls})', ok))
        else:
            out.append(('gate rerun: no merge, the gate goes on in this process', planned == [1] and not calls))
    return out


def gate_merge_checks():
    """merge_main_for_gate on a throwaway repo and worktree: up to date, clean merge, uncommitted refusal, and a
    conflict aborted with RECONCILE FIRST and exit 3: [(name, ok)]."""
    import contextlib, io, tempfile
    from unittest.mock import patch
    out = []
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
        main, wt, cfg = (os.path.join(tmp, n) for n in ('main', 'wt', 'gitconfig'))
        os.makedirs(main)
        with open(cfg, 'w') as f:                   # throwaway commits: no user config, so no signing key needed
            f.write('[user]\n name = t\n email = t@example.invalid\n[core]\n autocrlf = false\n')
        real_git = git

        def g(*a, cwd=main, check=True, wsl=False):
            return real_git(*a, cwd=cwd, check=check)

        def put(root, rel, text):
            with open(os.path.join(root, rel), 'w', encoding='utf-8', newline='\n') as f:
                f.write(text)

        def run():
            buf = io.StringIO()
            try:
                with contextlib.redirect_stdout(buf):
                    merge_main_for_gate('t', cwd=wt)
            except SystemExit as e:
                return buf.getvalue() + f'EXIT {e.code}'
            return buf.getvalue()

        with patch.dict(os.environ, {'GIT_CONFIG_GLOBAL': cfg, 'GIT_CONFIG_NOSYSTEM': '1'}), \
                patch.dict(globals(), {'git': g}):
            g('init', '-q', '-b', 'main')
            put(main, 'a.txt', 'a1\nshared\na3\n'); put(main, 'b.txt', 'b\n')
            g('add', '-A'); g('commit', '-q', '-m', 'base')
            g('worktree', 'add', '-q', '-b', 'task/t', wt, 'HEAD')
            put(wt, 'a.txt', 'a1\nshared\nTASK\n'); g('commit', '-qam', 'task', cwd=wt)
            out.append(('gate merge: main not moved: nothing merged, no output', run() == ''))
            put(main, 'a.txt', 'MAIN\nshared\na3\n'); g('commit', '-qam', 'other task, same file')
            put(wt, 'a.txt', 'a1\nshared\nTASK edited\n')
            out.append(('gate merge: uncommitted tracked changes refuse', 'uncommitted changes' in run()
                        and 'EXIT' in run()))
            g('commit', '-qam', 'more', cwd=wt)
            r = run()
            out.append(('gate merge: other lines of a shared file merge cleanly', 'main merged into the branch' in r
                        and open(os.path.join(wt, 'a.txt')).read() == 'MAIN\nshared\nTASK edited\n'))
            put(main, 'b.txt', 'main\n'); g('commit', '-qam', 'conflicting')
            put(wt, 'b.txt', 'task\n'); g('commit', '-qam', 'task b', cwd=wt)
            r = run()
            out.append(('gate merge: a conflict is aborted, RECONCILE FIRST, exit 3', 'RECONCILE FIRST' in r
                        and 'b.txt' in r and r.endswith('EXIT 3')
                        and open(os.path.join(wt, 'b.txt')).read() == 'task\n'
                        and not g('diff', '--name-only', '--diff-filter=U', cwd=wt).stdout))
            # gate-merge-regen-index: a board conflict is regenerated (by the repo's own okf_tasks.py, a stub here)
            g('reset', '-q', '--hard', 'HEAD~1', cwd=wt)            # drop the task's b.txt change
            os.makedirs(os.path.join(main, '.okf', 'tasks')); os.makedirs(os.path.join(main, 'tools'))
            put(main, 'tools/okf_tasks.py', "import os\nopen(os.path.join(os.path.dirname(os.path.abspath(__file__)), "
                "'..', '.okf', 'tasks', 'index.md'), 'w', newline='\\n').write('regenerated\\n')\n")
            put(main, BOARD, 'board main\n'); g('add', '-A'); g('commit', '-qm', 'board on main')
            g('merge', '-q', '--no-edit', 'main', cwd=wt)
            put(main, BOARD, 'board main 2\n'); g('commit', '-qam', 'board moved on main')
            put(wt, BOARD, 'board task\n'); g('commit', '-qam', 'board moved on task', cwd=wt)
            r = run()
            out.append(('gate merge: a conflict only in index.md is regenerated and merged, no RECONCILE FIRST',
                        'regenerated it' in r and 'RECONCILE FIRST' not in r and 'EXIT' not in r
                        and open(os.path.join(wt, BOARD)).read() == 'regenerated\n'
                        and not g('status', '--porcelain', cwd=wt).stdout.strip()
                        and not g('merge-base', '--is-ancestor', 'main', 'HEAD', cwd=wt, check=False).returncode))
            put(main, BOARD, 'board main 3\n'); put(main, 'b.txt', 'main again\n'); g('commit', '-qam', 'both')
            put(wt, BOARD, 'board task 2\n'); put(wt, 'b.txt', 'task again\n'); g('commit', '-qam', 'both', cwd=wt)
            r = run()
            stop = r[r.find('RECONCILE FIRST'):]
            out.append(('gate merge: index.md plus another conflict stops, RECONCILE FIRST names only the other',
                        'RECONCILE FIRST' in r and 'b.txt' in stop and 'index.md' not in stop and r.endswith('EXIT 3')
                        and open(os.path.join(wt, 'b.txt')).read() == 'task again\n'
                        and not g('diff', '--name-only', '--diff-filter=U', cwd=wt).stdout))
            g('worktree', 'remove', '--force', wt)
    return out


def main_fail_checks():
    """gate-excuse-main-failures on a throwaway repo: finish's receipt.check (its key, scope and proof parts stubbed)
    and the gate's _main_fail_only with main's baseline failing a, b, c: a (untouched) is MAIN-FAIL and passes; b (in
    the task's verify:), c (changed by the branch) and d (main passes it) still refuse; an older baseline says so."""
    import contextlib, io, tempfile
    from unittest.mock import patch
    import receipt
    out = []
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
        repo, mout, bout, cfg = (os.path.join(tmp, n) for n in ('repo', 'main-build', 'build', 'gitconfig'))
        for d in (os.path.join(repo, 'tests', 'scenarios'), os.path.join(repo, '.okf', 'tasks'), mout, bout):
            os.makedirs(d)
        with open(cfg, 'w') as f:
            f.write('[user]\n name = t\n email = t@example.invalid\n[core]\n autocrlf = false\n')

        def g(*a):
            return git(*a, cwd=repo)

        def put(rel, text):
            with open(os.path.join(repo, rel), 'w', encoding='utf-8', newline='\n') as f:
                f.write(text)

        def baseline(head, failed=('a', 'b', 'c')):
            with open(os.path.join(mout, 'baseline.complete.json'), 'w', encoding='utf-8') as f:
                json.dump({'at': '2026-12-20 05:00', 'head': head, 'failed': list(failed), 'flaky': []}, f)

        def rec(failed):
            with open(receipt.receipt_file('ds1', bout), 'w', encoding='utf-8') as f:
                json.dump({'at': 'now', 'results': dict({n: 'PASS' for n in 'abcd'}, **{n: 'FAIL' for n in failed}),
                           'failed': failed, 'flaky': []}, f)

        def check():
            return receipt.check('main', 'task/t', 't', bout, ['ds1'], cwd=repo, main_out=mout)

        stubs = [patch.object(receipt, n, v) for n, v in (
            ('neutral_paths', lambda *a, **k: ([], [])), ('touched_games', lambda *a, **k: ['ds1']),
            ('is_current', lambda *a, **k: True), ('gate_scenarios', lambda *a, **k: []),
            ('check_proves', lambda *a, **k: ([], [])), ('_quarantine_for', lambda *a, **k: {}))]
        with patch.dict(os.environ, {'GIT_CONFIG_GLOBAL': cfg, 'GIT_CONFIG_NOSYSTEM': '1'}), \
                contextlib.ExitStack() as stack:
            for s in stubs:
                stack.enter_context(s)
            g('init', '-q', '-b', 'main')
            for n in 'abcd':
                put(f'tests/scenarios/{n}.json', '{}\n')
            put('.okf/tasks/t.md', '---\ntask_state: open\n---\n')
            g('add', '-A'); g('commit', '-q', '-m', 'base')
            g('checkout', '-q', '-b', 'task/t')
            put('tests/scenarios/c.json', '{"changed": 1}\n')
            put('.okf/tasks/t.md', '---\ntask_state: done\nverify: [b]\n---\n')
            g('commit', '-qam', 'task')
            g('checkout', '-q', 'main')
            main_head = g('rev-parse', 'HEAD').stdout.strip()
            baseline(main_head)
            rec(['a'])
            p, n = check()
            out.append(('main-fail: a failure main also fails passes finish, MAIN-FAIL noted',
                        not p and any(x.startswith('MAIN-FAIL a:') and 'not proven' not in x for x in n)))
            for name, why in (('b', 'in the task\'s verify:'), ('c', 'changed by the branch'), ('d', 'main passes it')):
                rec([name])
                p, n = check()
                out.append((f'main-fail: {name} ({why}) still refuses',
                            any('failing in gate receipt: ' + name in x for x in p) and not any('MAIN-FAIL' in x for x in n)))
            rec(['a', 'd'])
            p, n = check()
            out.append(('main-fail: a excused, d still refuses', any('failing in gate receipt: d' in x for x in p)
                        and any(x.startswith('MAIN-FAIL a:') for x in n)))
            put('tests/scenarios/e.json', '{}\n'); g('add', '-A'); g('commit', '-q', '-m', 'main moved')
            rec(['a'])
            p, n = check()
            out.append(('main-fail: a baseline older than main\'s build input change says so',
                        not p and any(x.startswith('MAIN-FAIL a:') and 'not proven for HEAD' in x for x in n)))
            # the gate side: _main_fail_only on the branch (HEAD), recording main_fail in the receipt
            g('checkout', '-q', 'task/t')
            for failed, ok in ((['a'], True), (['a', 'd'], False), (['b'], False), ([], False)):
                rec(failed)
                buf = io.StringIO()
                with contextlib.redirect_stdout(buf):
                    got = _main_fail_only('t', 'ds1', out=bout, cwd=repo, main_out=mout)
                r = json.load(open(receipt.receipt_file('ds1', bout), encoding='utf-8'))
                good = got == ok and (('GATE ds1: MAIN-FAIL a:' in buf.getvalue() and 'a' in r.get('main_fail', {}))
                                      if 'a' in failed else 'MAIN-FAIL' not in buf.getvalue())
                out.append((f'main-fail gate: failures {failed or "none"} -> {"pass" if ok else "fail"}', good))
            baseline(main_head, failed=())
            rec(['a'])
            out.append(('main-fail gate: no excuse when main\'s baseline passes a',
                        not _main_fail_only('t', 'ds1', out=bout, cwd=repo, main_out=mout)))
    return out


def missing_checks():
    """gate --missing with receipt.check, builds and runs replaced: what it runs, in which order, and when nothing."""
    import contextlib
    import io
    from types import SimpleNamespace
    from unittest.mock import patch
    import buildstamp
    none = lambda g: f'{g}: no suite receipt (x): run it'
    proof = 'new scenario n1 has no prove entry (x): run it'
    out = []

    def case(name, checks, want, stale=(), rcs=(), dirty='', has='', plan=('ds1', 'ds2'), stage='b'):
        checks, rcs, ran, freed = [list(c) for c in checks], list(rcs), [], []

        def run(cmd, **_kw):
            ran.append(' '.join(os.path.basename(c) for c in cmd[1:]))
            return SimpleNamespace(returncode=rcs.pop(0) if rcs else 0)
        code, text = '', io.StringIO()
        with patch.dict(globals(), gate_plan=lambda **k: list(plan), scenario_game={'n1': 'ds2', 'v1': 'ds1'}.get,
                        finish_problems=lambda s: (checks.pop(0) if len(checks) > 1 else checks[0], []),
                        git=lambda *a, **k: SimpleNamespace(stdout=dirty), _seed_gap_failed=lambda lay: [],
                        merge_main_for_gate=lambda *a, **k: None), \
                patch.object(buildstamp, 'stale', lambda ignore_gui, lay, full=False, clean=False:
                             {'why': 'old', 'stage': stage} if lay.name in stale else None), \
                patch.object(diskspace, 'clear_prove', lambda o: freed.append(o) or 1), \
                patch.object(subprocess, 'run', run), contextlib.redirect_stdout(text):
            try:
                gate(['t', '--missing'])
            except SystemExit as e:
                code = str(e.code)
        ok = ran == want and (has in code if has else not code) and freed == ([paths.OUT] if plan and not code else [])
        out.append((f'gate --missing: {name}' + ('' if ok else f' (ran {ran}, said {code!r})'), ok))
    g1, g2, pr = 'harness.py --gate t', 'harness.py --gate t --ds2', 'harness.py --prove n1'
    case('all good runs nothing', [[]], [])
    case('only the game without a receipt, built first', [[none('ds2')], []], ['build_ds2.py b', g2], stale=('ds2',))
    case('gates, then the proof', [[none('ds1'), none('ds2'), proof], [proof], []], [g1, g2, pr])
    case('a proof alone builds its game', [[proof], [proof], []], ['build_ds2.py b', pr], stale=('ds2',))
    case('a proof gone stale by the build', [[none('ds2')], ['new scenario n1: its prove entry of x is stale (y): run'],
                                             []], [g2, pr])
    case('a proof without an entry runs twice', [[proof], [proof], []], [pr, pr], rcs=(2, 0))
    case('a failed gate stops before the proof', [[none('ds2'), proof]], [g2], rcs=(1,), has='failed: ds2')
    case('a stale Stage A is built full (no partial)', [[none('ds2')], []], ['build_ds2.py ab --full', g2],
         stale=('ds2',), stage='ab')
    case('a failed build is not gated', [[none('ds2')]], ['build_ds2.py b'], stale=('ds2',), rcs=(1,), has='ds2 build')
    case('a failed proof', [[proof]], [pr], rcs=(1,), has='proof of n1')
    case('a bad proof result is not run again', [["new scenario n1 passes on main's game"]], [], has='would still refuse')
    case('no verify line', [[none('ds1'), 'task t has no `verify: [scenario, ...]` (x)']], [], has='an edit, not a run')
    case('misspelt verify', [[none('ds1'), 'verify: zz is in no receipt of ds1 (x)']], [], has='zz')
    case('verify before its run', [[none('ds1'), 'verify: v1 is in no receipt of ds1 (x)'], []], [g1])
    case('uncommitted work', [[none('ds1')]], [], dirty=' M x', has='uncommitted')
    case('no game touched', [[]], [], plan=())
    return out


def no_build_pick_checks():
    """build_slots_held and prefer_no_build on fake slots: [(name, ok)]."""
    import contextlib, io, types
    hosts = {'mac': {'lanes': 3}, 'lin': {'lanes': 2}}
    def fake(local, remote, down=()):
        return types.SimpleNamespace(SLOTS=3, busy=lambda: local, remote_down=lambda n: 'x' if n in down else '',
                                     remote_hosts=lambda: [(n, h, 'last') for n, h in hosts.items()],
                                     remote_held=lambda n, lanes: remote[n])
    out = [('slots: local and remote lanes counted', build_slots_held(fake(3, {'mac': 1, 'lin': 0})) == (4, 8)),
           ('slots: a host marked down is left out', build_slots_held(fake(2, {'mac': 3, 'lin': 2}, ('lin',))) == (5, 6)),
           ('slots: off here', build_slots_held(fake(None, {'mac': 0, 'lin': 0})) is None)]
    build = {'slug': 'a-build', 'prio': 3, 'touches': ['tools/build_game.py']}
    docs = {'slug': 'b-docs', 'prio': 3, 'touches': ['.okf/project/working-rules.md']}
    with contextlib.redirect_stdout(io.StringIO()):
        out += [('pick: local slots full, remote free: the first task', prefer_no_build([build, docs], (3, 8))['slug'] == 'a-build'),
                ('pick: every slot held: a no-build task', prefer_no_build([build, docs], (8, 8))['slug'] == 'b-docs'),
                ('pick: P2 first even when full', prefer_no_build([dict(build, prio=2), docs], (8, 8))['slug'] == 'a-build')]
    return out


def preflight_checks():
    """The worker preflight through start() itself, on a throwaway repo: [(name, ok)]."""
    import contextlib, io, tempfile
    from unittest.mock import patch
    out = []
    good = ("---\ntype: task\ntitle: T\ndescription: D\ntask_state: open\npriority: 2\nsize: S\n"
            "touches: [{0}.txt]\nreads: [page.md:2]\n---\n\n# T\n\nDo it.\n")
    bad = {'a-title': ('title: T\n', '', 'no `title:`'),
           'b-number': ('priority: 2', 'priority: high', "priority: 'high' is not a whole number"),
           'd-yaml': ('title: T', 'title: a: b', 'line 3: title: plain value holds'),
           'e-body': ('Do it.\n', '', 'nothing to do')}
    # adjust-not-refuse: what a default covers is a note, and the task is still claimed (P3: after y-next, z-good)
    noted = {'m-field': ('description: D\n', '', 'no `description:`'),
             'n-size': ('size: S', 'size: huge', "size: 'huge' is not one of S, M, L: taken as M"),
             'o-read': ('page.md:2', 'gone.md', 'gone.md does not exist: skipped'),
             'p-line': ('page.md:2', 'page.md:9', 'page.md:9 has only 2 lines'),
             'q-draft': ('page.md:2', 'draft.md', 'draft.md is not committed')}
    setup = {'i-branch': 'branch task/i-branch exists already', 'j-folder': 'exists but is not a worktree',
             'k-new': 'k-new.md is not committed'}
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
        main, wts, cfg = (os.path.join(tmp, n) for n in ('main', 'wts', 'gitconfig'))
        folder = os.path.join(main, '.okf', 'tasks')
        os.makedirs(folder); os.makedirs(os.path.join(wts, 'j-folder'))
        for p, text in ((cfg, '[user]\n name = t\n email = t@example.invalid\n[core]\n autocrlf = false\n'),
                        (os.path.join(main, 'page.md'), 'one\ntwo\n'), (os.path.join(wts, 'j-folder', 'x'), '')):
            with open(p, 'w', newline='\n') as f:
                f.write(text)
        real_git, claims = git, os.path.join(main, '.git', 'dsport-claims.json')

        def g(*a, cwd=main, check=True, wsl=False):
            return real_git(*a, cwd=cwd, check=check)

        def put(slug, old='', new=''):
            with open(os.path.join(folder, slug + '.md'), 'w', newline='\n') as f:
                f.write(good.format(slug).replace(old, new) if old else good.format(slug))

        def run(*a):
            said, code = io.StringIO(), ''
            with contextlib.redirect_stdout(said), contextlib.redirect_stderr(said):
                try:
                    start(list(a))
                except SystemExit as e:
                    code = f'EXIT {e.code}'
            return said.getvalue() + code
        mod = {'git': g, 'GITDIR': os.path.join(main, '.git'), 'CLAIMS': claims, 'WT_ROOT': wts, 'need_main': lambda: None,
               'LOCK': claims + '.lock', 'print_build_need': lambda *a: None, 'print_read_first': lambda *a: None,
               'print_task_brief': lambda *a: None, 'prefer_no_build': lambda f: f[0]}
        env = {'GIT_CONFIG_GLOBAL': cfg, 'GIT_CONFIG_NOSYSTEM': '1', 'CLAUDE_HEADLESS_WORKER': '', worker_run.ENV: ''}
        with patch.dict(os.environ, env), patch.dict(globals(), mod), \
                patch.multiple(okf_tasks, REPO=main, TASKS=folder), patch.object(diskspace, 'free', lambda p: 100):
            g('init', '-q', '-b', 'main')
            for s, (old, new, _) in bad.items():
                put(s, old, new)
            for s, (old, new, _) in noted.items():
                with open(os.path.join(folder, s + '.md'), 'w', newline='\n') as f:
                    f.write(good.format(s).replace(old, new).replace('priority: 2', 'priority: 3'))
            for s in ('i-branch', 'j-folder', 'y-next', 'z-good'):
                put(s)
            g('add', '-A'); g('commit', '-q', '-m', 'base'); g('branch', 'task/i-branch')
            put('k-new')
            open(os.path.join(main, 'draft.md'), 'w').close()
            said = run('--dry-run', '--worker')
            for s, why in {**{s: b[2] for s, b in bad.items()}, **setup}.items():
                line = next((x for x in said.splitlines() if x.startswith(f'PREFLIGHT {s} refused: ')), '')
                out.append((f'preflight: {s} passed over, reason named', why in line))
            out.append(('preflight: the dry run names the first sound task', 'WOULD CLAIM y-next' in said))
            for s, b in noted.items():
                said = io.StringIO()
                with contextlib.redirect_stderr(said):
                    found = preflight_problems(s, load(), set(), say=True)
                line = next((x for x in said.getvalue().splitlines() if x.startswith(f'PREFLIGHT {s} note: ')), '')
                out.append((f'preflight: {s} noted, not refused', not found and b[2] in line))
            out.append(('preflight: --task refused, nothing claimed', 'EXIT a-title fails the worker preflight' in
                        run('--task', 'a-title', '--worker') and not load() and not os.path.exists(os.path.join(wts, 'a-title'))))
            said = run('--task', 'a-title', '--dry-run')
            out.append(('preflight: an interactive start is not refused', 'WOULD CLAIM a-title' in said and 'PREFLIGHT' not in said))
            out.append(('preflight: a worker claims what the dry run named', 'CLAIMED y-next' in run('--worker')))
            c = load(); c['y-next']['parked'] = 1; save(c)
            out.append(('preflight: a sound parked claim resumes', 'WOULD RESUME y-next' in run('--dry-run', '--worker')))
            wt = os.path.join(wts, 'y-next')
            g('checkout', '-q', '-b', 'other', cwd=wt)
            said = run('--dry-run', '--worker')
            out.append(('preflight: a worktree on another branch is passed over', 'is on branch other, not task/y-next' in said
                        and 'WOULD CLAIM z-good' in said))
            out.append(('preflight: nor resumed by name', 'EXIT y-next fails the worker preflight' in
                        run('--task', 'y-next', '--worker') and load()['y-next'].get('parked') == 1))
            g('checkout', '-q', '--detach', cwd=wt)
            out.append(('preflight: a detached HEAD (a rebase cut short) resumes', 'WOULD RESUME y-next' in
                        run('--dry-run', '--worker')))
            g('checkout', '-q', 'task/y-next', cwd=wt); os.remove(os.path.join(wt, '.okf', 'tasks', 'y-next.md'))
            out.append(('preflight: a worktree without a task file is passed over', 'no task file and no SESSION.md' in
                        run('--dry-run', '--worker')))
            put('z-good', 'Do it.\n', ''); g('commit', '-qam', 'break the last P2 one')
            out.append(('preflight: a task with notes only is claimed', 'WOULD CLAIM m-field' in run('--dry-run', '--worker')))
    return out


def patch_env(run):
    from unittest.mock import patch
    return patch.dict(os.environ, {worker_run.ENV: run})


def claims_log_checks():
    """log_claim_event: a line per holder, BLOCKED repeated only after BLOCKED_EVERY_MIN, SHARED always: [(name, ok)]."""
    t0 = time.mktime((2026, 12, 18, 10, 0, 0, 0, 0, -1))
    log_claim_event('BLOCKED', 'a', {'h': ['x.py', 'y.py'], 'g': ['z.py']}, t0)
    log_claim_event('BLOCKED', 'a', {'h': ['x.py', 'y.py']}, t0 + 60)
    log_claim_event('BLOCKED', 'a', {'h': ['x.py', 'y.py']}, t0 + 6 * 60)
    log_claim_event('SHARED', 'b', {'h': ['x.py']}, t0 + 7 * 60)
    log_claim_event('SHARED', 'b', {'h': ['x.py']}, t0 + 7 * 60)
    log_claim_event('GATE-MERGED', 'b', {'main': []}, t0 + 8 * 60)
    got = open(CLAIMS_LOG, encoding='utf-8').read().splitlines()
    want = ['2026-12-18 10:00:00 BLOCKED a h x.py,y.py', '2026-12-18 10:00:00 BLOCKED a g z.py',
            '2026-12-18 10:06:00 BLOCKED a h x.py,y.py', '2026-12-18 10:07:00 SHARED b h x.py',
            '2026-12-18 10:07:00 SHARED b h x.py', '2026-12-18 10:08:00 GATE-MERGED b main -']
    return [('claims.log: BLOCKED throttled, SHARED and GATE lines written', got == want)]


def selftest():
    from unittest.mock import patch
    import tempfile
    global CLAIMS_LOG
    CLAIMS_LOG = os.path.join(tempfile.mkdtemp(), 'claims.log')     # start() and gates below never touch the real one
    fails = []
    with patch.dict(os.environ, {'CODEX_THREAD_ID': 'test'}, clear=True):
        if agent({}) != 'codex' or agent({'--agent': 'gemini'}) != 'gemini':
            fails.append('Codex detection and override')
    for reserved in ('claude', 'gemini'):
        with patch.dict(os.environ, {}, clear=True):
            if agent({'--agent': 'codex'}) in (None, reserved):
                fails.append('Codex exclusion for ' + reserved)
    for name in ('claude', 'gemini', 'codex'):
        if okf_tasks._harness(['art', name + '-only']) != name:
            fails.append(name + '-only tag')

    for name, rc, has in (('disk refusal named', diskspace.REFUSED, 'not enough disk space'),
                          ('rc 1 still reads as a kill', 1, 'killed from outside')):
        line = _build_exit_why('ds2', rc) + ' ' + _build_failed('ds2', rc)
        good = has in line and ('disk' in line) == (rc == diskspace.REFUSED)
        if not good:
            fails.append(name)
        print(('ok   ' if good else 'FAIL ') + f'{name}: {line}')

    def expect(name, text, ok, has=''):
        p = task_state_problem(text, 't')
        good = (p is None) == ok and (not has or has in (p or ''))
        if not good:
            fails.append(name)
        print(('ok   ' if good else 'FAIL ') + f'{name}: {p}')

    fm = lambda s, nl='\n': nl.join(['---', 'type: task', s, 'priority: 4', '---', '', '# t', ''])
    expect('in-progress refused', fm('task_state: in-progress'), False, "'in-progress'")
    expect('in-progress CRLF refused', fm('task_state: in-progress', '\r\n'), False, "'in-progress'")
    expect('quoted in-progress refused', fm("task_state: 'in-progress'"), False, "'in-progress'")
    expect('no state refused', fm('title: t'), False, "'missing'")
    expect('unknown state refused', fm('task_state: finished'), False, "'finished'")
    for s in FINISH_STATES:
        expect(f'{s} merges', fm(f'task_state: {s}'), True)
    expect('done CRLF merges', fm('task_state: done', '\r\n'), True)
    expect('no task file merges', None, True)
    for name, ok in claims_log_checks() + conflict_checks() + suspend_checks() + gate_merge_checks() + gate_rerun_checks() + main_fail_checks() + missing_checks() + preflight_checks() + no_build_pick_checks():
        if not ok:
            fails.append(name)
        print(('ok   ' if ok else 'FAIL ') + name)
    # the real read path (git show <rev>:<task file>, as task_state_gate does): a done task merges, a missing one too
    r = git('show', 'HEAD:.okf/tasks/board-stale-in-progress.md', cwd=paths.CHECKOUT, check=False)
    expect('git-read done task merges', r.stdout if not r.returncode else 'task_state: (not read)', True)
    r = git('show', 'HEAD:.okf/tasks/no-such-task-selftest.md', cwd=paths.CHECKOUT, check=False)
    expect('git-read missing task merges', r.stdout if not r.returncode else None, True)
    sys.exit(f'{len(fails)} selftest failure(s): {", ".join(fails)}' if fails else 0)


def finish(args):
    opts, (slug,) = parse(args, flags=('--no-build',), values=('--force',), positional=1)
    need_main()
    with Lock():
        claims = load(prune_missing=False)
        c = claims.get(slug) or sys.exit(f'no claim {slug}')
        if c.get('parked') and '--force' not in opts:
            sys.exit(f'{slug} is parked (its WIP commit is not a finished task): resume it with '
                     f'`session.py start --task {slug}`, complete it, then finish')
        reg = registered_worktrees()
        is_reg = _norm(c['worktree']) in reg and os.path.isdir(c['worktree'])
        if is_reg:
            dirty = git('status', '--porcelain', '--untracked-files=no', cwd=c['worktree']).stdout.strip()
            if dirty:
                sys.exit(f'{slug}: uncommitted changes in the worktree:\n{dirty}')
        has_branch = branch_exists(c['branch'])
        ahead = git('log', '--oneline', 'HEAD..' + c['branch']).stdout.strip() if has_branch else ''
        already_merged = (not has_branch) or (not ahead and (is_merged_branch(c['branch']) or not is_reg))
        if not ahead and not already_merged:
            sys.exit(f'{slug}: {c["branch"]} has no commits beyond main (nothing to merge; use drop)')
        changed = None                              # files the merge changed in main (None: not known)
        if not already_merged:
            task_state_gate(slug, c)
            if is_reg:
                worker_followups_to_proposed(slug, c)
            suite_gate(slug, c, opts.get('--force'))
            use_wsl_git = _launched_from_wsl()
            before = git('rev-parse', 'HEAD').stdout.strip()
            # the board is generated: a stale copy in main must not block the merge (it is regenerated below)
            git('restore', '--source=HEAD', '--worktree', '--', '.okf/tasks/index.md', check=False, wsl=use_wsl_git)
            r = git('merge', '--no-ff', '--no-edit', c['branch'], check=False, wsl=use_wsl_git)
            if r.returncode:
                bad = [f for f in git('diff', '--name-only', '--diff-filter=U', wsl=use_wsl_git).stdout.split() if f]
                if not bad:
                    sys.exit(f'{slug}: merge refused (nothing merged): main has uncommitted changes in files the branch '
                             f'changes. Ask the user to commit or drop them, then finish again.\n{r.stdout}{r.stderr}')
                if bad and all(f == BOARD for f in bad):
                    regen_board(paths.CHECKOUT)
                    git('add', BOARD, wsl=use_wsl_git)
                    git('commit', '--no-edit', '-q', wsl=use_wsl_git)
                else:
                    git('merge', '--abort', check=False, wsl=use_wsl_git)
                    for f in bad:
                        print(f'REFUSED conflict {f}', file=sys.stderr)
                    sys.exit(f'{slug}: merge conflict in {", ".join(bad) or "?"}: aborted. In the worktree run '
                             f'`git merge main`, resolve, retest, commit, then finish again.\n{r.stdout}{r.stderr}')
            # the board in main: regenerate so it reflects the merged task states
            regen_board(paths.CHECKOUT)
            if git('status', '--porcelain', '--', BOARD, wsl=use_wsl_git).stdout.strip():
                git('commit', '-q', '-m', f'task board after merging {slug}', '--', BOARD, wsl=use_wsl_git)
            d = git('diff', '--name-only', before, 'HEAD', check=False)
            changed = d.stdout.split() if before and not d.returncode else None
        removed = remove_worktree(c)
        if has_branch:
            br = git('branch', '-d', c['branch'], check=False)
            if br.returncode:
                print(f'WARNING: could not delete branch {c["branch"]}: {br.stderr.strip()}', file=sys.stderr)
        del claims[slug]
        claims = {s: v for s, v in claims.items() if os.path.isdir(paths.local_path(v['worktree']))}
        save(claims)
    tail = 'worktree and branch removed' if removed else f'branch removed; leftover folder remains: {c["worktree"]}'
    if already_merged:
        print(f'CLEANED UP {slug} (already merged into main); {tail}')
    else:
        print(f'MERGED {slug} into main; {tail}')
    if '--no-build' in opts:
        return
    import mainbuild
    why = mainbuild.request_reason(changed) if changed is not None else 'build'
    if why:
        rebuild_main()
    else:
        print('main rebuild not needed: the merge changes no build input, scenario or harness '
              '(mainbuild.request_reason; `session.py rebuild` forces one)')


def rebuild_main():
    """Queue a rebuild of main's game and return at once (tools/mainbuild.py: one detached rebuilder builds main's
    latest HEAD into build/.next and swaps it in; merges during its build coalesce into one more build)."""
    import mainbuild
    prev = mainbuild.request()
    print(f'main rebuild queued in the background (last: {mainbuild.describe(prev)}). '
          f'Progress: session.py status; build log {mainbuild.BUILD_LOG}')
    if prev.get('state') in ('failed', 'swap-failed', 'waiting-for-game'):
        print(f"NOTE: the last main rebuild is {prev['state']}; main's previous game is still in place.")


def rebuild(args):
    """Queue a main rebuild (as finish does); --wait runs the rebuilder here instead of in the background."""
    opts, _ = parse(args, flags=('--wait',))
    need_main()
    import mainbuild
    if '--wait' not in opts:
        return rebuild_main()
    os.makedirs(paths.OUT, exist_ok=True)
    with open(mainbuild.PENDING, 'w') as f:
        f.write('wait\n')
    if not mainbuild.serve():
        print('another rebuilder is running; it picks up this request (session.py status)')
    print(f'main build: {mainbuild.describe()}')


def drop(args):
    opts, (slug,) = parse(args, flags=('--force',), positional=1)
    need_main()
    with Lock():
        claims = load(prune_missing=False)
        c = claims.get(slug) or sys.exit(f'no claim {slug}')
        has_branch = branch_exists(c['branch'])
        if has_branch and git('log', '--oneline', 'HEAD..' + c['branch']).stdout.strip() and '--force' not in opts:
            sys.exit(f'{slug}: {c["branch"]} has unmerged commits; pass --force to throw them away')
        removed = remove_worktree(c)
        if has_branch:
            br = git('branch', '-D', c['branch'], check=False)
            if br.returncode:
                print(f'WARNING: could not delete branch {c["branch"]}: {br.stderr.strip()}', file=sys.stderr)
        del claims[slug]
        claims = {s: v for s, v in claims.items() if os.path.isdir(paths.local_path(v['worktree']))}
        save(claims)
    tail = '' if removed else f' (leftover folder remains: {c["worktree"]})'
    print(f'DROPPED {slug}{tail}')


def park(args):
    """Save a stopped worker's task for an immediate resume: commit what is uncommitted in its worktree as a signed
    WIP commit on task/SLUG (SESSION.md is gitignored and stays on disk) and mark the claim parked. The claim stays
    held; the next plain `start` (or `start --task SLUG`) resumes it before claiming new work, with no idle wait."""
    _, (slug,) = parse(args, positional=1)
    need_main()
    with Lock():
        claims = load(prune_missing=False)
        c = claims.get(slug) or sys.exit(f'no claim {slug}')
        wt = paths.local_path(c['worktree'])
        if not os.path.isdir(wt):
            sys.exit(f'{slug}: worktree {wt} is missing; drop the claim instead')
        note = 'nothing uncommitted'
        if git('status', '--porcelain', cwd=wt).stdout.strip():
            git('add', '-A', cwd=wt)
            git('commit', '-q', '-m', f'wip({slug}): parked on the workers stop request', cwd=wt)
            note = 'uncommitted work saved as a WIP commit'
        c['parked'] = time.time()
        save(claims)
    sm = 'SESSION.md present' if os.path.exists(os.path.join(wt, 'SESSION.md')) else 'NO SESSION.md: write one'
    print(f'PARKED {slug}: {note}; {sm}; the next start resumes it')


BOARD = '.okf/tasks/index.md'


def regen_board(repo):
    """Rewrite REPO's task board (BOARD, generated) with REPO's own tools/okf_tasks.py; True when it ran clean.
    Used by finish (main) and by reconcile (a worktree's merge of main, before a gate or at a resume)."""
    return not subprocess.run([sys.executable, os.path.join(repo, 'tools', 'okf_tasks.py')], cwd=repo,
                              capture_output=True).returncode


def reconcile(wt, slug, ref, why='resumed after suspension', wip=True):
    """Merge main (REF) into a worktree's branch: a suspended one (its files were free for other tasks meanwhile;
    WIP: commit an uncommitted answer first) or one about to gate. Returns (note, conflicting files); a conflict is
    aborted, for the session to resolve."""
    if wip and git('status', '--porcelain', cwd=wt).stdout.strip():
        git('add', '-A', cwd=wt)
        git('commit', '-q', '-m', f'wip({slug}): worktree state at resume', cwd=wt)
    if not git('merge-base', '--is-ancestor', ref, 'HEAD', cwd=wt, check=False).returncode:
        return 'already up to date with main', []
    r = git('merge', '--no-edit', '-m', f'Merge main into task/{slug} ({why})', ref, cwd=wt, check=False)
    if not r.returncode:
        return 'main merged into the branch', []
    bad = git('diff', '--name-only', '--diff-filter=U', cwd=wt, check=False).stdout.splitlines()
    # gate-merge-regen-index: the board is generated, so its conflict is never the session's to resolve
    board_ok = BOARD in bad and regen_board(wt)
    if board_ok and bad == [BOARD]:
        git('add', BOARD, cwd=wt)
        git('commit', '--no-edit', '-q', cwd=wt)
        return 'main merged into the branch (board conflict: regenerated it)', []
    git('merge', '--abort', cwd=wt, check=False)
    if board_ok:
        bad = [f for f in bad if f != BOARD]
        return (f'merging main failed (the {BOARD} conflict needs no resolving: after `git merge main` run '
                f'tools/okf_tasks.py and add it): {(r.stdout + r.stderr).strip()}'), bad
    return f'merging main failed: {(r.stdout + r.stderr).strip()}', bad or ['(no file: see the message)']


def print_left_work(wt):
    """What a worker that died mid-task left in WT: nothing is committed, reset or removed here."""
    left = git('--no-optional-locks', 'status', '--porcelain', cwd=wt, check=False).stdout.splitlines()
    print(f'KEPT {len(left)} uncommitted file(s)' + (': ' + ', '.join(l[3:] for l in left[:8]) if left else '')
          + (', ...' if len(left) > 8 else ''))
    lock = git('rev-parse', '--git-path', 'index.lock', cwd=wt, check=False).stdout.strip()
    if lock and os.path.exists(os.path.join(wt, lock)):
        print(f'LEFT LOCK {lock}: the dead session was inside a git command; delete it if no git runs there')


def resume(claims, slug, now, why):
    """Hand an existing claim (parked, suspended or orphaned) to this session; claims are saved by the caller's
    Lock. A suspended one is reconciled with main first, and keeps its mark if that raises."""
    note = None
    by_user = claims[slug].get('suspended') or claims[slug].get('parked')
    if claims[slug].get('suspended'):
        wt = paths.local_path(claims[slug]['worktree'])
        note, bad = reconcile(wt, slug, git('rev-parse', 'HEAD').stdout.strip())
        set_in_progress(wt, slug)                   # no longer needs-user/open: the files are held again
        claims[slug].pop('suspended')
        claims[slug]['reconciled'] = git('rev-parse', 'HEAD', cwd=wt).stdout.strip()
    claims[slug].pop('parked', None)
    worker_run.take(claims[slug], os.environ.get(worker_run.ENV))
    if by_user:                                     # the user stepped in: the count of died workers starts again
        claims[slug].pop('interrupts', None)
    claims[slug]['adopted'] = now
    save(claims)
    print(f'RESUME {slug} ({why}): continue from its SESSION.md')
    if why == GONE:
        print_left_work(paths.local_path(claims[slug]['worktree']))
    if note:
        print(f'RECONCILE {note}')
        if bad:
            print(f'RECONCILE FIRST: in the worktree run `git merge main`, resolve {", ".join(bad)}, then go on')
    print(f'WORKTREE {claims[slug]["worktree"]}')
    print(f'VENV {paths.VENV}')
    print_build_need(claims[slug].get('touches', []), slug in okf_tasks.load())
    print_read_first(slug)
    # the worktree's copy: it may hold the earlier session's progress
    print_task_brief(paths.local_path(claims[slug]['worktree']), slug)


def claim_note(s, c, claims, reg, age):
    """What status and worktrees say about claim c of task s (age: idle hours), '' for one in work."""
    if c.get('creating'):
        note = '  (creating worktree...)'
    elif _norm(c['worktree']) not in reg:
        note = '  (unregistered worktree: run finish or drop)'
    elif released(c, s):
        held = blockers(claims, s)
        note = ('  (suspended, files released: needs-user, see its task file; set task_state: open there to resume)'
                if waits_on_user(c, s) else '  (suspended, answered: '
                + (f'waits for {describe(held)})' if held else 'next start merges main and resumes it)'))
    elif waits_on_user(c, s):
        note = '  (needs-user in its worktree: see its task file)'
    elif c.get('parked'):
        note = '  (parked on a workers stop: next start resumes it)'
    elif c.get('suspended') and blockers(claims, s):
        note = f'  (was suspended, {wt_state(c, s)} now: not resumed while its files are held by {describe(blockers(claims, s))})'
    elif worker_run.interrupted(c):
        note = f'  ({GONE}: next start resumes it)'
    elif age > ORPHAN_H:
        note = '  (orphan: next start resumes it)'
    else:
        note = ''
    return note


def status(args):
    parse(args)
    claims = load()
    reg = registered_worktrees()
    now = time.time()
    mark_suspended(claims, now)                     # in memory only: start saves the marks
    for s, c in sorted(claims.items()):
        age = (now - last_activity(c)) / 3600
        note = claim_note(s, c, claims, reg, age)
        print(f'{s}: {c["worktree"]}  idle {age:.1f} h{note}')
    print(f'{len(claims)} claim(s)')
    if os.name == 'nt':
        import mainbuild
        print(f'main build: {mainbuild.describe()}')
        print(f'baseline: {mainbuild.describe_baseline()}')
        if mainbuild.ds2_present():
            print(f'baseline DS2: {mainbuild.describe_baseline(paths.DS2)}')


def worktrees(args):
    """Every worktree with its size, the largest first, its claim and idle time: the user decides which to drop."""
    parse(args)
    claims, reg, now = load(), registered_worktrees(), time.time()
    mark_suspended(claims, now)                     # in memory only, as status
    held = {_norm(c['worktree']): (s, c) for s, c in claims.items()}
    found = {_norm(w): w for w in diskspace.worktrees()}
    if os.path.isdir(WT_ROOT):                      # folders git no longer lists hold space too
        for e in os.scandir(WT_ROOT):
            if e.is_dir():
                found.setdefault(_norm(e.path), e.path)
    total = 0
    for gb, key, wt in sorted(((diskspace.worktree_size(w), k, w) for k, w in found.items()), reverse=True):
        total += gb
        if key in held:
            s, c = held[key]
            age = (now - last_activity(c)) / 3600
            note = f'{s}  idle {age:.1f} h{claim_note(s, c, claims, reg, age)}'
        else:
            note = 'no claim' + ('' if key in reg else ', not registered with git: a leftover folder')
        print(f'{gb:5.1f} GB  {wt}  {note}')
    print(f'{total:5.1f} GB in {len(found)} worktree(s); {diskspace.free(WT_ROOT):.1f} GB free')


if __name__ == '__main__':
    cmd, rest = (sys.argv[1], sys.argv[2:]) if len(sys.argv) > 1 else ('status', [])
    cmds = {'start': start, 'finish': finish, 'drop': drop, 'park': park, 'status': status, 'rebuild': rebuild,
            'gate': gate, 'worktrees': worktrees, 'preflight': preflight,
            '--selftest': lambda _: selftest()}
    if cmd not in cmds:
        usage(None if cmd in ('-h', '--help') else f'unknown command: {cmd}')
    cmds[cmd](rest)
