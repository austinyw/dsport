"""Run N headless Claude Code workers that each take tasks off the board, one task per fresh session.

Usage (from the main checkout, in a plain PowerShell window, not inside a Claude session):
  .venv/Scripts/python.exe tools/workers.py [-n N] [--idle-min M] [--once] [--task SLUG]
  .venv/Scripts/python.exe tools/workers.py --watch [LOG]

Each worker loops: `session.py start --dry-run --agent claude`; if a task (or an orphan) is free, run
`claude -p <prompt> --permission-mode auto --output-format stream-json --verbose` in the main checkout. That session does one
task through the AGENTS.md session loop (start, work, finish; a blocker becomes task_state: needs-user)
and exits, so every task starts with an empty context (the /clear of the manual loop). Nothing free:
sleep --idle-min minutes and look again. A failed run backs off (doubling, at most 60 min).

  -n N          workers (default 3), started 20 s apart so their claims do not race
  --idle-min M  minutes to wait when no task is free (default 15)
  --once        each worker runs at most one task, then exits
  --task SLUG   one worker runs exactly that task once (a test or a hand-picked task)
  --watch [LOG] follow a running session (default: the newest log) as one line per tool call or text,
                until it ends; run it in a second window

Stop: create work/workers.stop in the main checkout; workers exit after their current task (the file is
removed on the next launch). Ctrl+C kills the running sessions at once: their claims and SESSION.md stay,
and a later `start` adopts them after 2 h idle.
Logs: work/worker-logs/w<N>-<stamp>.jsonl (the session's stream-json events, written live; the last one
is the result) and work/worker-logs/summary.log.
"""
import json
import os
import shutil
import subprocess
import sys
import threading
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import paths  # noqa: E402

MAIN = paths.MAIN
LOGS = os.path.join(MAIN, 'work', 'worker-logs')
STOP = os.path.join(MAIN, 'work', 'workers.stop')
SESSION = os.path.join(MAIN, 'tools', 'session.py')
PROMPT = f"""You are an unattended worker: nobody reads this session while it runs. Do exactly ONE task
through the AGENTS.md session loop, then stop.
1. In the main checkout run `.venv/Scripts/python.exe tools/session.py start{{start_args}}`. If it exits
   non-zero because another session claimed the task first, run it again (at most 3 times). If it says no
   task is free (or it cannot be claimed), stop at once and answer `NO TASK` plus one line `why: <reason>`. Then call EnterWorktree with the printed WORKTREE path.
2. Work the task by .okf/project/task-workflow.md and working-rules.md (VENV: {paths.VENV}).
3. If you are blocked on something only the user can decide or check, do not wait: write the open
   questions and what you tried into the task file (shared pitfalls into .okf/project/resume.md), set
   task_state: needs-user, regenerate the board, commit, and finish as below.
4. Every follow-up you find (including the work that waits for a needs-user answer) becomes a task file
   in .okf/tasks/ in this task's commit, without asking (AGENTS.md, "File follow-up tasks yourself").
5. Finish: stop every background task (TaskStop), ExitWorktree with keep, then in the main checkout
   `.venv/Scripts/python.exe tools/session.py finish <slug>`.
6. Don't spawn subagents or tasks. It will be blocked anyway.
7. max-turns is set to 35. Don't retry failed commands, be smart about what you need to accomplish your task.
Do not start a second task. End with exactly four lines: `slug: <slug>`, `outcome: done | needs-user |
failed`, `why: <one sentence>`, `filed: <new task slugs, or none>`."""

SUMMARY = ('slug', 'outcome', 'why', 'filed')      # the session's closing lines, parsed for summary.log
_procs, _lock, _out = set(), threading.Lock(), threading.Lock()


def log(msg):
    line = f'{time.strftime("%Y-%m-%d %H:%M:%S")} {msg}'
    with _out:
        print(line, flush=True)
        with open(os.path.join(LOGS, 'summary.log'), 'a', encoding='utf-8') as f:
            f.write(line + '\n')


def task_free():
    r = subprocess.run([paths.VENV, SESSION, 'start', '--dry-run', '--agent', 'claude'], cwd=MAIN,
                       capture_output=True, text=True)
    return r.returncode == 0, (r.stdout or r.stderr).strip().splitlines()[-1:] or ['']


def child_env():
    env = dict(os.environ)
    for k in ('CLAUDECODE', 'CLAUDE_CODE_ENTRYPOINT', 'CLAUDE_CODE_SSE_PORT'):
        env.pop(k, None)                    # a session launched from inside Claude Code must not look nested
    # headless: `claude -p` still runs the user's hooks; their ding/tab-attention hooks exit when this is set
    # (user instruction, 2026-12-01: unattended sessions must not ding). The repo's guard hooks still run.
    env['CLAUDE_HEADLESS_WORKER'] = '1'
    return env


def events(path):
    """The stream-json events in a worker log (lines that are not JSON, e.g. a crash message, are skipped)."""
    with open(path, encoding='utf-8') as f:
        for line in f:
            try:
                yield json.loads(line)
            except ValueError:
                pass


def final_result(path):
    """The closing `result` event of a stream-json log (the same fields `--output-format json` gave)."""
    for e in events(path):
        if e.get('type') == 'result':
            return e
    raise ValueError(f'no result event in {path}')


def describe(e):
    """One readable line per assistant text or tool call in a stream-json event, for --watch."""
    if e.get('type') != 'assistant':
        return []
    lines = []
    for c in e.get('message', {}).get('content', []):
        if c.get('type') == 'text' and c.get('text', '').strip():
            lines.append('TEXT  ' + ' '.join(c['text'].split())[:300])
        elif c.get('type') == 'tool_use':
            inp = c.get('input', {})
            arg = inp.get('command') or inp.get('file_path') or inp.get('pattern') or inp.get('path') \
                or inp.get('description') or json.dumps(inp, ensure_ascii=False)
            lines.append(f'TOOL  {c.get("name")}: ' + ' '.join(str(arg).split())[:250])
    return lines


def watch(path=None):
    """Follow a worker log (default: the newest) and print what the session does, until it ends."""
    if not path:
        logs = [os.path.join(LOGS, n) for n in os.listdir(LOGS) if n.endswith('.jsonl')]
        path = max(logs, key=os.path.getmtime) if logs else sys.exit(f'no worker logs in {LOGS}')
    print(f'watching {path} (Ctrl+C to stop)', flush=True)
    with open(path, encoding='utf-8') as f:
        buf = ''
        while True:
            chunk = f.readline()
            if not chunk:
                time.sleep(1)
                continue
            buf += chunk
            if not buf.endswith('\n'):
                continue                    # a line still being written
            line, buf = buf, ''
            try:
                e = json.loads(line)
            except ValueError:
                print('RAW   ' + line.strip()[:300], flush=True)
                continue
            for l in describe(e):
                print(l, flush=True)
            if e.get('type') == 'result':
                print('END   ' + ' | '.join((e.get('result') or '').strip().splitlines()[-4:]), flush=True)
                return


def run_session(wid, claude, task):
    stamp = time.strftime('%Y%m%d-%H%M%S')
    out = os.path.join(LOGS, f'w{wid}-{stamp}.jsonl')
    prompt = PROMPT.replace('{start_args}', f' --task {task}' if task else '')
    t0 = time.time()
    with open(out, 'w', encoding='utf-8') as f:
        p = subprocess.Popen(
            [
                claude, '-p',
                '--permission-mode', 'auto',
                '--disallowedTools', 'Agent,Task',
                '--max-turns', '35',
                '--effort', 'medium',          # Cuts the 1M+ thinkingTokens burn on Opus
                '--output-format', 'stream-json',
                '--verbose',
            ],
            cwd=MAIN, env=child_env(), stdin=subprocess.PIPE, stdout=f,
            stderr=subprocess.STDOUT, text=True, encoding='utf-8'
        )
        with _lock:
            _procs.add(p)
        p.communicate(prompt)
        with _lock:
            _procs.discard(p)
    mins = (time.time() - t0) / 60
    text = []
    try:
        res = final_result(out)
        text = (res.get('result') or '').strip().splitlines()
        ok = p.returncode == 0 and not res.get('is_error')
        fields = dict(l.strip().split(':', 1) for l in text if l.strip().split(':', 1)[0] in SUMMARY)
        if not ok:
            label = 'ERROR'
        elif 'NO TASK' in ' '.join(text):
            label = 'NO-TASK'                       # the session claimed nothing: not a finished task
        else:
            label = fields.get('outcome', '').strip().upper() or 'NO-SUMMARY'
        tail = ' | '.join(f'{k}: {fields[k].strip()}' for k in SUMMARY if k in fields) \
            or ' '.join(l.strip() for l in text)[-400:]
        log(f'w{wid} {label} {mins:.1f} min, {res.get("num_turns", "?")} turns: {tail}  ({out})')
    except (OSError, ValueError):
        ok = False
        log(f'w{wid} ERROR {mins:.0f} min, exit {p.returncode}, no JSON result: see {out}')
    return ok, ok and 'NO TASK' in ' '.join(text)


def worker(wid, claude, idle, once, task):
    time.sleep(20 * (wid - 1))
    fails = 0
    while not os.path.exists(STOP):
        if not task:
            free, why = task_free()
            if not free:
                log(f'w{wid} idle: {why[0]}')
                if once:
                    return
                time.sleep(idle * 60)
                continue
        ok, none = run_session(wid, claude, task)
        if once or task:
            return
        fails = 0 if ok else fails + 1
        if fails:
            wait = min(idle * 2 ** (fails - 1), 60)
            log(f'w{wid} failed {fails}x in a row: waiting {wait} min')
            time.sleep(wait * 60)
        elif none:
            time.sleep(idle * 60)
    log(f'w{wid} stopped ({STOP} exists)')


def main(args):
    if args[:1] == ['--watch']:
        return watch(args[1] if len(args) > 1 else None)
    n, idle, once, task = 3, 15, False, None
    it = iter(args)
    for a in it:
        if a == '-n':
            n = int(next(it))
        elif a == '--idle-min':
            idle = float(next(it))
        elif a == '--once':
            once = True
        elif a == '--task':
            task, n = next(it), 1
        else:
            sys.exit(__doc__)
    claude = shutil.which('claude') or sys.exit('claude is not on PATH')
    os.makedirs(LOGS, exist_ok=True)
    if os.path.exists(STOP):
        os.remove(STOP)
    log(f'starting {n} worker(s){" for " + task if task else ""}; stop with: New-Item "{STOP}"')
    threads = [threading.Thread(target=worker, args=(i, claude, idle, once, task), daemon=True)
               for i in range(1, n + 1)]
    for t in threads:
        t.start()
    try:
        while any(t.is_alive() for t in threads):
            time.sleep(1)
    except KeyboardInterrupt:
        with _lock:
            for p in _procs:
                p.kill()
        log('interrupted: running sessions killed (their claims are adopted later as orphans)')


if __name__ == '__main__':
    main(sys.argv[1:])
