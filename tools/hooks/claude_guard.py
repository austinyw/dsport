"""Claude Code hooks that enforce CLAUDE.md's worktree and signing rules.

Registered in .claude/settings.json (Claude Code only; Gemini does not read it):
  claude_guard.py pre   PreToolUse on Bash|PowerShell: exit 2 blocks a cd / Set-Location / pushd / chdir
                        command and any commit that turns signing off.
  claude_guard.py post  PostToolUse on Bash|PowerShell: after `session.py start` prints WORKTREE <path>,
                        tells Claude to call EnterWorktree with that path.
  claude_guard.py --selftest
"""
import json, re, sys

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


def check_pre(cmd):
    """Return a block message, or None to allow."""
    if has_cd(cmd):
        return CD_MSG
    if UNSIGNED.search(strip_literals(cmd)):
        return SIGN_MSG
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


def selftest():
    blocked = ['cd foo', 'cd /d/x && ls', 'ls; cd ..', 'Set-Location D:\\x; git status', 'sl x', 'pushd x',
               'x && CD y', '(cd x; make)', 'git commit --no-gpg-sign -m x', 'git -c commit.gpgsign=false commit']
    allowed = ['ls', 'git commit -m "cd into the worktree"', "echo 'a; cd b'", 'git -C D:/x status',
               'cat > f <<\'EOF\'\ncd into\nEOF\nls', "git commit -m @'\ncd x\n'@", 'abcd x', 'echo cd',
               'git log --show-signature', 'mkdir -p build']
    bad = [c for c in blocked if not check_pre(c)] + [c for c in allowed if check_pre(c)]
    post_ok = check_post('python tools/session.py start', {'stdout': 'CLAIMED x\nWORKTREE D:\\w\\x\nVENV v\n'})
    post_none = check_post('python tools/session.py start --dry-run', {'stdout': 'WORKTREE D:\\w\\x'})
    if not post_ok or 'D:\\w\\x' not in post_ok or post_none:
        bad.append('post')
    print('selftest:', 'FAIL ' + repr(bad) if bad else 'ok')
    return 1 if bad else 0


def main():
    mode = sys.argv[1] if len(sys.argv) > 1 else ''
    if mode == '--selftest':
        return selftest()
    data = json.load(sys.stdin)
    cmd = (data.get('tool_input') or {}).get('command') or ''
    if mode == 'pre':
        msg = check_pre(cmd)
        if msg:
            print(msg, file=sys.stderr)
            return 2
    elif mode == 'post':
        ctx = check_post(cmd, data.get('tool_response'))
        if ctx:
            print(json.dumps({'hookSpecificOutput': {'hookEventName': 'PostToolUse', 'additionalContext': ctx}}))
    return 0


if __name__ == '__main__':
    sys.exit(main())
