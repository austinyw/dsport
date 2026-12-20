"""Claude Code hooks that enforce CLAUDE.md's worktree and signing rules.

Registered in .claude/settings.json (Claude Code only; Gemini does not read it):
  claude_guard.py pre   PreToolUse on Bash|PowerShell: exit 2 blocks a cd / Set-Location / pushd / chdir
                        command, any commit that turns signing off, and a visible game launch (gemrb.exe or a
                        .lnk run directly, Start-Process / Invoke-Item / start / startfile on one; allowed with
                        SDL_VIDEODRIVER=dummy or DSPORT_VISIBLE=1 in the environment), and a taskkill /PID /
                        Stop-Process -Id / kill whose target tree runs session.py, build_game.py, build_ds2.py or
                        harness.py in another checkout than the hook's cwd (read from the PEB). For a headless worker
                        (CLAUDE_HEADLESS_WORKER=1) once work/workers.stop exists in the main checkout, it also
                        blocks builds, suites and renders and tells the session to save WIP and end.
  claude_guard.py post  PostToolUse on Bash|PowerShell (and, in a headless worker only, Read|Edit|Write|Grep|Glob:
                        the count comes from the transcript, so any hook call catches up): after `session.py start` prints WORKTREE <path>, tells
                        Claude to call EnterWorktree with that path. For a headless worker (workers.py sets
                        CLAUDE_WORKER_MAX_TURNS and CLAUDE_WORKER_ROLE), it counts the session's turns from its
                        transcript and adds a note at TURNS_WARN and TURNS_LAST turns left (save WIP, park).
Doc nudges (added context, never a block; each key once per session, state in %TEMP%/claude_guard/<session>.json):
  pre on Read|Grep|Glob and shell calls that touch GemRB source (gemrb-wt/<wt>/gemrb or gemrb/gemrb: core,
      plugins, GUIScripts): grep gemrb-facts.md, plus the dsport concept when one exists (CONCEPTS).
      Once per session, once more per concept.
  post (PostToolUse and PostToolUseFailure) on harness.py / build_game.py / build_ds2.py whose output has
      FAIL / Traceback / error lines: up to three matching pitfalls.md entries (tools/kb.py matcher).
  claude_guard.py --selftest
"""
import json, os, re, sys, tempfile, time

CD_WORDS = {'cd', 'chdir', 'pushd', 'popd', 'set-location', 'sl', 'push-location', 'pop-location'}
UNSIGNED = re.compile(r'--no-gpg-sign|commit\.gpgsign\s*=\s*(false|0|no|off)\b', re.I)

CD_MSG = ('Blocked by tools/hooks/claude_guard.py: never cd / Set-Location (CLAUDE.md, "Commands in a worktree"). '
          'The shell keeps its cwd between calls. Run from the worktree root with paths relative to it, '
          'absolute paths for anything outside it, `git -C <dir>` for git elsewhere. To enter or leave a '
          'worktree use EnterWorktree / ExitWorktree.')
SIGN_MSG = ('Blocked by tools/hooks/claude_guard.py: commits must be signed (CLAUDE.md, "Commit signing"). '
            'If signing fails, check the ssh-agent service and ask the user; never commit unsigned.')


def strip_literals(cmd):
    """Drop heredoc bodies and quoted strings so text inside them (commit messages) is not read as commands."""
    out, lines, i = [], cmd.split('\n'), 0
    while i < len(lines):
        line = lines[i]
        out.append(line)
        m = re.search(r"<<-?\s*['\"]?(\w+)['\"]?", line)
        if m:
            end = m.group(1)
            i += 1
            while i < len(lines) and lines[i].strip() != end:
                i += 1
        i += 1
    text = '\n'.join(out)
    text = re.sub(r"@'.*?\n'@", "''", text, flags=re.S)       # PowerShell here-strings
    text = re.sub(r'@".*?\n"@', "''", text, flags=re.S)
    text = re.sub(r"'[^']*'", "''", text)
    text = re.sub(r'"(?:[^"\\`]|[\\`].)*"', "''", text, flags=re.S)
    return text


def has_cd(cmd):
    for seg in re.split(r'[;&|\n(){}]', strip_literals(cmd)):
        words = seg.split()
        if words and words[0].lower() in CD_WORDS:
            return True
    return False


LONG_JOB = re.compile(r'\b(harness|build_game|build_ds2|gemrb_build|mainbuild)\.py\b|\bblender(\.exe)?\b', re.I)
STOP_MSG = ('Blocked by tools/hooks/claude_guard.py: the user asked workers to stop (work/workers.stop exists in the '
            'main checkout), so builds, test runs and renders are refused; a run that just died was killed for this '
            'reason, not by your change. Do not retry it. Save your work and end now: 1) write SESSION.md in the '
            'worktree root (what is done, what the last run showed, the exact next step); 2) stop your background '
            'tasks (TaskStop); 3) end the session with outcome `parked`: workers.py then commits the uncommitted work '
            'as a WIP commit and parks the claim, and the next start resumes it from SESSION.md. Do NOT run '
            'session.py finish, drop or park.')


def main_checkout():
    root = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    return re.split(r'[\\/]\.claude[\\/]worktrees[\\/]', root)[0]     # a worktree's copy points at main too


def stop_requested(env=None):
    """A headless worker (workers.py sets CLAUDE_HEADLESS_WORKER) after the user created work/workers.stop."""
    env = os.environ if env is None else env
    return env.get('CLAUDE_HEADLESS_WORKER') == '1' and \
        os.path.exists(os.path.join(main_checkout(), 'work', 'workers.stop'))


# A game started outside harness.py shows on the user's desktop (fullscreen with the player defaults) and plays
# its music through the speakers (user report 2026-12-10: installer-player-defaults ran Start-Process on its
# .lnk). harness.py runs hidden; DSPORT_VISIBLE=1 in the user's own environment allows a visible run.
LAUNCHERS = {'start-process', 'saps', 'start', 'invoke-item', 'ii', 'explorer', 'explorer.exe'}
GAME_TARGET = re.compile(r'gemrb(\.exe)?\b|\.lnk\b', re.I)
GAME_EXE = re.compile(r'(^|[\\/])gemrb(\.exe)?$|\.lnk$', re.I)
WINDOWLESS = re.compile(r'SDL_VIDEODRIVER\W+(dummy|offscreen)', re.I)
VISIBLE_MSG = ('Blocked by tools/hooks/claude_guard.py: this starts GemRB (or a game launcher) on the user\'s '
               'desktop. It opens fullscreen and plays music through the speakers. Agents never show the game: '
               'use tools/harness.py (hidden desktop or dummy video), or run gemrb.exe with SDL_VIDEODRIVER=dummy '
               'and SDL_RENDER_DRIVER=software. To check a launcher or shortcut for real, list the command for the '
               'user to run (needs-user) instead.')


def split_commands(text):
    """Split on ; | && || and newlines outside quotes (a quoted grep pattern like "a\\|gemrb" is one argument)."""
    segs, cur, quote, i = [], [], None, 0
    while i < len(text):
        c = text[i]
        if c == '\\' and quote != "'":  # bash: \" and \| are escaped, except inside '...'
            cur.append(text[i:i + 2])
            i += 2
            continue
        if quote:
            quote = None if c == quote else quote
        elif c in '"\'':
            quote = c
        elif c in ';|\n' or text.startswith('&&', i):
            segs.append(''.join(cur))
            cur = []
            i += 2 if text.startswith(('&&', '||'), i) else 1
            continue
        cur.append(c)
        i += 1
    segs.append(''.join(cur))
    return segs


# NAME=value before a command is a shell assignment (alone, or an env prefix): the command is what follows it
ASSIGNMENT = re.compile(r'''[A-Za-z_]\w*=("[^"]*"|'[^']*'|\S*)\s*''')


def launches_game(cmd, env=None, powershell=False):
    """True for a command that starts gemrb.exe or a .lnk / gemrb launcher where the user can see it.

    powershell: a quoted string at the start of a statement is printed, not run, unless & or . stands before it.
    Bash runs it, so leave this False when the shell is not known."""
    env = os.environ if env is None else env
    if env.get('DSPORT_VISIBLE') == '1' or WINDOWLESS.search(cmd):
        return False
    # heredoc bodies and here-strings (commit messages) are text, not commands; quotes stay (paths are quoted)
    text = re.sub(r"<<-?\s*['\"]?(\w+)['\"]?.*?\n\1[ \t]*(\n|$)", '\n', cmd, flags=re.S)
    text = re.sub(r"@'.*?\n'@|@\".*?\n\"@", "''", text, flags=re.S)
    for seg in split_commands(text):
        lead = re.match(r'(?:[&({\s]|\.\s)*', seg).group()   # & and . are the call operators
        s = seg[len(lead):].strip()
        while m := ASSIGNMENT.match(s):
            s = s[m.end():]
        m = re.match(r'''"([^"]*)"|'([^']*)'|(\S+)''', s)
        if not m:
            continue
        if powershell and s[0] in '"\'' and not re.search(r'[&.]', lead):
            # printed; only a $(...) inside a double-quoted string still runs
            if s[0] == '"' and any(launches_game(sub, env, True) for sub in s.split('$(')[1:]):
                return True
            continue
        first = next(g for g in m.groups() if g is not None).rstrip(')}"\'').lower()
        if GAME_EXE.search(first):
            return True
        if first in LAUNCHERS and GAME_TARGET.search(s):
            return True
        if first in ('cmd', 'cmd.exe') and re.search(r'/c\s+start\b', s, re.I) and GAME_TARGET.search(s):
            return True
        if re.search(r'\bstartfile\b', s) and GAME_TARGET.search(s):
            return True
    return False


# 2026-12-19 (guard-kill-other-worktree): a session took another worktree's slugless `session.py gate --build` in
# the process list for its own and ran `taskkill /T /F` on it. A kill whose target tree holds a gate, build or
# suite of a different checkout is refused. Targets are read from the process itself (PEB: cwd and command line);
# anything unreadable is let through.
KILL_CMD = re.compile(r'\b(taskkill|stop-process|spps|kill)\b', re.I)
GUARDED_SCRIPT = re.compile(r'\b(session|build_game|build_ds2|harness)\.py\b', re.I)
KILL_MSG = ('Blocked by tools/hooks/claude_guard.py: this kills {what} (pid {pid}) of another checkout, {other}, '
            'not of this one ({own}). Another session owns it; killing it fails that session\'s gate or build with '
            'no message (pitfalls.md, gate-build-silent-exit). Kill only the pid your own gate or build printed '
            '(`GATE <slug>: pid N in <worktree>`), or a task id you started (TaskStop).')


def kill_targets(cmd):
    """Pids named by taskkill /PID N, Stop-Process [-Id] N[,M] or kill N in CMD (literal numbers only)."""
    pids = []
    for seg in split_commands(strip_literals(cmd)):
        words = seg.split()
        if not words:
            continue
        verb = words[0].lstrip('&(').lower()
        verb = re.sub(r'\.exe$', '', verb)
        if verb == 'taskkill':
            for i, w in enumerate(words[:-1]):
                if w.lower() in ('/pid', '-pid'):
                    pids += [int(p) for p in re.findall(r'\d+', words[i + 1])]
        elif verb in ('stop-process', 'spps', 'kill'):
            rest = ' '.join(words[1:])
            rest = re.sub(r'-(name|processname|inputobject)\s+\S+', ' ', rest, flags=re.I)
            for m in re.finditer(r'(?:^|\s)(?:-id\s+)?(\d+(?:\s*,\s*\d+)*)\b', rest, re.I):
                pids += [int(p) for p in re.findall(r'\d+', m.group(1))]
    return pids


def process_tree():
    """{pid: (parent, exe)} from a Toolhelp snapshot; {} off Windows or on failure."""
    if os.name != 'nt':
        return {}
    import ctypes
    from ctypes import wintypes

    class Entry(ctypes.Structure):          # PROCESSENTRY32W
        _fields_ = [('size', wintypes.DWORD), ('usage', wintypes.DWORD), ('pid', wintypes.DWORD),
                    ('heap', ctypes.c_void_p), ('module', wintypes.DWORD), ('threads', wintypes.DWORD),
                    ('parent', wintypes.DWORD), ('pri', ctypes.c_long), ('flags', wintypes.DWORD),
                    ('exe', ctypes.c_wchar * 260)]
    k = ctypes.WinDLL('kernel32', use_last_error=True)
    k.CreateToolhelp32Snapshot.restype = wintypes.HANDLE
    k.CreateToolhelp32Snapshot.argtypes = (wintypes.DWORD, wintypes.DWORD)
    k.Process32FirstW.argtypes = k.Process32NextW.argtypes = (wintypes.HANDLE, ctypes.POINTER(Entry))
    k.CloseHandle.argtypes = (wintypes.HANDLE,)
    h = k.CreateToolhelp32Snapshot(2, 0)             # TH32CS_SNAPPROCESS
    if h in (None, wintypes.HANDLE(-1).value):
        return {}
    out, e = {}, Entry(size=ctypes.sizeof(Entry))
    try:
        more = k.Process32FirstW(h, ctypes.byref(e))
        while more:
            out[e.pid] = (e.parent, e.exe)
            more = k.Process32NextW(h, ctypes.byref(e))
    finally:
        k.CloseHandle(h)
    return out


def process_params(pid):
    """(cwd, command line) of a 64-bit process, read from its PEB; None when it cannot be read."""
    if os.name != 'nt' or sys.maxsize <= 2 ** 32:
        return None
    import ctypes
    from ctypes import wintypes
    k = ctypes.WinDLL('kernel32', use_last_error=True)
    nt = ctypes.WinDLL('ntdll')
    k.OpenProcess.restype = wintypes.HANDLE
    k.OpenProcess.argtypes = (wintypes.DWORD, wintypes.BOOL, wintypes.DWORD)
    k.ReadProcessMemory.argtypes = (wintypes.HANDLE, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_size_t,
                                    ctypes.POINTER(ctypes.c_size_t))
    k.CloseHandle.argtypes = (wintypes.HANDLE,)
    h = k.OpenProcess(0x0400 | 0x0010, False, pid)   # PROCESS_QUERY_INFORMATION | PROCESS_VM_READ
    if not h:
        return None
    try:
        pbi = (ctypes.c_void_p * 6)()                 # PROCESS_BASIC_INFORMATION; [1] = PebBaseAddress
        if nt.NtQueryInformationProcess(wintypes.HANDLE(h), 0, ctypes.byref(pbi), ctypes.sizeof(pbi), None) != 0:
            return None

        def read(addr, size):
            buf, got = ctypes.create_string_buffer(size), ctypes.c_size_t()
            if not addr or not k.ReadProcessMemory(h, ctypes.c_void_p(addr), buf, size, ctypes.byref(got)):
                raise OSError
            return buf.raw

        def ustr(base, off):                          # UNICODE_STRING: Length u16, pad, Buffer at +8
            raw = read(base + off, 16)
            n, buf = int.from_bytes(raw[:2], 'little'), int.from_bytes(raw[8:], 'little')
            return read(buf, n).decode('utf-16-le', 'replace') if n else ''
        params = int.from_bytes(read(pbi[1] + 0x20, 8), 'little')   # PEB.ProcessParameters
        return ustr(params, 0x38), ustr(params, 0x70)    # CurrentDirectory.DosPath, CommandLine
    except OSError:
        return None
    finally:
        k.CloseHandle(h)


def checkout_of(path):
    """The git checkout (main or worktree: the nearest folder holding .git) that PATH lies in, or None."""
    if not path:
        return None
    p = os.path.normcase(os.path.abspath(path))
    while True:
        if os.path.exists(os.path.join(p, '.git')):
            return p
        up = os.path.dirname(p)
        if up == p:
            return None
        p = up


def foreign_job(cmdline, cwd, own):
    """The other checkout a guarded python job (session/build/harness .py) runs in, or None."""
    if not GUARDED_SCRIPT.search(cmdline or ''):
        return None
    places = [cwd]
    for m in re.finditer(r'"([^"]*)"|(\S+)', cmdline):
        arg = m.group(1) if m.group(1) is not None else m.group(2)
        if GUARDED_SCRIPT.search(arg) and os.path.isabs(arg):
            places.append(arg)
    for place in places:
        other = checkout_of(place)
        if other and other != own:
            return other
    return None


def check_kill(cmd, cwd):
    """A block message when CMD kills a process tree holding another checkout's gate, build or suite."""
    if not KILL_CMD.search(cmd):
        return None
    pids = kill_targets(cmd)
    own = checkout_of(cwd or os.getcwd())
    if not pids or not own:
        return None
    tree = process_tree()
    kids = {}
    for pid, (parent, _) in tree.items():
        if pid != parent:
            kids.setdefault(parent, []).append(pid)
    for target in pids:
        todo, seen = [target], set()
        while todo:
            pid = todo.pop()
            if pid in seen:
                continue
            seen.add(pid)
            todo += kids.get(pid, [])
            exe = (tree.get(pid) or (0, ''))[1].lower()
            if pid != target and not exe.startswith('python'):
                continue
            got = process_params(pid)
            if not got:
                continue
            other = foreign_job(got[1], got[0], own)
            if other:
                what = GUARDED_SCRIPT.search(got[1]).group(0)
                what = f'a {what} job' + ('' if pid == target else f' under it (pid {pid})')
                return KILL_MSG.format(what=what, pid=target, other=other, own=own)
    return None


def check_pre(cmd, stopping=False, env=None, powershell=False, cwd=None):
    """Return a block message, or None to allow."""
    if has_cd(cmd):
        return CD_MSG
    if UNSIGNED.search(strip_literals(cmd)):
        return SIGN_MSG
    if launches_game(cmd, env, powershell):
        return VISIBLE_MSG
    if stopping and LONG_JOB.search(cmd):
        return STOP_MSG
    try:   # an unreadable process list never blocks
        return check_kill(cmd, cwd)
    except Exception:
        return None


def strings(obj):
    if isinstance(obj, str):
        yield obj
    elif isinstance(obj, dict):
        for v in obj.values():
            yield from strings(v)
    elif isinstance(obj, list):
        for v in obj:
            yield from strings(v)


def check_post(cmd, response):
    """Return context to add after `session.py start`, or None."""
    if not re.search(r'session\.py\W+start\b', cmd) or '--dry-run' in cmd:
        return None
    for s in strings(response):
        m = re.search(r'^WORKTREE (.+?)\s*$', s, re.M)
        if m:
            return (f'session.py start claimed a worktree. Call EnterWorktree with path = "{m.group(1)}" now, '
                    'before any other command (CLAUDE.md, "Entering a worktree"). Never cd into it.')
    return None


# --- doc nudges (never block; once per session per key) -------------------------------------------------

TOOLS = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
GEMRB_SRC = re.compile(r'''(?:gemrb-wt[\\/]+[^\\/\s'"]+|gemrb)[\\/]+gemrb[\\/]+(core|plugins|GUIScripts)'''
                       r'''(?:[\\/]+([^\\/\s'"*?]+))?''', re.I)
# GemRB source folder -> dsport concept to read with gemrb-facts.md. The per-folder GemRB bundle page was
# dropped (docs-hook-nudges-recount, 2026-12-04): read after 1 of 50 nudges; the facts grep after 12.
CONCEPTS = {'core/gamescript': '.okf/engine/gemrb-script-execution.md'}
FACTS = '.okf/engine/gemrb-facts.md'
RUN_TOOL = re.compile(r'\b(harness|build_game|build_ds2)\.py\b')
FAIL_LINE = re.compile(r'^\s*(FAIL\b.*|Traceback .*|.*\b(?:\w+Error|ERROR|error):.*)$', re.M)
FAIL_NAME = re.compile(r'^\s*FAIL(?:\s*\[[^\]]*\])?\s+([\w.-]+)', re.M)


def source_nudge(text):
    """(key, context) for a call that touches GemRB source, or None. Keyed by concept: the facts hint shows
    once per session, plus once more for a folder with its own dsport concept."""
    m = GEMRB_SRC.search(text or '')
    if not m:
        return None
    concept = CONCEPTS.get((m.group(1) + '/' + (m.group(2) or '')).lower())
    msg = (f'Before reading more of this C++: Grep {FACTS} for the symbol or file (facts already read from this '
           f'source; our binary is 0.9.5, so confirm details in the ship tree).')
    if concept:
        msg += f' Also Read the dsport concept for it: {concept}.'
    return 'src:' + (concept or 'facts'), msg


def pitfall_hits(names, err_lines):
    """Up to three (path:line, first sentence) pitfalls matching the failing names and error lines."""
    sys.path.insert(0, TOOLS)
    import kb
    queries = [[n] for n in names]
    toks = []
    for line in err_lines:
        for w in re.findall(r'[A-Za-z_][\w.-]{4,}', line):
            if w.lower() not in kb.STOP and w.lower() not in ('error', 'traceback', 'failed', 'report') \
                    and w not in toks:
                toks.append(w)
    if toks:
        queries.append(toks[:8])
    out = []
    for q in queries:
        hits, _ = kb.search(q, srcs=('pitfalls',), n=0)
        for _, _, path, line, _, snip in hits:
            ref = f'{os.path.relpath(path, kb.paths.CHECKOUT)}:{line}'.replace('\\', '/')
            if ref not in [r for r, _ in out]:
                first = re.split(r'(?<=[.:])\s', snip.lstrip('- '), maxsplit=1)[0]
                out.append((ref, first))
    return out[:3]


REDIRECT = re.compile(r'''(?:(?<![\w&])[*\d]?>>?|\bTee-Object\s+(?:-(?:File)?Path\s+)?|\btee\s+(?:-a\s+)?)\s*["']?([^\s"'|;&<>]+)''')


def redirected_tail(cmd, cwd, n=200):
    """Last n lines of the files a harness / build command redirects its output into (workers are told to
    send long output to a file and read its tail, so the console text the hook sees has no FAIL lines)."""
    if not RUN_TOOL.search(cmd or ''):
        return ''
    out = []
    for target in REDIRECT.findall(cmd):
        if target.lower() in ('$null', 'nul', '/dev/null') or target.startswith(('$', '&')):
            continue
        p = target if os.path.isabs(target) else os.path.join(cwd or os.getcwd(), target)
        try:
            with open(p, encoding='utf-8', errors='replace') as f:
                out += f.read().splitlines()[-n:]
        except OSError:
            pass
    return '\n'.join(out)


def run_nudge(cmd, text):
    """[(key, context)] for a failing harness / build run with matching pitfalls, else []."""
    if not RUN_TOOL.search(cmd or ''):
        return []
    errs = FAIL_LINE.findall(text or '')
    if not errs:
        return []
    names = list(dict.fromkeys(FAIL_NAME.findall(text)))[:4]
    hits = pitfall_hits(names, errs[:6])
    return [('pit:' + ref, f'Known pitfall that may match this failure: {ref}: {first}') for ref, first in hits]


def seen_filter(session, items):
    """Keep (key, msg) items not yet shown in this session; record them."""
    if not items:
        return []
    d = os.path.join(tempfile.gettempdir(), 'claude_guard')
    p = os.path.join(d, re.sub(r'[^\w-]', '_', session or 'nosession') + '.json')
    try:
        seen = set(json.load(open(p, encoding='utf-8')))
    except (OSError, ValueError):
        seen = set()
    new = [(k, m) for k, m in items if k not in seen]
    if new:
        os.makedirs(d, exist_ok=True)
        with open(p, 'w', encoding='utf-8') as f:
            json.dump(sorted(seen | {k for k, _ in new}), f)
    return new


# --- turn budget (headless workers only) ------------------------------------------------------------------
# `claude -p --max-turns N` kills a session at N turns without telling the model how many it has used, and a
# killed session leaves no closing lines (summary.log ERROR, 151 turns, three times by 2026-12-04). A turn is
# one assistant message that calls tools (the stream-json num_turns matched this on those logs), so parallel
# calls in one message count once. Across wake-ups the transcript count only grows: it errs early, not late.
TURNS_WARN, TURNS_LAST = 40, 15     # turns left at the first and the final note


def count_turns(session, transcript):
    """Assistant messages with a tool_use in the transcript, read incrementally (offset kept in %TEMP%)."""
    p = os.path.join(tempfile.gettempdir(), 'claude_guard', re.sub(r'[^\w-]', '_', session or 'nosession') + '.turns.json')
    try:
        st = json.load(open(p, encoding='utf-8'))
    except (OSError, ValueError):
        st = {}
    if st.get('path') != transcript:
        st = {'path': transcript, 'offset': 0, 'turns': 0, 'ids': []}
    with open(transcript, 'rb') as f:
        f.seek(st['offset'])
        data = f.read()
    end = data.rfind(b'\n') + 1          # leave a half-written last line for the next call
    ids = st['ids']
    for line in data[:end].splitlines():
        try:
            e = json.loads(line)
        except ValueError:
            continue
        m = e.get('message') if e.get('type') == 'assistant' else None
        if isinstance(m, dict) and m.get('id') not in ids and \
                any(isinstance(c, dict) and c.get('type') == 'tool_use' for c in m.get('content') or []):
            st['turns'] += 1
            ids = (ids + [m.get('id')])[-20:]    # one message's blocks come on consecutive lines
    st['ids'], st['offset'] = ids, st['offset'] + end
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p, 'w', encoding='utf-8') as f:
        json.dump(st, f)
    return st['turns']


def turn_nudge(used, cap, role):
    """[(key, context)] once the session nears its --max-turns cap, else []."""
    left = cap - used
    if left > TURNS_WARN:
        return []
    head = f'Turn budget: {used} of {cap} turns used, about {left} left. At {cap} the session is killed mid-call ' \
           'and loses its closing lines and uncommitted work. '
    if role == 'verifier':
        if left > TURNS_LAST:
            return [('turns:warn', head + 'Run only the checks still open, one small call each; no new exploration.')]
        return [('turns:last', head + 'End now with your seven closing lines. A check you could not run is `fail` '
                 'with the evidence `not checked: out of turns`.')]
    if left > TURNS_LAST:
        return [('turns:warn', head + 'Plan to end within the next ~20 turns: commit your work now, keep SESSION.md '
                 'current, and drop anything the task\'s "Done when" does not need. If it cannot be done in time, '
                 'file the rest as a follow-up task or save it for the next session (park, when this budget runs out).')]
    return [('turns:last', head + 'Stop the task now and save it: 1) if it is done and committed, end as the '
             'prompt says; 2) otherwise write SESSION.md in the worktree root (what is done, what the last run '
             'showed, the exact next step), stop background tasks (TaskStop); 3) end with outcome `parked` (workers.py '
             'commits the rest as WIP and parks the claim; the next start resumes it), '
             '`why: out of turns: <what is left>`.')]


def worker_turns(env, session, transcript):
    """The turn-budget notes for a headless worker session, else []."""
    try:
        cap = int(env.get('CLAUDE_WORKER_MAX_TURNS') or 0)
    except ValueError:
        cap = 0
    if env.get('CLAUDE_HEADLESS_WORKER') != '1' or cap <= 0 or not transcript or not os.path.exists(transcript):
        return []
    return turn_nudge(count_turns(session, transcript), cap, env.get('CLAUDE_WORKER_ROLE') or 'worker')


def emit(event, msgs):
    if msgs:
        print(json.dumps({'hookSpecificOutput': {'hookEventName': event, 'additionalContext': '\n'.join(msgs)}}))


def selftest_nudges():
    bad = []
    sess = 'selftest-%d' % os.getpid()
    core = 'D:/Downloads/gemrb/gemrb-wt/ship/gemrb/core/GameScript/Actions.cpp'
    first = seen_filter(sess, [source_nudge(core)])
    again = seen_filter(sess, [source_nudge(core.replace('Actions', 'Triggers'))])
    other = seen_filter(sess, [source_nudge('grep -n x D:\\Downloads\\gemrb\\gemrb\\gemrb\\core\\Scriptable\\Actor.cpp')])
    fx = seen_filter(sess, [source_nudge('D:/Downloads/gemrb/gemrb-wt/ship/gemrb/plugins/FXOpcodes/FXOpcodes.cpp')])
    fx_again = seen_filter(sess, [source_nudge('D:/Downloads/gemrb/gemrb-wt/ship/gemrb/core/EffectQueue.cpp')])
    os.remove(os.path.join(tempfile.gettempdir(), 'claude_guard', sess + '.json'))
    if not first or 'gemrb-facts.md' not in first[0][1] or 'gemrb-script-execution' not in first[0][1]:
        bad.append('nudge: first core read')
    if again:
        bad.append('nudge: repeated folder')
    if not other or 'gemrb-facts.md' not in other[0][1] or 'gemrb-script-execution' in other[0][1]:
        bad.append('nudge: other folder')
    if fx or fx_again:
        bad.append('nudge: facts hint repeated %r %r' % (fx, fx_again))
    for t in ['tools/harness.py', 'D:/Downloads/gemrb/dsport/gemrb/GUIScripts/x.py', 'build/ds1/gui/GUIScripts']:
        if source_nudge(t):
            bad.append('nudge: not GemRB source ' + t)
    fail = ('PASS walk_basic 12s\nFAIL prisoner_free 40s\n\n129/130 passed in 500s (-j4)\n'
            '\nFAIL prisoner_free: timeout waiting for dialog\n  report: build/harness/x')
    hits = run_nudge('python tools/harness.py --all', fail)
    if not hits or not any('pitfalls.md:' in m and 'prisoner_free' in m for _, m in hits):
        bad.append('nudge: failing harness run %r' % hits)
    if run_nudge('python tools/harness.py --all', 'PASS walk_basic 12s\n\n130/130 passed in 500s (-j4)\n'):
        bad.append('nudge: passing run')
    with tempfile.TemporaryDirectory() as d:
        with open(os.path.join(d, 'h.log'), 'w', encoding='utf-8') as f:
            f.write(fail)
        for c in ['python tools/harness.py --all > h.log 2>&1', 'python tools/harness.py --all *> "h.log"',
                  'python tools/harness.py --all 2>&1 | Tee-Object -FilePath h.log | Select-Object -Last 3']:
            if 'prisoner_free' not in redirected_tail(c, d):
                bad.append('nudge: redirected log ' + c)
        for c in ['python tools/harness.py --all 2>$null', 'git log > h.log', 'python tools/harness.py > gone.log']:
            if redirected_tail(c, d):
                bad.append('nudge: no redirected log ' + c)
    if run_nudge('git log', fail):
        bad.append('nudge: not a run tool')
    bad += selftest_turns()
    return bad


def selftest_turns():
    bad = []
    sess = 'selftest-turns-%d' % os.getpid()
    env = {'CLAUDE_HEADLESS_WORKER': '1', 'CLAUDE_WORKER_MAX_TURNS': '10', 'CLAUDE_WORKER_ROLE': 'worker'}

    def msg(i, kind):
        return json.dumps({'type': 'assistant', 'message': {'id': 'm%d' % i, 'content': [{'type': kind}]}}) + '\n'
    with tempfile.TemporaryDirectory() as d:
        t = os.path.join(d, 't.jsonl')
        # m1: thinking then two parallel tool_use lines (one turn); m2: text only (no turn); m3, m4: one each
        lines = [msg(1, 'thinking'), msg(1, 'tool_use'), msg(1, 'tool_use'), msg(2, 'text'),
                 json.dumps({'type': 'user', 'message': {'content': [{'type': 'tool_result'}]}}) + '\n',
                 msg(3, 'tool_use'), msg(4, 'tool_use')]
        with open(t, 'w', encoding='utf-8') as f:
            f.write(''.join(lines) + msg(5, 'tool_use')[:20])          # a half-written line is not read yet
        if count_turns(sess, t) != 3:
            bad.append('turns: count')
        with open(t, 'a', encoding='utf-8') as f:
            f.write(msg(5, 'tool_use')[20:] + msg(6, 'tool_use'))
        if count_turns(sess, t) != 5:
            bad.append('turns: incremental count')
        os.remove(os.path.join(tempfile.gettempdir(), 'claude_guard', sess + '.turns.json'))
        if worker_turns(dict(env, CLAUDE_HEADLESS_WORKER=''), sess, t) or worker_turns(env, sess, None):
            bad.append('turns: not a worker')
        if worker_turns(dict(env, CLAUDE_WORKER_MAX_TURNS='100'), sess, t):
            bad.append('turns: far from the cap')
        os.remove(os.path.join(tempfile.gettempdir(), 'claude_guard', sess + '.turns.json'))
    if [k for k, _ in turn_nudge(185, 220, 'worker')] != ['turns:warn'] or \
            [k for k, _ in turn_nudge(210, 220, 'worker')] != ['turns:last'] or turn_nudge(100, 220, 'worker'):
        bad.append('turns: thresholds')
    if 'park' not in turn_nudge(210, 220, 'worker')[0][1] or 'seven' not in turn_nudge(210, 220, 'verifier')[0][1]:
        bad.append('turns: role text')
    return bad


def selftest_kill():
    """A kill aimed at a job of another checkout (directly or under a wrapper) is refused; one of this checkout,
    or of no checkout, is let through. Children sleep with harness.py in their command line."""
    bad = []
    if kill_targets('taskkill /T /F /PID 12 /PID 34; Stop-Process -Id 5,6 -Force; spps 7; kill -9 8') != \
            [12, 34, 5, 6, 7, 8] or kill_targets('Stop-Process -Name python; taskkill /IM x.exe; echo "kill 9"'):
        bad.append('kill_targets')
    if os.name != 'nt':
        return bad
    import shutil, subprocess
    own = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    other = tempfile.mkdtemp(prefix='guard-kill-', dir=os.path.join(tempfile.gettempdir()))
    open(os.path.join(other, '.git'), 'w').close()          # a stand-in worktree
    script = 'harn' + 'ess.py'
    sleeper = [sys.executable, '-c', 'import time; time.sleep(60)', script]
    wrapper = [sys.executable, '-c', 'import subprocess, sys; subprocess.call(sys.argv[1:])'] + sleeper
    procs = []
    try:
        for args, where in ((sleeper, other), (wrapper, other), (sleeper, own), (sleeper, tempfile.gettempdir())):
            procs.append(subprocess.Popen(args, cwd=where))
        time.sleep(1.5)                                     # the wrapper's child is up
        foreign, wrapped, home, nowhere = (p.pid for p in procs)
        for pid, want in ((foreign, True), (wrapped, True), (home, False), (nowhere, False)):
            msg = check_pre(f'taskkill /T /F /PID {pid}', env={}, cwd=own)
            if bool(msg) != want or (msg and os.path.normcase(other) not in msg):
                bad.append(f'kill {pid} from {own}: {msg!r}')
        if not check_pre(f'Stop-Process -Id {home},{foreign} -Force', env={}, powershell=True, cwd=own):
            bad.append('Stop-Process list')
        if check_pre(f'taskkill /F /PID {foreign}', env={}, cwd=other):
            bad.append('kill from its own checkout')
    finally:
        for p in procs:
            subprocess.run(['taskkill', '/T', '/F', '/PID', str(p.pid)], capture_output=True)
        for p in procs:
            p.wait()
        shutil.rmtree(other, ignore_errors=True)
    return bad


def selftest():
    blocked = ['cd foo', 'cd /d/x && ls', 'ls; cd ..', 'Set-Location D:\\x; git status', 'sl x', 'pushd x',
               'x && CD y', '(cd x; make)', 'git commit --no-gpg-sign -m x', 'git -c commit.gpgsign=false commit']
    allowed = ['ls', 'git commit -m "cd into the worktree"', "echo 'a; cd b'", 'git -C D:/x status',
               'cat > f <<\'EOF\'\ncd into\nEOF\nls', "git commit -m @'\ncd x\n'@", 'abcd x', 'echo cd',
               'git log --show-signature', 'mkdir -p build']
    bad = [c for c in blocked if not check_pre(c)] + [c for c in allowed if check_pre(c)]
    jobs = ['python tools/harness.py --all -j4', '& "D:/x/python.exe" tools/build_game.py ab',
            'D:/w/tools/harness.py x.json', 'python tools/gemrb_build.py D:/w pr', '"blender.exe" --background']
    free = ['git status', 'git commit -m "wip(x): y"', 'python tools/session.py status', 'cat build/build.log']
    launch = ['Start-Process (Resolve-Path "build/player-test/Dark Sun - Shattered Lands (GemRB).lnk").Path',
              '& "C:\\Users\\x\\AppData\\Local\\Dark Sun for GemRB\\gemrb\\0.9.5\\gemrb.exe" -c x.cfg',
              'D:/Downloads/gemrb/gemrb-build/ship-install/gemrb.exe -c a.cfg', '$x=1; ./gemrb -c a.cfg',
              'Invoke-Item "$env:USERPROFILE\\Desktop\\Dark Sun.lnk"', 'start "" "C:/g/gemrb.exe"',
              'cmd /c start gemrb.exe', 'python -c "import os; os.startfile(r\'x.lnk\')"',
              'Start-Process -FilePath $bin -ArgumentList "-c", "gemrb.cfg"', 'X=1 ./gemrb -c a.cfg',
              'A="b c" D:/g/gemrb.exe -c a.cfg', 'ls x | gemrb -c a.cfg']
    quiet = ['tools/harness.py walk_basic', 'python tools/gemrb_fullscreen_probe.py D:/g/ship-install',
             'Get-Process gemrb', 'Get-Item D:/g/gemrb.exe', 'git commit -m "Start-Process the .lnk"',
             "git commit -F - <<'EOF'\nStart-Process x.lnk\nD:/g/gemrb.exe -c a\nEOF",
             '$env:SDL_VIDEODRIVER="dummy"; & D:/g/gemrb.exe -c a.cfg', 'ls D:/g/gemrb-build/ship-install',
             'Start-Process notepad', 'python tools/shortcut.py --selftest', 'Select-String gemrb.exe -Path x',
             # 2026-12-10 false positives: a quoted grep alternation, a path ending in the GemRB source folder
             'ls /d/g/; grep -n "a-src\\|GemRB source\\|b" -r x.md | head', 'd=/d/g/gemrb/gemrb; git -C $d log',
             'git -C D:/Downloads/gemrb/gemrb log -1', 'ls /d/Downloads/gemrb/gemrb/gemrb/core',
             'git commit -m "x: a\n\nb (\\"a\\\\|GemRB source\\") c\n" && git log -1']
    bad += [c for c in launch if check_pre(c, env={}) != VISIBLE_MSG]
    bad += [c for c in quiet if check_pre(c, env={})]
    # PowerShell: a quoted string only prints without & or . before it (2026-12-17 false positive); Bash runs it
    ps_launch = [c for c in launch if not c.startswith(('X=', 'A='))] + [
        '& "D:/g/gemrb.exe" -c a.cfg', '. "D:/g/gemrb.exe"', "ls; (& 'D:/g/gemrb.exe')", '"out: $(& D:/g/gemrb.exe)"',
        '"a"; D:/g/gemrb.exe -c a.cfg', '"$(Start-Process D:/g/gemrb.exe)"']
    ps_quiet = quiet + ['"fetched: $(Test-Path build/userdir/gemrb)"', '"D:/g/gemrb.exe"', "ls x; 'build/gemrb'",
                        '"fetched: $(Test-Path "build/userdir/gemrb")"', "'$(& D:/g/gemrb.exe)'"]
    bad += ['ps: ' + c for c in ps_launch if check_pre(c, env={}, powershell=True) != VISIBLE_MSG]
    bad += ['ps: ' + c for c in ps_quiet if check_pre(c, env={}, powershell=True)]
    bad += [c for c in ['"D:/g/gemrb.exe" -c a.cfg', '. "D:/g/gemrb.exe"'] if check_pre(c, env={}) != VISIBLE_MSG]
    if check_pre(launch[0], env={'DSPORT_VISIBLE': '1'}):
        bad.append('DSPORT_VISIBLE')
    bad += [c for c in jobs if check_pre(c, True) != STOP_MSG or check_pre(c)]
    bad += [c for c in free if check_pre(c, True)]
    if not stop_requested({}) is False or main_checkout().endswith(('hooks', 'tools')):
        bad.append('stop_requested')
    post_ok = check_post('python tools/session.py start', {'stdout': 'CLAIMED x\nWORKTREE D:\\w\\x\nVENV v\n'})
    post_none = check_post('python tools/session.py start --dry-run', {'stdout': 'WORKTREE D:\\w\\x'})
    if not post_ok or 'D:\\w\\x' not in post_ok or post_none:
        bad.append('post')
    bad += selftest_nudges()
    bad += selftest_kill()
    print('selftest:', 'FAIL ' + repr(bad) if bad else 'ok')
    return 1 if bad else 0


def main():
    mode = sys.argv[1] if len(sys.argv) > 1 else ''
    if mode == '--selftest':
        return selftest()
    data = json.load(sys.stdin)
    tin = data.get('tool_input') or {}
    cmd = tin.get('command') or ''
    event = data.get('hook_event_name') or ('PreToolUse' if mode == 'pre' else 'PostToolUse')
    session = data.get('session_id')
    if mode == 'pre':
        msg = check_pre(cmd, stop_requested(), powershell=data.get('tool_name') == 'PowerShell', cwd=data.get('cwd'))
        if msg:
            print(msg, file=sys.stderr)
            return 2
        try:   # a nudge must never break the call it rides on
            text = cmd or ' '.join(str(tin.get(k) or '') for k in ('file_path', 'path', 'pattern', 'glob'))
            emit(event, [m for _, m in seen_filter(session, [n for n in [source_nudge(text)] if n])])
        except Exception:
            pass
    elif mode == 'post':
        ctx = check_post(cmd, data.get('tool_response'))
        msgs = [ctx] if ctx else []
        try:
            if cmd:
                text = '\n'.join(strings(data.get('tool_response'))) + '\n' + str(data.get('error') or '')
                text += '\n' + redirected_tail(cmd, data.get('cwd'))
                msgs += [m for _, m in seen_filter(session, run_nudge(cmd, text))]
        except Exception:
            pass
        try:
            msgs += [m for _, m in seen_filter(session, worker_turns(os.environ, session, data.get('transcript_path')))]
        except Exception:
            pass
        emit(event, msgs)
    return 0


if __name__ == '__main__':
    sys.exit(main())
