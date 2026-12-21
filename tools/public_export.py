"""Public export: a filtered, signed copy of dsport's main for GitHub (.okf/tasks/public-export.md).

dsport keeps tracking its agent files (the worktree workflow needs .okf/, the hooks and the agent notes in every
branch); only this copy leaves the machine. Each commit of main is rewritten without the paths in DROP (files or
folders, at any depth; a folder left empty goes too),
keeping author, committer, dates and message, with its parents mapped, and is signed again with the user's SSH key
(`git commit-tree -S`, user.signingkey from the global config). A commit left with no change is dropped
(filter-branch's --prune-empty). The export is a bare repo (default ROOT/dsport-public.git) that reads dsport's
objects through `objects/info/alternates`; its file `export-map` (source commit, exported commit, exported tree)
lets a rerun sign only new commits. ed25519 signatures are deterministic, so even a re-export from scratch gives
the same hashes: after the first force push, later pushes fast-forward.

Usage: python.exe tools/public_export.py [--out DIR] [--ref main] [--check]
       python.exe tools/public_export.py --selftest
It never pushes: it prints the push command. --check only verifies an existing export (signatures, dropped paths
absent from every commit, tip = source tip minus DROP).
"""
import os
import re
import subprocess
import sys

import paths

DROP = ('art', '.claude', '.codex', '.okf', 'AGENTS.md', 'CLAUDE.md', 'CODEX.md', 'GEMINI.md', '.mcp.json', '.gitignore',
        'patches/ds1/areas')
MAP = 'export-map'
DROPPED = 'export-drop'    # the DROP list the map was made with: another list starts the export over


def dropped(path, drop=DROP):
    """True when PATH (a file or folder, '/'-separated) is a DROP path or inside one."""
    return any(path == d or path.startswith(d + '/') for d in drop)
IDENT = re.compile(rb'^(.*) <(.*)> (\d+ [+-]\d{4})$')


def git(repo, *args, data=None, env=None):
    r = subprocess.run(['git', '-C', repo, *args], input=data, capture_output=True, env=env)
    if r.returncode:
        raise SystemExit(f'git {" ".join(args[:3])} failed: {r.stderr.decode(errors="replace").strip()}')
    return r.stdout


class Objects:
    """One `cat-file --batch` reader and one `mktree -z --batch` writer for the export repo."""

    def __init__(self, repo, drop=DROP):
        self.drop = drop
        self.cat = subprocess.Popen(['git', '-C', repo, 'cat-file', '--batch'], stdin=subprocess.PIPE,
                                    stdout=subprocess.PIPE)
        self.mk = subprocess.Popen(['git', '-C', repo, 'mktree', '-z', '--batch'], stdin=subprocess.PIPE,
                                   stdout=subprocess.PIPE)
        self.trees = {}

    def read(self, sha):
        self.cat.stdin.write(sha.encode() + b'\n')
        self.cat.stdin.flush()
        head = self.cat.stdout.readline().split()
        if len(head) != 3:
            raise SystemExit(f'cannot read object {sha}: {b" ".join(head).decode()}')
        body = self.cat.stdout.read(int(head[2]))
        self.cat.stdout.read(1)
        return head[1].decode(), body

    def filtered_tree(self, tree, path=''):
        """TREE (the folder PATH, '' = the root) without the DROP paths in it: TREE itself when it holds none, None
        when nothing is left. Descends only into folders a DROP path lies under."""
        key = (tree, path)
        if key in self.trees:
            return self.trees[key]
        _, body = self.read(tree)
        entries, changed, i = [], False, 0
        while i < len(body):
            sp, nul = body.index(b' ', i), body.index(b'\0', i)
            mode, name, sha = body[i:sp], body[sp + 1:nul], body[nul + 1:nul + 21].hex()
            i = nul + 21
            sub = path + name.decode('utf-8', 'surrogateescape')
            if dropped(sub, self.drop):
                changed = True
                continue
            if mode == b'40000' and any(d.startswith(sub + '/') for d in self.drop):
                new = self.filtered_tree(sha, sub + '/')
                if new != sha:
                    changed = True
                if new is None:
                    continue
                sha = new
            kind = b'tree' if mode == b'40000' else b'commit' if mode == b'160000' else b'blob'
            entries.append(mode.rjust(6, b'0') + b' ' + kind + b' ' + sha.encode() + b'\t' + name + b'\0')
        if not changed:
            out = tree
        elif not entries and path:
            out = None                                 # an emptied folder goes, as git keeps no empty trees
        else:
            self.mk.stdin.write(b''.join(entries) + b'\0')
            self.mk.stdin.flush()
            out = self.mk.stdout.readline().strip().decode()
        self.trees[key] = out
        return out

    def close(self):
        for p in (self.cat, self.mk):
            p.stdin.close()
            p.wait()


def parse_commit(body):
    """(tree, parents, author, committer, message) of a raw commit; refuses headers commit-tree cannot keep."""
    head, _, msg = body.partition(b'\n\n')
    tree, parents, who = None, [], {}
    for line in head.split(b'\n'):
        if line.startswith(b' '):
            continue                                   # continuation of gpgsig / mergetag
        key, _, val = line.partition(b' ')
        if key == b'tree':
            tree = val.decode()
        elif key == b'parent':
            parents.append(val.decode())
        elif key in (b'author', b'committer'):
            m = IDENT.match(val)
            if not m:
                raise SystemExit(f'unparsed {key.decode()} line: {val!r}')
            who[key] = m.groups()
        elif key not in (b'gpgsig', b'gpgsig-sha256', b'mergetag'):
            raise SystemExit(f'commit header {key.decode()!r} is not kept by commit-tree: extend public_export.py')
    return tree, parents, who[b'author'], who[b'committer'], msg


def commit_env(author, committer):
    env = dict(os.environ)
    for pre, (name, mail, date) in (('AUTHOR', author), ('COMMITTER', committer)):
        env[f'GIT_{pre}_NAME'] = name.decode('utf-8')
        env[f'GIT_{pre}_EMAIL'] = mail.decode('utf-8')
        env[f'GIT_{pre}_DATE'] = date.decode()
    return env


def init_export(out, src):
    if not os.path.isdir(out):
        git(os.path.dirname(out), 'init', '-q', '--bare', '-b', 'main', out)
    objects = os.path.abspath(os.path.join(src, git(src, 'rev-parse', '--git-common-dir').decode().strip(),
                                           'objects'))
    alt = os.path.join(out, 'objects', 'info', 'alternates')
    os.makedirs(os.path.dirname(alt), exist_ok=True)
    with open(alt, 'w', encoding='utf-8', newline='\n') as f:
        f.write(objects.replace('\\', '/') + '\n')


def load_map(out):
    p = os.path.join(out, MAP)
    m = {}
    if os.path.exists(p):
        for line in open(p, encoding='ascii'):
            s, d, t = line.split()
            m[s] = (d, t)
    return m


def export(src, out, ref='main', sign=True, log=print, drop=DROP):
    """Rewrite SRC's REF into OUT's main. Returns (exported tip, commits signed this run, commits dropped).
    A map made with another DROP list (or before the list was recorded) is set aside as export-map.old and the
    export starts over: every commit then gets a new hash, so the next push must be a force push."""
    init_export(out, src)
    want = ''.join(d + '\n' for d in drop)
    mp, dp = os.path.join(out, MAP), os.path.join(out, DROPPED)
    have = open(dp, encoding='utf-8').read() if os.path.exists(dp) else None
    if have != want:
        if os.path.exists(mp):
            os.replace(mp, mp + '.old')
            log(f'DROP list changed: starting the export over (old map kept as {MAP}.old); the next push needs '
                f'--force')
        with open(dp, 'w', encoding='utf-8', newline='\n') as f:
            f.write(want)
    done = load_map(out)
    revs = git(src, 'rev-list', '--reverse', '--topo-order', '--parents', ref).decode().split('\n')
    todo = [line.split() for line in revs if line and line.split()[0] not in done]
    objs, made, pruned = Objects(out, drop), 0, 0
    try:
        with open(os.path.join(out, MAP), 'a', encoding='ascii', newline='\n') as mapf:
            for n, (sha, *_) in enumerate(todo, 1):
                kind, body = objs.read(sha)
                tree, parents, author, committer, msg = parse_commit(body)
                ftree = objs.filtered_tree(tree)
                mapped = list(dict.fromkeys(done[p][0] for p in parents))
                if len(mapped) == 1 and done[parents[0]][1] == ftree:
                    new, pruned = mapped[0], pruned + 1     # nothing left of this commit
                else:
                    args = ['commit-tree'] + (['-S'] if sign else []) + [ftree]
                    for p in mapped:
                        args += ['-p', p]
                    new = git(out, *args, data=msg, env=commit_env(author, committer)).decode().strip()
                    made += 1
                done[sha] = (new, ftree)
                mapf.write(f'{sha} {new} {ftree}\n')
                if n % 250 == 0:
                    mapf.flush()
                    log(f'  {n}/{len(todo)} commits')
    finally:
        objs.close()
    tip = done[git(src, 'rev-parse', ref).decode().strip()][0]
    git(out, 'update-ref', 'refs/heads/main', tip)
    return tip, made, pruned


def check(src, out, ref='main', drop=DROP):
    """Problems with OUT's main (empty list = good): every commit signed (G), no DROP path in any commit, its tip =
    SRC's REF minus DROP."""
    bad = []
    sigs = git(out, 'log', '--format=%G? %h', 'main').decode().split('\n')
    unsigned = [s for s in sigs if s and not s.startswith('G ')]
    if unsigned:
        bad.append(f'{len(unsigned)} commit(s) not signed G: {", ".join(unsigned[:5])}')
    names = git(out, 'log', '--format=', '--name-only', 'main', '--', *drop).decode().split()
    if names:
        bad.append(f'dropped paths still in history: {", ".join(sorted(set(names))[:5])}')
    diff = git(out, 'diff', '--name-only', git(src, 'rev-parse', ref).decode().strip(), 'main').decode().split()
    extra = [f for f in diff if not dropped(f, drop)]
    if extra:
        bad.append(f'tip differs from {ref} outside the dropped paths: {", ".join(extra[:5])}')
    return bad


def selftest():
    import tempfile
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
        src = os.path.join(tmp, 'src')
        os.makedirs(src)
        g = lambda *a: git(src, '-c', 'commit.gpgsign=false', *a).decode().strip()
        g('init', '-q', '-b', 'main')
        g('config', 'user.name', 'T')
        g('config', 'user.email', 't@x')

        def put(path, text, msg, date):
            full = os.path.join(src, path)
            os.makedirs(os.path.dirname(full), exist_ok=True)
            open(full, 'w', newline='\n').write(text)
            g('add', '-A')
            env = dict(os.environ, GIT_AUTHOR_DATE=date, GIT_COMMITTER_DATE=date)
            git(src, '-c', 'commit.gpgsign=false', 'commit', '-q', '-m', msg, env=env)

        put('a.txt', '1\n', 'one', '1700000000 +0000')
        put('CLAUDE.md', 'x\n', 'agent only', '1700000100 +0000')
        put('pat/ds1/areas/n.png', 'n\n', 'areas only', '1700000150 +0000')    # its folders empty out: pruned
        put('.okf/t.md', 'kept\n', 'okf', '1700000200 +0000')
        g('branch', 'side')
        put('a.txt', '2\n', 'main two', '1700000300 +0000')
        g('checkout', '-q', 'side')
        put('art/p.png', 'png\n', 'side art', '1700000400 +0000')
        put('b.txt', 'b\n', 'side b', '1700000500 +0000')
        g('checkout', '-q', 'main')
        git(src, '-c', 'commit.gpgsign=false', 'merge', '-q', '--no-edit', '-m', 'merge side', 'side',
            env=dict(os.environ, GIT_AUTHOR_DATE='1700000600 +0000', GIT_COMMITTER_DATE='1700000600 +0000'))
        put('pat/ds1/keep.txt', 'k\n', 'pat', '1700000650 +0000')               # kept beside the dropped folder
        put('pat/ds1/areas/n.png', 'n2\n', 'areas change', '1700000660 +0000')
        put('.gitignore', 'build/\n', 'ignore', '1700000700 +0000')

        drop = ('art', 'CLAUDE.md', '.gitignore', 'pat/ds1/areas')
        run = lambda o, d=drop: export(src, o, sign=False, log=lambda s: None, drop=d)
        out = os.path.join(tmp, 'pub.git')
        tip, made, pruned = run(out)
        subjects = git(out, 'log', '--format=%s', 'main').decode().split('\n')[:-1]
        errs = []
        if (made, pruned) != (6, 5):
            errs.append(f'made/pruned {made}/{pruned}, want 6/5')
        if subjects != ['pat', 'merge side', 'side b', 'main two', 'okf', 'one']:
            errs.append(f'subjects {subjects}')
        files = git(out, 'ls-tree', '-r', '--name-only', 'main').decode().split()
        if files != ['.okf/t.md', 'a.txt', 'b.txt', 'pat/ds1/keep.txt']:
            errs.append(f'tip files {files}')
        if git(out, 'log', '-1', '--format=%an %ae %ad', '--date=raw', 'main~1^2').decode().strip() \
                != 'T t@x 1700000500 +0000':
            errs.append('author or date not kept')
        bad = [b for b in check(src, out, drop=drop) if 'not signed' not in b]    # the selftest does not sign
        if bad:
            errs.append(f'check: {bad}')
        if run(out) != (tip, 0, 0):
            errs.append('rerun was not a no-op')
        again = os.path.join(tmp, 'pub2.git')
        if run(again)[0] != tip:
            errs.append('re-export from scratch gave another tip')
        put('c.txt', 'c\n', 'new', '1700000800 +0000')
        t2, made2, _ = run(out)
        if made2 != 1 or git(out, 'rev-parse', 'main~1').decode().strip() != tip:
            errs.append('incremental run did not add exactly one commit on top')
        more = drop + ('.okf',)
        t3, made3, _ = run(out, more)
        files = git(out, 'ls-tree', '-r', '--name-only', 'main').decode().split()
        if not os.path.exists(os.path.join(out, MAP + '.old')) or made3 != 6 or '.okf/t.md' in files:
            errs.append(f'a changed DROP list did not start over: made {made3}, files {files}')
        if run(out, more) != (t3, 0, 0):
            errs.append('rerun after the DROP change was not a no-op')
        for e in errs:
            print('FAIL', e)
        print('public_export selftest:', 'FAIL' if errs else 'ok')
        return 1 if errs else 0


def main(argv):
    if argv == ['--selftest']:
        return selftest()
    import argparse
    ap = argparse.ArgumentParser(description=__doc__.split('\n\n')[0])
    ap.add_argument('--out', default=os.path.join(paths.ROOT, 'dsport-public.git'))
    ap.add_argument('--ref', default='main')
    ap.add_argument('--check', action='store_true', help='only verify an existing export')
    a = ap.parse_args(argv)
    out = os.path.abspath(a.out)
    if not a.check:
        tip, made, pruned = export(paths.MAIN, out, a.ref)
        print(f'EXPORTED {a.ref} -> {out} main {tip[:12]} ({made} commit(s) signed now, {pruned} left empty and '
              f'dropped)')
    bad = check(paths.MAIN, out, a.ref)
    for b in bad:
        print('CHECK FAIL', b)
    if bad:
        return 1
    print('CHECK ok: every commit signed, no dropped path in history, tip = source minus dropped paths')
    remote = subprocess.run(['git', '-C', out, 'remote', 'get-url', 'origin'], capture_output=True, text=True)
    if remote.returncode:
        print(f'PUSH (first time): git -C "{out}" remote add origin <github url>; '
              f'git -C "{out}" push --force origin main')
    else:
        print(f'PUSH: git -C "{out}" push origin main   (--force only for the first push over the old history)')
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
