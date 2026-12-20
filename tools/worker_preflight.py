"""Checks before a paid worker session starts (worker-automated-preflight, 2026-12-17): a ready task's fields and
`reads:` pages, and whether `session.py start` can make (or hand back) its worktree. No model is involved.

session.py runs claim_problems() / resume_problems() for an unattended worker's start, dry run included, and passes over a task that has any
(`PREFLIGHT <slug> refused: ...` on stderr; workers.py logs the line). `session.py preflight [SLUG]` prints them for
every ready task. An interactive start is never refused. Selftest: tools/session.py --selftest.
"""
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import okf_tasks
import paths

REQUIRED = ('title',)            # without these a worker cannot tell what the task is: refused
EXPECTED = ('description', 'priority', 'size', 'touches')   # missing: a note, the defaults stand (adjust-not-refuse)
SIZES = ('S', 'M', 'L')


def _split(text):
    m = re.match(r'---\r?\n(.*?)\r?\n---[ \t]*(?:\r?\n(.*))?$', text, re.S)
    if not m:
        return None, None, None
    return m, dict(re.findall(r'(?m)^([a-z_]+):[ \t]*(.*?)[ \t]*\r?$', m.group(1))), m.group(2) or ''


def field_problems(text, exists=None):
    """What stops a worker from working on a ready task file's TEXT: no frontmatter, frontmatter that does not
    parse, no title, or a body that says nothing to do. Anything a default covers is a note (field_notes), not a
    refusal (adjust-not-refuse, 2026-12-19: a worker passed over a task for its `size:` or a moved `reads:` page)."""
    m, fm, body = _split(text)
    if not m:
        return ['no frontmatter']
    out = [f'no `{k}:`' for k in REQUIRED if not okf_tasks._scalar(fm.get(k, ''))]
    out += [f'line {n}: {msg}' for n, msg in okf_tasks.yaml_issues(m.group(1)) + okf_tasks.int_issues(m.group(1))]
    if not re.sub(r'(?m)^#.*$', '', body).strip():
        out.append('the body says nothing to do')
    return out


def field_notes(text, exists):
    """What is off in a ready task file's TEXT but has a default: a missing description, priority, size or touches
    (no touches counts as needing a build), a size not S/M/L (taken as M), a `reads:` page that cannot be opened
    (start prints it as MISSING). EXISTS(read path) -> why a `reads:` page cannot be opened, or None."""
    m, fm, _ = _split(text)
    if not m:
        return []
    out = [f'no `{k}:`' for k in EXPECTED if not okf_tasks._scalar(fm.get(k, ''))]
    size = okf_tasks._scalar(fm.get('size', ''))
    if size and size not in SIZES:
        out.append(f'size: {size!r} is not one of {", ".join(SIZES)}: taken as M')
    for r in okf_tasks._list(fm.get('reads', '[]')):
        why = exists(r)
        if why:
            out.append(f'reads: {r} {why}: skipped')
    return out


def read_problem(entry, git):
    """Why the worktree will not hold a `reads:` page (or its line), or None. A relative path must be committed."""
    p, line = okf_tasks.read_path(entry)
    if not os.path.isfile(p):
        return 'does not exist'
    if not os.path.isabs(re.sub(r':\d+$', '', entry.strip())):
        rel = os.path.relpath(p, okf_tasks.REPO).replace(os.sep, '/')
        if git('cat-file', '-e', 'HEAD:' + rel, check=False).returncode:
            return 'is not committed, so a new worktree lacks it'
    if line is not None:
        with open(p, encoding='utf-8', errors='replace') as f:
            n = sum(1 for _ in f)
        if not 1 <= line <= n:
            return f'has only {n} lines'
    return None


def claim_problems(slug, wt, registered, git):
    """A task no session holds: its file, then what would stop `git worktree add`. WT: its worktree path to be."""
    rel = f'.okf/tasks/{slug}.md'
    r = git('show', 'HEAD:' + rel, check=False)
    if r.returncode:
        return [f'{rel} is not committed, so a new worktree lacks it']
    out = field_problems(r.stdout)
    if registered:
        out.append(f'{wt} is a worktree already but no session claims it')
    elif os.path.exists(wt) and (not os.path.isdir(wt) or os.listdir(wt)):      # start removes an empty folder itself
        out.append(f'{wt} exists but is not a worktree')
    if git('rev-parse', '--verify', '--quiet', f'refs/heads/task/{slug}', check=False).returncode == 0:
        out.append(f'branch task/{slug} exists already')
    if not os.path.isfile(paths.VENV):
        out.append(f'no Python at {paths.VENV}')
    return out


def claim_notes(slug, git):
    """field_notes of SLUG's committed task file (empty when it is not committed: claim_problems says so)."""
    r = git('show', f'HEAD:.okf/tasks/{slug}.md', check=False)
    return [] if r.returncode else field_notes(r.stdout, lambda e: read_problem(e, git))


def resume_problems(slug, claim, git):
    """A held task about to be handed to a new session: is its worktree usable? Its task file's fields are not
    checked: the session may be half way through editing them. A detached HEAD (a rebase cut short) passes."""
    wt = paths.local_path(claim['worktree'])
    if not os.path.isdir(wt):
        return [f'{wt} is gone']
    r = git('rev-parse', '--abbrev-ref', 'HEAD', cwd=wt, check=False)
    if r.returncode:
        return [f'git cannot read {wt}: {(r.stderr.strip().splitlines() or ["?"])[-1]}']
    out, branch = [], claim.get('branch') or 'task/' + slug
    if r.stdout.strip() not in (branch, 'HEAD'):
        out.append(f'{wt} is on branch {r.stdout.strip()}, not {branch}')
    if not any(os.path.isfile(os.path.join(wt, f)) for f in (f'.okf/tasks/{slug}.md', 'SESSION.md')):
        out.append(f'{wt} has no task file and no SESSION.md')
    return out
