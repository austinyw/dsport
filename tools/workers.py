"""Run N headless Claude Code workers that each take tasks off the board, one task per fresh session.

Usage (from the main checkout, in a plain PowerShell window, not inside a Claude session):
  .venv/Scripts/python.exe tools/workers.py [-n N] [--idle-min M] [--once] [--task SLUG] [--model M] [--budget USD] [--task-budget USD]
                                [--backend claude|codex] [--verifier claude|gemini|codex|off]
  Codex uses the priced model in codex_limits.py and workspace-write sandbox.
  --max-turns N  response limit per Claude or Codex session (default 220)
  .venv/Scripts/python.exe tools/workers.py --watch [LOG]
  .venv/Scripts/python.exe tools/worker_status.py [--watch]   what every worker is doing now

Each worker loops: `session.py start --dry-run --agent claude --worker` (a worker never takes a task tagged
`needs-quiet`, which needs no other GemRB running; not even with --task); if a task (or an orphan) is free, it claims
it (`session.py start`: claim, branch, worktree) and runs `claude -p --permission-mode auto --output-format
stream-json --verbose` in that worktree with what start printed in its prompt. The session only does the work, commits
it and reports; workers.py acts on the report: done is gated, verified and merged (`session.py finish`), needs-user is
gated and merged, parked is parked (`session.py park`), anything else keeps claim and worktree for the next start.
Every task starts with an empty context (the /clear of the manual loop). Nothing free:
sleep --idle-min minutes and look again. A failed run backs off 1 min, then 15 min for each further failure
in a row. Every wait ends within 5 s of the stop file appearing.

Cost guards: the model is pinned, each session is capped in dollars and turns, subagents are blocked,
/code-review is allowed at `medium` only (user decision, 2026-12-02: upstream PR tasks need it), and when
a session reports the 5-hour limit hit (or above 85 %) no worker starts another one until the limit resets.

  -n N          workers (default 3), started 20 s apart so their claims do not race
  --model M     model for Claude workers (default opus)
  --budget USD  spending cap per session at list prices (default 10)
  --task-budget USD  spending cap per task: its worker and verifier sessions over every resume of one claim
                (default 3 x --budget; a task file's `budget_usd: N` overrides it). Each session gets at most what
                is left; under $1 left the task becomes needs-user instead of starting another (task_spend.py)
  --idle-min M  minutes to wait when no task is free (default 15)
  --once        each worker runs at most one task, then exits
  --task SLUG   one worker runs exactly that task once (a test or a hand-picked task)
  --verifier V  claude: a worker whose task ends `done` does not finish; workers.py gates its commit (gate_work:
                builds, gates, proofs; a failure goes under "## Gate", task_state open), then a fresh verifier session (same
                model, no Edit/Write) checks it in its worktree against a fixed checklist and must run things.
                pass: workers.py runs session.py finish. fail (or finish refusing): the reasons go into the task
                file under "## Verifier", task_state open (needs-user at the 2nd fail), the worktree and claim
                stay and the next start resumes it. No verdict (a crash, a limit, a malformed report):
                the verifier alone runs again, up to VERIFY_TRIES runs per resume (verify). Default claude (since
                2026-12-05); off: workers.py gates and merges a done task without one (land).
                gemini: the same check by Antigravity (`agy -p` in WSL, its edit and subagent tools denied,
                stopped after AGY_TIMEOUT_MIN; no dollar figure, summary.log shows its tokens).
  --selftest    check the verdict parsing and the task-file update in a throwaway repo
  --watch [LOG] follow a running session (default: the newest log) as one line per tool call or text,
                until it ends; run it in a second window

Stop: create work/workers.stop in the main checkout; workers exit after their current task (the file is
removed on the next launch). Within NAP_S of it each worker kills the builds, suites and renders its own
session started (kill_jobs_on_stop), and the guard hook refuses new ones, so a session mid-task writes
SESSION.md and ends with `outcome: parked` (logged PARKED); workers.py runs `session.py park` (WIP commit, claim
parked); the next `session.py start` resumes a parked task first. Ctrl+C kills the running
sessions at once; their claims and SESSION.md stay, and the next `start` resumes them.
Logs: work/worker-logs/w<N>-<stamp>.jsonl (the session's stream-json events, written live; the last one
is the result), work/worker-logs/summary.log and phases-<start>-<pid>.log (each worker's phases, heartbeats and
last progress, kept after the run: worker_status.py --history).
"""
import contextlib
import glob
import json
import math
import os
import re
import shlex
import shutil
import subprocess
import sys
import threading
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import paths  # noqa: E402
import buildlock  # noqa: E402
import codex_limits  # noqa: E402
import mainbuild  # noqa: E402
import receipt  # noqa: E402
import resources  # noqa: E402
import task_spend  # noqa: E402
import worker_result  # noqa: E402
import worker_run  # noqa: E402
import worker_scaler  # noqa: E402
import worker_status  # noqa: E402
from worker_result import VERIFY_CHECKS, fields_of  # noqa: E402

MAIN = paths.MAIN
LOGS = os.path.join(MAIN, 'work', 'worker-logs')
STOP = os.path.join(MAIN, 'work', 'workers.stop')
SESSION = os.path.join(MAIN, 'tools', 'session.py')
# claude_guard's LONG_JOB minus mainbuild.py: main's detached rebuilder serves every session and is not killed
LONG_JOB = re.compile(r'\b(harness|build_game|build_ds2|gemrb_build)\.py\b', re.I)
# a runaway guard only: finished tasks took 26-220 turns (2026-12-01 logs); at 150 three sessions were killed
# mid-task (2026-12-04). claude_guard.py's post hook tells the session when 40 and 15 turns are left.
MAX_TURNS = 220
# worker-blocking-wait (2026-12-17): ending the turn to wait on a background job no longer works under `claude -p`
# with a schema: the CLI injects "[structured-output-enforce] You MUST call the StructuredOutput tool" and the
# session obeys with a premature `parked` (w2/w3, 22:49-22:52). So a session never ends its turn while it waits.
WAIT_RULE = ("Never end your turn while a build, suite or other job is running: in this mode an ended turn ends "
             "the session, and a message then demanding the structured result is no reason to report early. Wait "
             "in the foreground instead: run a job that ends within 10 minutes as a foreground call with timeout "
             "600000; start a longer one in the background with its output in a file, then wait with foreground "
             "calls of `Start-Sleep 300` (timeout 600000), reading the file's tail after each, until it ends.")
PROMPT = f"""You are an unattended worker: nobody reads this session while it runs. Do exactly ONE task
that is already claimed for you, then stop. workers.py, which started you, has done the start of AGENTS.md's session
loop and does its end: never run `session.py start`, `finish`, `park`, `drop` or `gate`, and never merge.
1. {{where}}
   It is the worktree of your task, on its own branch; work, build, test and commit only there.
   What `session.py start` printed for it is at the end of this prompt. Open its READ FIRST pages
   (with the `kb.py --section` command each line prints) before your first edit. Its TASK block is your
   task file minus reference sections: don't read the task file whole, open a cut section by its line.
   A RESUME line means an earlier session worked here: read SESSION.md, if there is one, and `git status` first.
2. Work the task by AGENTS.md's session loop and musts (VENV: {paths.VENV}). Open sections of
   .okf/project/task-workflow.md and working-rules.md only when a step needs them. On the first failing
   build, test or scenario run: `tools/kb.py --src pitfalls <scenario name or error words>` before debugging.
   To explore game state (actors, globals, a trigger's value, an action over a few ticks), `load` a headless
   game in the `gemrb-live` MCP server (tools mcp__gemrb-live__*) before writing a scenario; findings still
   need a harness scenario as proof.
3. If you are blocked on something only the user can decide or check, do not wait: write the open
   questions and what you tried into the task file (shared pitfalls into .okf/project/pitfalls.md), set
   task_state: needs-user, regenerate the board, commit, and end as below with outcome `needs-user`.
   A "Done when" line you cannot meet is such a blocker: ask in the task file whether to narrow it or wait, and
   end `needs-user`; never move it into a follow-up task (the verifier fails that).
4. Every follow-up you find (including the work that waits for a needs-user answer) becomes a task file
   in .okf/tasks/ in this task's commit, without asking (AGENTS.md, "File follow-up tasks yourself"), with
   `task_state: proposed` and `parent: <this task's slug>`: the user promotes it before anyone claims it.
   Only a fix for a failing suite scenario is filed `task_state: open` (priority 1-2) with the tag
   `suite-fix`; the merge turns any other `open` task your branch adds into `proposed`.
5. End: commit everything, stop every background task (TaskStop) and give the result. For outcome `done` set
   `task_state: done` (and a Result line) in the task file first; a branch that touches `tools/translate/`
   puts the before/after `tools/todo_summary.py <game>` site totals and the targeted group in it (AGENTS.md,
   "Translator tasks report sites"; workers.py sends it back unchecked without them). workers.py then runs `session.py gate <slug>
   --missing` on your last commit (it builds missing or stale games, gates EVERY game the merge wants a receipt
   for, proves each new scenario) and stops at the first failure; a needs-user commit goes through the same gate. Your
   part is what it reads: the task's `verify: [scenario, ...]` or `verify_none: <reason>` line, and `base_fails` or
   `covers_existing` in each new scenario (`harness.py --prove <name>` prints the failing lines `base_fails` must
   name). Still build and run the scenarios you wrote or touched yourself: a failed gate costs a whole new session.
   If the task file has a "Gate", "Finish" or "Verifier" section, an earlier attempt was sent back: fix every
   reason it lists first (a merge conflict: `git merge main` here, resolve, retest, commit).{{finish_rule}}
6. Don't spawn subagents (blocked here). /code-review is allowed only as `/code-review medium <target>`,
   level and target always typed, at most once per task and only when the task asks for a review (an
   upstream PR task always does); never low/high/xhigh/max/ultra (one max review cost more than ten
   ordinary tasks). Commit before it, so a session killed during the review keeps the work. A task
   that asks for any other level gets `medium`.
7. This session is killed at {MAX_TURNS} turns or ${{budget}} of usage, and a killed session loses its work, so
   keep each call small. Looking up how something works is part of the task and cheaper than rediscovering
   it from source: before reading GemRB source or debugging, run `tools/kb.py <words>` (both OKF bundles,
   GemRB docs/en and pitfalls.md in under 40 lines), then open the one concept section or READ FIRST page it
   points to. What to avoid is bulk: every call re-reads the whole conversation, so read the part of a file
   you need (Grep first, then Read with offset/limit; for a Python file `tools/pydef.py FILE` prints its
   outline and `pydef.py FILE NAME` one function), never a whole large file and never the same file twice;
   pipe command output through Select-String or `Select-Object -Last N`; send build and test output to a
   file and read its tail. Don't retry a failed command unchanged.
Do not start a second task. Your last act is the structured result, given once: `slug`, `outcome` (done |
needs-user | failed | parked; parked: only when the guard hook said the user stopped the workers or the turns are
running out, and you wrote SESSION.md: workers.py commits what is left as WIP), `why` (one sentence), `proposed` (new task
slugs) and `consulted` (doc paths and kb.py queries you used). workers.py checks it against a schema and acts on
it, so never report an outcome you have not reached. {WAIT_RULE}

`session.py start` printed:
{{start}}"""

FINISH_RULE = """
   After a passed gate a done task goes to a fresh verifier session in your worktree; it is merged only on its pass. The
   verifier asks which expectation observes what the player notices of your change: have one (dialog, actor, HP, item,
   area, window, ...; not just a global or a log line) and name it in the Result, or say why players notice nothing."""

VERIFY_PROMPT = """You are the VERIFIER of a task another session says is done. Nobody reads this session while it
runs. Your working directory is that task's git worktree (branch task/{slug}); main is the `main` branch. You
judge, you do not repair: never edit, create or delete tracked files (no Edit/Write; no shell redirection into
the source tree), never commit, never run session.py. Runs (builds, harness scenarios, tests) are expected:
their output under build/ and work/ is fine. VENV: {venv}. Call Python by that path, never `cd`, run from the
worktree root, send long output to a file under build/ and read its tail. On a failing build or scenario run
`tools/kb.py --src pitfalls <words>` first. You are capped at {max_turns} turns and ${budget}: keep calls small.

Answer each check with evidence you produced yourself (the command you ran and the tail of its output), not the
author's notes or receipts:
- done-when: every "Done when" line of the task is met, shown by a run you made. Never `n/a`: a task without
  such lines is judged by its title, description and Result.
- scenarios: each new or changed scenario (tests/scenarios/) exercises the changed path the way a player or
  the game does (talk, click, key press, or the translated script firing), not a raw `do` of the engine
  action or a test helper, and no expect only reads back a value the scenario itself set. `n/a` without one.
- behavior: say what a player sees, hears or can do differently because of this change, then name the scenario
  (new or existing) and the expectation in it that observes that: dialog text or choices, an actor that appears,
  moves, fights or dies, HP, items, money, a spell effect, an area change, a window, a picture, a sound. Your own
  run of it must pass. A global, a log line, a file's content or "the script ran" is not enough while the visible
  result can be checked; if it cannot, say why and how the checked state leads to it. `fail` when a visible part
  of the change is observed by nothing: no scenario, `verify_none:` on a change players notice, or a scenario that
  would still pass with the visible result broken. `n/a` only when players notice nothing (tooling, docs, tests, a
  refactor): the evidence says why. Judge from the diff, not from the task's word for it.
- loosened: no expect, wait or timeout of an existing scenario was loosened or removed unless the task says
  why and what covers it now (read `git diff main...HEAD -- tests/`). Judge every line of the list
  "Expectations removed or changed, times raised" below: a line may be harmless (a stricter expect), but one
  that loosens without the task's reason is a `fail`. An empty list is no proof: it misses an expect that moved
  or that a setup change made trivial.
- todo-delta: a translator task (tools/ds1_*/ds2_* translation, patches of scripts) records its TODO-site
  delta (tasks/todo-burndown-metric.md) and it is not negative without a stated reason. `n/a` otherwise.
- followups: tasks this branch files in .okf/tasks/ are new scope, not parts of this task's own "Done when".

The task file (.okf/tasks/{slug}.md):
----
{task}
----
`git diff main...HEAD --stat`:
{stat}
Expectations removed or changed, times raised in existing scenarios (`tools/receipt.py --loosened`):
{loosened}
Evidence workers.py collected from this worktree just before you started (files: build/verify-evidence/, details in
evidence.json). Trust it for what it identifies: the commit, whether the build and receipts belong to it, the diff; don't
collect those again. Its runs are the author's or workers.py's gate: a PASS there does not answer a check, your own run does. Explain
every STALE, UNCOMMITTED, NOT COLLECTED, "gate problem" or failure line, or fail the task for it; rebuild a stale
game before you run on it:
{evidence}

{ending}"""
VERIFY_STRUCTURED = """Your last act is the structured result, given once: each `check-*` with its `status` (pass, fail or n/a) and
one sentence of `evidence`, the `verdict` (pass | fail) and `reasons` (on fail, what the author must fix, as one
paragraph; on pass `none`). A pass is merged only with no check failed. """ + WAIT_RULE
VERIFY_LINES = """End with exactly these eight lines (each check: `pass`, `fail` or `n/a`, then ` - ` and one sentence of
evidence), nothing after them. A pass is merged only with all six check lines present and none of them `fail`:
check-done-when: ...
check-scenarios: ...
check-behavior: ...
check-loosened: ...
check-todo-delta: ...
check-followups: ...
verdict: pass | fail
reasons: <on fail, what the author must fix, as one paragraph; on pass `none`>"""   # agy has no schema option

VERIFY_FAILS = 2        # this many verifier fails send the task to needs-user
LOOSENED_MAX = 60       # lines of receipt.loosened in the verifier's prompt
# The verifier only judges: no subagents and no file edits (workers.py writes its verdict into the task file).
VERIFY_DISALLOWED = 'Agent,Task,Edit,Write,NotebookEdit'
# --verifier gemini (task-verifier-gemini): the Antigravity CLI `agy` in WSL. On this Windows 10 machine the
# Windows agy has no Auto mode and headless runs deny every command; its allow rules match only exact command
# lines; skipping all permissions is not ours to choose. WSL's agy runs commands in its terminal sandbox
# without asking, Windows .exe interop included. Deny rules (a --settings file) block its file-edit and subagent tools.
AGY_TIMEOUT_MIN = 120   # agy has no turn or cost cap: --print-timeout ends a run that long
AGY_SETTINGS = {'permissions': {'deny': [
    'write_file', 'write_file(*)', 'edit_file', 'replace_file_content', 'multi_replace_file_content',
    'write_to_file', 'sed_file', 'notebook_edit', 'invoke_subagent', 'define_subagent', 'browser_subagent',
    'run_workflow']}}
GEMINI_NOTE = """
You run as Antigravity in WSL (bash, cwd = the worktree's /mnt/d path). Run Windows programs by their /mnt/d
path with `< /dev/null` (WSL interop hangs on the terminal's stdin) and `-u` for python.exe; use `git.exe -C .`
for git, since the worktree's .git file holds a Windows path. You cannot edit files: your edit tools are denied."""
MODEL = 'opus'          # pinned: without --model a worker follows the user's default (Fable: about 2x Opus)
BUDGET = 10.0           # USD per session at list prices; ordinary tasks cost 1-7, a /code-review max 17-57
LIMIT_STOP = 0.85       # start no new task above this share of the 5-hour limit: a 429 mid-task loses the work
BACKOFF_MIN = (1, 15)   # minutes after the 1st, then each further failed run in a row (user instruction, 2026-12-04)
VERIFY_TRIES = 3        # verifier runs without a verdict before the worker moves on (a rejected 5-hour limit is not counted)
ADOPT_S = 1800          # a claim waiting for its next verifier run is refreshed this often (session.ORPHAN_H is 2 h)
# endings that say the session used up its own cap: another run would meet the same cap, so it is not retried
CAP_SUBTYPES = ('error_max_turns', 'error_max_budget_usd', 'print_timeout')
GATE_MAX_MIN = 180      # gate_work gives up on a hung gate: two full builds, gates and proofs, with waits for slots, take far less
GATE_TAIL = 1200        # characters of a failed gate's output that go into the task file
NAP_S = 5               # waits poll the stop file this often
# Agent/Task: no subagents. /code-review stays allowed for its `medium` level (prompt rule 6, user
# decision 2026-12-02); a `max` run spawned 12 subagents and cost 17-57 USD.
DISALLOWED = 'Agent,Task'
TASK_BUDGET = None      # --task-budget: USD per task over all its sessions; None: TASK_SESSIONS x the session cap
TASK_SESSIONS = 3
_procs, _lock, _out = set(), threading.Lock(), threading.Lock()
_board = worker_status.Board()          # what tools/worker_status.py shows
_accounting_failed = threading.Event()
_permission_failed = threading.Event()
PERMISSION_EXIT = 77


def supervisor_stopped():
    return _accounting_failed.is_set() or _permission_failed.is_set()


def permission_failure(message):
    """Match a terminal failure report, never the transcript of a recovered retry."""
    return bool(re.search(r'(?i)\b(?:infra-error|permission(?:s)? (?:denied|error)|permissionerror|'
                          r'access (?:is )?denied|operation not permitted|read-only file system|'
                          r'(?:escalation|approval)(?: request)? (?:was )?(?:failed|denied|rejected)|'
                          r'winerror 5|errno 13)\b', message))


def stop_for_permission(where, reason):
    _permission_failed.set()
    log(f'{where} INFRA-ERROR: no further launches in this supervisor. {reason[:400]}')
_run = threading.local()                # .path: the record of the run this worker thread is in (worker_run.py)
_limit_until = 0.0      # epoch seconds: no worker starts a session before this (the 5-hour limit's reset)


def nap(seconds):
    """Sleep up to `seconds`; return early (True) as soon as the stop file exists."""
    end = time.time() + seconds
    while not os.path.exists(STOP) and not supervisor_stopped():
        left = end - time.time()
        if left <= 0:
            return False
        time.sleep(min(NAP_S, left))
    return True


def backoff_min(fails):
    return BACKOFF_MIN[min(fails, len(BACKOFF_MIN)) - 1]


def log(msg):
    line = f'{time.strftime("%Y-%m-%d %H:%M:%S")} {msg}'
    with _out:
        print(line, flush=True)
        with open(os.path.join(LOGS, 'summary.log'), 'a', encoding='utf-8') as f:
            f.write(line + '\n')


def proposed_count():
    """Proposed tasks on main's board (the inbox the user promotes from), for the start and stop log lines."""
    try:
        sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
        import okf_tasks
        return sum(1 for t in okf_tasks.load().values() if t['state'] == 'proposed')
    except Exception as e:               # the log line must never stop the workers
        return f'? ({e})'


_refused = set()        # preflight refusals logged by this supervisor, each once


def task_free(backend='claude', task=None):
    """(free, last output line, slug the dry run would claim or resume, or None). TASK: ask for that task only. The
    dry run is the preflight too (worker_preflight.py): what it refuses is logged here and no session starts on it."""
    if supervisor_stopped():  # another worker failed while this one waited for the launch lock
        return False, ['supervisor stopping'], None
    r = subprocess.run([paths.VENV, SESSION, 'start', '--dry-run', '--agent', backend, '--worker',
                        *(['--task', task] if task else [])], cwd=MAIN,
                       capture_output=True, text=True)
    err = (r.stderr or '').splitlines()
    for line in (x for x in err if x.startswith('PREFLIGHT ')):
        with _lock:
            new = line not in _refused
            _refused.add(line)
        if new:
            log(line)
    said = '\n'.join(x for x in err if not x.startswith('PREFLIGHT ')) or r.stdout or ''
    if backend == 'codex' and r.returncode and permission_failure(said):
        stop_for_permission('Codex dry run', said.strip()[-400:])
    m = re.search(r'^WOULD (?:CLAIM|RESUME) (\S+)', r.stdout or '', re.M)
    return r.returncode == 0, (r.stdout or said).strip().splitlines()[-1:] or [''], m and m.group(1)


CLAIM_WAIT_S = 120          # longest a launched session may hold the launch lock before its claim shows
_launch_lock = threading.Lock()


def run_when_free(check, run, claim, wait_s=CLAIM_WAIT_S, poll_s=2.0):
    """Check for a free task and launch a session for it, one worker at a time (workers-claim-race).

    The lock is held from CHECK until RUN's claim (claim_task) on the slug shows (CLAIM(slug) differs from
    before the launch: a new claim, or a resume's `adopted`), the session ends, or WAIT_S passes. Without it
    every waiting worker's dry run saw the same freed task free and launched a session; all but one ended
    NO-TASK. Returns (True, RUN(slug)'s result) or (False, CHECK's output line)."""
    if not _launch_lock.acquire(blocking=False):
        _board.set('waiting', 'for another worker to claim its task')
        _launch_lock.acquire()
    _board.set('looking for a task')
    try:
        free, why, slug = check()
        before = claim(slug) if free and slug else None
    except BaseException:
        _launch_lock.release()
        raise
    if not free:
        _launch_lock.release()
        return False, why
    ended = threading.Event()

    def hold():
        end = time.time() + wait_s
        try:
            while not ended.is_set() and time.time() < end and (not slug or claim(slug) == before):
                ended.wait(poll_s)
        finally:
            _launch_lock.release()
    t = threading.Thread(target=hold, daemon=True)
    t.start()
    try:
        return True, run(slug)
    finally:
        ended.set()
        t.join()


def current_run():
    return getattr(_run, 'path', None)


def run_claims():
    """Slugs of the claims that name this thread's run."""
    try:
        with open(os.path.join(MAIN, '.git', 'dsport-claims.json'), encoding='utf-8') as f:
            return [s for s, c in json.load(f).items() if current_run() and c.get('run') == current_run()]
    except (OSError, ValueError):
        return []


def session_started(p):
    """Note session process P in the run's record."""
    if current_run():
        try:
            worker_run.session(current_run(), p.pid)
        except OSError as e:
            log(f'RUN-RECORD-ERROR {current_run()}: {e}')


def kill_left_jobs(p):
    """Kill the builds, suites and renders the ended session P left running in a worktree it still holds, so they do
    not write into it beside the next session. P's handle is still open, so its pid cannot name another process."""
    if os.name != 'nt' or not run_claims():
        return
    try:
        for pid in sorted(long_jobs(p.pid, process_table())):
            subprocess.run(['taskkill', '/T', '/F', '/PID', str(pid)], capture_output=True)
            log(f'killed pid {pid} (a build, suite or render the ended session pid {p.pid} left running)')
    except (OSError, subprocess.SubprocessError) as e:
        log(f'LEFT-JOBS-ERROR session pid {p.pid}: {e}')


def child_env(role='worker'):
    env = dict(os.environ)
    env.pop(worker_run.ENV, None)
    if current_run():
        env[worker_run.ENV] = current_run()     # session.py start stores it in the claim
    env['CLAUDE_WORKER_MAX_TURNS'] = str(MAX_TURNS)   # claude_guard.py warns as the session nears the cap
    env['CLAUDE_WORKER_ROLE'] = role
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
    """The last `result` event of a stream-json log, with num_turns summed over all of them.

    A session that waits on a background task writes one result per wake-up: the last one has the final
    text and the cumulative total_cost_usd, but its num_turns counts only the last wake-up."""
    res = [e for e in events(path) if e.get('type') == 'result']
    for e in events(path):          # agy's result: {"event": "result", "result": {status, response, ...}}
        r = e.get('result') if e.get('event') == 'result' else None
        if isinstance(r, dict):
            res.append({'type': 'result', 'result': r.get('response') or '', 'num_turns': r.get('num_turns'),
                        'is_error': r.get('status') != 'SUCCESS' or bool(r.get('finished_reason')),
                        'subtype': r.get('finished_reason'), 'total_cost_usd': None, 'usage': r.get('usage')})
    if not res:
        message = None
        for event in events(path):
            kind = event.get('type')
            item = event.get('item') or {}
            if kind == 'turn.started':
                message = None
            elif kind == 'item.completed' and item.get('type') == 'agent_message':
                message = item.get('text')
            elif kind in ('turn.completed', 'turn.failed'):
                res.append(dict(type='result', backend='codex', result=message or '', num_turns=1,
                                is_error=kind == 'turn.failed' or not message, usage=event.get('usage'),
                                total_cost_usd=event.get('total_cost_usd')))
            elif kind == 'dsport.usage' and res:
                res[-1].update(num_turns=event['responses'], standard_usd=event['standard_usd'])
                if event.get('stop'):
                    res[-1]['is_error'] = True
        if not res:
            raise ValueError(f'no result event in {path}')
    # a notice that comes after the report wakes the session for one more result, without the report
    reports = [e['structured_output'] for e in res if e.get('structured_output') is not None]
    return dict(res[-1], num_turns=sum(e.get('num_turns') or 0 for e in res),
                structured_output=reports[-1] if reports else None)


def note_limit(path):
    """Read the session's last 5-hour rate-limit event; if the limit is hit or nearly hit, hold every
    worker until it resets. Returns True when the session itself was rejected (a 429)."""
    global _limit_until
    info = None
    for e in events(path):
        if e.get('type') == 'rate_limit_event':
            info = e.get('rate_limit_info') or info
    if not info:
        return False
    five = (info.get('unifiedWindows') or {}).get('five_hour') or {}
    used, reset = five.get('utilization') or 0, five.get('resetsAt') or info.get('resetsAt') or 0
    rejected = 'rejected' in (info.get('status'), five.get('status'))
    if (rejected or used >= LIMIT_STOP) and reset > time.time():
        with _lock:
            if reset + 60 > _limit_until:
                _limit_until = reset + 60
                log(f'5-hour limit at {used:.0%}: no new sessions until {time.strftime("%H:%M", time.localtime(reset))}')
    return rejected


def usage_text(result):
    cost = result.get('total_cost_usd')
    price = f'${cost:.4f}' if isinstance(cost, (int, float)) else 'cost unavailable'
    if result.get('backend') != 'codex':
        return f'${cost:.2f}' if isinstance(cost, (int, float)) else price
    if 'standard_usd' in result:
        price = f'~${result["standard_usd"]:.6f} Standard list price'
    usage = result.get('usage') or {}
    counts = ', '.join(f'{usage.get(key + "_tokens", "?")} {label}' for key, label in (
        ('input', 'input'), ('cached_input', 'cached'), ('output', 'output'),
        ('reasoning_output', 'reasoning')))
    return f'codex tokens ({counts}), {price}'


def describe(e):
    """One readable line per assistant text or tool call in a stream-json event, for --watch."""
    if e.get('type') == 'item.completed':
        item = e.get('item') or {}
        if item.get('type') == 'agent_message':
            return ['TEXT  ' + ' '.join(item.get('text', '').split())[:300]]
        if item.get('type') == 'command_execution':
            return ['TOOL  ' + ' '.join(item.get('command', '').split())[:250]]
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
            if e.get('type') in ('turn.completed', 'turn.failed'):
                print('END   ' + e['type'] + ' ' + usage_text(dict(e, backend='codex')), flush=True)
                return
            if e.get('type') == 'result':
                print('END   ' + ' | '.join((e.get('result') or '').strip().splitlines()[-4:]), flush=True)
                return


def codex_prompt(prompt):
    prompt = prompt.replace(' (TaskStop)', ' and release worktree handles')
    prompt = re.sub(r'(?ms)^6\. Don.*?^   keep each call small\.', '6. Work alone. Keep calls small.', prompt)
    return ('Follow CODEX.md. Work unattended with no subagents. If permission is denied, request automatic review for '
            'the same project operation. If still blocked, end with outcome infra-error and the permission failure '
            'as why.\n' + prompt)


def launch(claude, prompt, out, cwd, model, budget, disallowed, role='worker', backend='claude'):
    """Run one headless session with PROMPT on stdin and JSON events written live to OUT."""
    if _permission_failed.is_set():
        return PERMISSION_EXIT
    if backend == 'codex' and _accounting_failed.is_set():
        return codex_limits.ACCOUNTING_EXIT
    with open(out, 'w', encoding='utf-8') as f:
        schema = json.dumps(worker_result.SCHEMAS[role])
        if backend == 'codex':
            with open(out + '.schema', 'w', encoding='utf-8') as s:      # codex takes a file, not the text
                s.write(schema)
            command = [shutil.which('codex'), 'exec', '--json', '--model', codex_limits.MODEL,
                       '--output-schema', out + '.schema',
                       '--approve-for-me', '-']  # includes workspace-write, conflicts with --sandbox
            prompt = (f'Session limits: {MAX_TURNS} model responses or USD {budget:g} Standard list price. '
                      'Keep SESSION.md current and finish early.\n' + prompt)
        else:
            command = [
                claude, '-p',
                '--permission-mode', 'auto',
                '--model', model,
                '--disallowedTools', disallowed,
                '--max-turns', str(MAX_TURNS),
                '--max-budget-usd', f'{budget:g}',
                '--effort', 'medium',
                '--output-format', 'stream-json',
                '--verbose',
                '--json-schema', schema,
            ]
        p = subprocess.Popen(
            command, cwd=cwd, env=child_env(role), stdin=subprocess.PIPE, stdout=f,
            stderr=subprocess.STDOUT, text=True, encoding='utf-8'
        )
        session_started(p)
        _board.update(pid=p.pid)
        with _lock:
            _procs.add(p)
        done = threading.Event()
        threading.Thread(target=kill_jobs_on_stop, args=(p.pid, done), daemon=True).start()
        try:
            if backend == 'codex':
                rc = codex_limits.supervise(p, prompt, out, MAX_TURNS, budget, role, log,
                                             lambda n, usd: _board.update(responses=n, usd=usd))
                if rc == codex_limits.ACCOUNTING_EXIT:
                    _accounting_failed.set()
                    log('Codex accounting unavailable. No further sessions will start in this supervisor.')
                return rc
            p.communicate(prompt)
        finally:
            done.set()
            with _lock:
                _procs.discard(p)
            kill_left_jobs(p)
    return p.returncode


def wsl_path(p):
    """D:\\foo\\bar -> /mnt/d/foo/bar (a path already POSIX is returned as is)."""
    p = os.path.abspath(p) if os.name == 'nt' else p
    if len(p) >= 3 and p[1] == ':' and p[0].isalpha():
        return f'/mnt/{p[0].lower()}/' + p[3:].replace('\\', '/')
    return p


def launch_gemini(prompt, out, cwd):
    """Run one headless Antigravity session (`agy -p` in WSL, cwd = CWD) with PROMPT on stdin as a stream-json
    user message, its events written live to OUT; return the exit code. final_result reads its result event."""
    os.makedirs(os.path.join(cwd, 'build'), exist_ok=True)
    settings = os.path.join(cwd, 'build', 'agy-verifier-settings.json')
    with open(settings, 'w', encoding='utf-8') as f:
        json.dump(AGY_SETTINGS, f)
    cmd = (f'cd {shlex.quote(wsl_path(cwd))} && exec agy --settings {shlex.quote(wsl_path(settings))} '
           f'--input-format stream-json --output-format stream-json --print-timeout {AGY_TIMEOUT_MIN}m -p=')
    msg = json.dumps({'event': 'user', 'message': {'content': prompt}}) + '\n'
    with open(out, 'w', encoding='utf-8') as f:
        p = subprocess.Popen(['wsl.exe', '-e', 'bash', '-lc', cmd], cwd=cwd, stdin=subprocess.PIPE, stdout=f,
                             stderr=subprocess.STDOUT, text=True, encoding='utf-8')
        session_started(p)
        _board.update(pid=p.pid)
        with _lock:
            _procs.add(p)
        done = threading.Event()
        threading.Thread(target=kill_jobs_on_stop, args=(p.pid, done), daemon=True).start()
        try:
            p.communicate(msg)
        finally:
            done.set()
        with _lock:
            _procs.discard(p)
    return p.returncode


def process_table():
    """{pid: (parent pid, lower-case image name)} of every process (Windows: one CIM query)."""
    r = subprocess.run(['powershell', '-NoProfile', '-Command',
                        'Get-CimInstance Win32_Process | ForEach-Object { "$($_.ProcessId) $($_.ParentProcessId) '
                        '$($_.Name)" }'], capture_output=True, text=True, timeout=60)
    table = {}
    for line in r.stdout.splitlines():
        parts = line.split(' ', 2)
        if len(parts) == 3 and parts[0].isdigit() and parts[1].isdigit():
            table[int(parts[0])] = (int(parts[1]), parts[2].strip().lower())
    return table


def long_jobs(root, table):
    """PIDs of ROOT's descendants that run a build, suite or render (claude_guard.LONG_JOB's tools): the python.exe
    running one of those scripts is found by its command line, gemrb.exe and blender.exe by name."""
    kids, todo = set(), [root]
    while todo:
        pid = todo.pop()
        for c, (pp, _) in table.items():
            if pp == pid and c not in kids:
                kids.add(c); todo.append(c)
    hit = {c for c in kids if table[c][1] in ('gemrb.exe', 'blender.exe')}
    py = [c for c in kids if table[c][1].startswith('python')]
    if py:
        r = subprocess.run(['powershell', '-NoProfile', '-Command',
                            'Get-CimInstance Win32_Process -Filter "' + ' OR '.join(f'ProcessId={c}' for c in py) +
                            '" | ForEach-Object { "$($_.ProcessId) $($_.CommandLine)" }'],
                           capture_output=True, text=True, timeout=60)
        for line in r.stdout.splitlines():
            pid, _, cmd = line.partition(' ')
            if pid.isdigit() and LONG_JOB.search(cmd):
                hit.add(int(pid))
    return hit


def kill_jobs_on_stop(root, done):
    """Once work/workers.stop exists, kill the builds, suites and renders this worker's session started (never
    another session's), every NAP_S, so a session waiting on one wakes up, meets the guard hook and parks."""
    while not done.wait(NAP_S):
        if not os.path.exists(STOP) or os.name != 'nt':
            continue
        try:
            for pid in sorted(long_jobs(root, process_table())):
                subprocess.run(['taskkill', '/T', '/F', '/PID', str(pid)], capture_output=True)
                log(f'stop requested: killed pid {pid} (a build, suite or render under session pid {root})')
        except (OSError, subprocess.SubprocessError):
            pass


def session_budget(slug, budget):
    """(dollars SLUG's next session may spend or None when its task budget is used up, spent, task cap)."""
    c = claim_of(slug) if slug else None
    text = ''
    for root in ([paths.local_path(c['worktree'])] if c else []) + [MAIN]:
        try:
            with open(os.path.join(root, '.okf', 'tasks', f'{slug}.md'), encoding='utf-8') as f:
                text = f.read()
            break
        except OSError:
            continue
    cap = task_spend.task_cap(text, TASK_BUDGET or TASK_SESSIONS * budget)
    used = task_spend.spent(LOGS, slug, c.get('started', 0)) if c else 0.0
    return task_spend.allowance(budget, cap, used), used, cap


def settle_spend(wid, out, slug, role, cap, budget):
    """Book the ended session OUT in the ledger and log the task's running total."""
    slug, usd = task_spend.settle(LOGS, out, slug, cap)
    if slug:
        _, used, task_cap = session_budget(slug, budget)
        total = f', task total ${used:.2f} of ${task_cap:g}' if claim_of(slug) else ' (claim released)'
        log(f'w{wid} SPEND {slug} {role} ${usd:.2f}{total}')


def stop_for_budget(wid, slug, used, cap, role):
    """SLUG's budget is used up: hand it to the user instead of starting a ROLE session. True when recorded."""
    try:
        record_over_budget(paths.local_path(claim_of(slug)['worktree']), slug, used, cap, role)
    except (OSError, RuntimeError, TypeError) as e:     # TypeError: the claim is gone
        log(f'w{wid} BUDGET-ERROR {slug}: ${used:.2f} of ${cap:g} spent, and recording it failed: {e}')
        return False
    log(f'w{wid} BUDGET-NEEDS-USER {slug}: ${used:.2f} of ${cap:g} spent, no {role} session started')
    return True


def run_session(wid, *args, **kw):
    """run_task under a run record: a claim still held when it returns (or when this supervisor dies) is free for
    the next `session.py start` at once, its worktree as the session left it."""
    _run.path = os.path.join(LOGS, 'runs', f'{os.getpid()}-w{wid}-{time.time_ns()}.json')
    limited = False
    try:
        worker_run.begin(_run.path)
        got = run_task(wid, *args, **kw)
        limited = got[2]
        return got
    finally:
        held = run_claims()
        try:
            worker_run.end(_run.path, bool(held), limited)
            if held:
                log(f'w{wid} RELEASED {", ".join(held)}: claim and worktree kept, the next start may resume it now')
        except OSError as e:
            log(f'w{wid} RUN-RECORD-ERROR {_run.path}: {e}')
        _run.path = None


CLAIM_MIN = 15              # `session.py start` (worktree, Stage A seed) may take this long


def claim_task(wid, backend, task=None):
    """worker-supervisor-claims: claim (or resume) a task for this worker's run and make its worktree. TASK: that one
    only; else whatever `session.py start` picks under its own lock, so a task lost since the dry run costs nothing.
    Returns (slug, worktree, what start printed), or (None, whether no task was free, None) when nothing was claimed."""
    _board.set('claiming', 'session.py start', slug=task)
    cmd = [paths.VENV, SESSION, 'start', '--agent', backend, '--worker', *(['--task', task] if task else [])]
    try:
        r = subprocess.run(cmd, cwd=MAIN, env=dict(child_env(), PYTHONIOENCODING='utf-8'), capture_output=True,
                           text=True, encoding='utf-8', errors='replace', stdin=subprocess.DEVNULL,
                           timeout=CLAIM_MIN * 60)
        rc, out, err = r.returncode, r.stdout or '', r.stderr or ''
    except (OSError, subprocess.SubprocessError) as e:
        rc, out, err = 1, '', f'{type(e).__name__}: {e}'
    slug = re.search(r'^(?:CLAIMED|RESUME) ([\w.-]+)', out, re.M)
    wt = re.search(r'^WORKTREE (.+?)\s*$', out, re.M)
    wt = wt and paths.local_path(wt.group(1))
    if rc == 0 and slug and wt and os.path.isdir(wt):
        log(f'w{wid} {slug.group(0)}: {wt}')
        return slug.group(1), wt, out.strip()
    err = '\n'.join(x for x in err.splitlines() if not x.startswith('PREFLIGHT '))   # the dry run logged these
    why = ' '.join((err or out).split())[-400:]
    none = bool(re.search(r'no free ready task| is held by | touches files held by', why))
    log(f'w{wid} {"NO-TASK" if none else "CLAIM-FAILED"}{" " + task if task else ""}: {why}')
    if backend == 'codex' and permission_failure(why):
        stop_for_permission(f'w{wid} claim', why)
    return None, none, None


def worker_prompt(start, wt, budget, verifier, backend):
    """The worker's prompt. What start printed goes in last: it holds task text, which no replace may touch."""
    where = f'Your working directory is {wt}.'
    if backend == 'codex':
        where = f'Set command workdir to {wt} for every command.'
    prompt = (PROMPT.replace('{where}', where).replace('{budget}', f'{budget:g}')
              .replace('{finish_rule}', FINISH_RULE if verifier else ''))
    return (codex_prompt(prompt) if backend == 'codex' else prompt).replace('{start}', start)


def run_task(wid, claude, task, model, budget, verifier=False, backend='claude', slug=None):
    """Claim one task, run its worker session in its worktree, then act on the report: verify, land or park. SLUG: the
    task the dry run named, when TASK does not fix one. Returns (ok, nothing was free, 5-hour limit hit)."""
    slug, full = task or slug, budget
    if verifier and not task and slug and verify_pending(slug) and adopt(slug, claim_of(slug)):
        log(f'w{wid} VERIFY-RESUME {slug}: done and unchanged, only its verdict is missing; no worker session')
        return verify(wid, claude, slug, model, full, verifier), False, False
    slug, wt, start = claim_task(wid, backend, task)
    if not slug:
        return wt, wt, False
    budget, used, cap = session_budget(slug, full)
    if budget is None:
        return stop_for_budget(wid, slug, used, cap, 'worker'), False, False
    if budget < full:
        log(f'w{wid} {slug}: ${used:.2f} of ${cap:g} task budget spent, this session gets ${budget:g}')
    stamp = time.strftime('%Y%m%d-%H%M%S')
    out = os.path.join(LOGS, f'w{wid}-{stamp}.jsonl')
    prompt = worker_prompt(start, wt, budget, verifier, backend)
    t0 = time.time()
    _board.set('working', log=out, slug=slug)
    task_spend.begin(LOGS, out, slug, 'worker', budget)
    # Codex may write in its start folder only, and a worktree's commits go to main's .git: it starts in main
    rc = launch(claude, prompt, out, MAIN if backend == 'codex' else wt, model, budget, DISALLOWED, backend=backend)
    settle_spend(wid, out, slug, 'worker', budget, full)
    if rc == PERMISSION_EXIT and _permission_failed.is_set():
        return False, False, False
    if backend == 'codex' and rc in (codex_limits.LIMIT_EXIT, codex_limits.ACCOUNTING_EXIT):
        return False, False, False
    mins = (time.time() - t0) / 60
    text, label, fields = [], 'ERROR', {}
    limited = note_limit(out)
    try:
        res = final_result(out)
        text = (res.get('result') or '').strip().splitlines()
        ok = rc == 0 and not res.get('is_error')
        fields, errors = worker_result.read(res, task=slug)
        if not errors and fields['outcome'] == 'no-task':
            errors = [f'no-task, but {slug} was claimed for it']
        outcome = '' if errors else fields['outcome'].upper()
        # A sound report is judged on its `why` alone: its `consulted` list holds kb.py queries such as
        # "--src pitfalls -- WinError 5" (a needs-user report stopped every Codex worker on that, 2026-12-19).
        # Without a sound report the raw text is all there is.
        said = fields.get('why', '') if not errors else ' '.join(text)
        if backend == 'codex' and outcome != 'DONE' and permission_failure(said):
            stop_for_permission(f'w{wid}', said)
            return False, False, False
        if limited:
            label = 'RATE-LIMIT'
        elif outcome == 'PARKED':
            label, ok = 'PARKED', True              # saved WIP on the stop request: not a failure
        elif not ok:
            label = 'ERROR'
        elif errors:                                # nothing is verified or merged on such a report
            label, ok = 'INVALID-RESULT' if fields else 'NO-SUMMARY', False
        else:
            label = outcome
            ok = outcome != 'INFRA-ERROR'
        if label in ('ERROR', 'FAILED', 'NO-SUMMARY', 'INVALID-RESULT') and os.path.exists(STOP):
            label, ok = 'PARKED?', True             # ended after the stop request: check its SESSION.md
        tail = ' | '.join(f'{k}: {fields[k]}' for k in worker_result.WORKER_KEYS if k in fields) \
            or ' '.join(l.strip() for l in text)[-400:]
        if label == 'INVALID-RESULT':
            tail = f'[{"; ".join(errors)[:300]}] {tail}'
        if not tail.startswith('slug: '):           # worker_report.py takes the task from `: slug: <slug>`
            tail = f'slug: {slug} | {tail}'
        log(f'w{wid} {label} {mins:.1f} min, {res.get("num_turns", "?")} turns, '
            f'{usage_text(res)}: {tail}  ({out})')
    except (OSError, ValueError):
        ok = False
        log(f'w{wid} ERROR {mins:.0f} min, exit {rc}, no JSON result: slug: {slug} | see {out}')
    if label == 'PARKED':
        park(wid, slug)
    elif ok and label == 'DONE' and verifier:
        ok = verify(wid, claude, slug, model, full, verifier)
    elif ok and label in ('DONE', 'NEEDS-USER'):
        ok = land(wid, slug, label.lower(), out)
    return ok, False, limited


def park(wid, slug):
    """Park SLUG for a session that ended `parked` (`session.py park`: WIP commit, claim marked)."""
    c = claim_of(slug)
    if not c or c.get('parked'):            # a worktree older than worker-supervisor-claims: its guard hook said park
        return
    r = subprocess.run([paths.VENV, SESSION, 'park', slug], cwd=MAIN, capture_output=True, text=True,
                       encoding='utf-8', errors='replace')
    said = ' '.join(((r.stdout or '') + (r.stderr or '')).split())[-300:]
    log(f'w{wid} {said}' if r.returncode == 0 else f'w{wid} PARK-ERROR {slug}: {said}')


def land(wid, slug, outcome, out):
    """Gate and merge SLUG's finished work without a verifier: a `needs-user` task, or a `done` one with --verifier off.
    A failed gate or refused merge goes into the task file, state open, for the next session. With the stop file there
    no gate runs: what merges without one does, the rest keeps its claim. False when nothing was settled."""
    c = claim_of(slug)
    if not c:
        log(f'w{wid} MERGE-SKIPPED {slug}: no claim left')
        return True
    wt = paths.local_path(c['worktree'])
    try:
        if outcome == 'done' and flip_done_state(wt, slug):
            log(f'w{wid} STATE-FLIPPED {slug}: the worker said done but left task_state: in-progress; set done')
        m = re.search(r'(?m)^task_state:[ \t]*[\'"]?([\w-]+)', _git(wt, 'show', f'HEAD:.okf/tasks/{slug}.md').stdout or '')
        if not m or m.group(1) != outcome:      # e.g. a blocked task must not reach main as done
            why = f'the session reported {outcome}, but the committed task_state is {m.group(1) if m else "missing"}'
            log(f'w{wid} MERGE-REFUSED {slug}: {why}  ({out})')
            record_finish_refusal(wt, slug, why)
            return True
        why = '' if os.path.exists(STOP) else gate_work(wid, slug, wt)
        if why:
            record_finish_refusal(wt, slug, why, 'Gate', 'failure', 'gate failed')
            return True
    except (OSError, RuntimeError) as e:
        log(f'w{wid} MERGE-ERROR {slug}: {e}')
        return False
    return merge(wid, slug, wt, 'MERGED', outcome, out)


def merge(wid, slug, wt, label, cost, out):
    """Merge SLUG with session.py finish and log LABEL; a refusal is retried or recorded (handle_finish_refusal)."""
    _board.set('merging', 'for session.py finish', log=out, slug=slug)
    rc, said = _default_run_finish(slug)
    if rc == 0:
        log(f'w{wid} {label} {slug} {cost}: merged  ({out})')
        return True
    if label == 'MERGED' and os.path.exists(STOP):
        log(f'w{wid} MERGE-PENDING {slug}: stop requested, finish refused: {" ".join(said.split())[-300:]}')
        return True
    _board.set('gating again', 'for the checks finish asked for', log=out, slug=slug)
    return handle_finish_refusal(wid, slug, wt, cost, out, said, log_fn=log)[1]


def claim_of(slug):
    """The claim session.py holds for SLUG (its worktree and branch), or None once finish released it."""
    try:
        with open(os.path.join(MAIN, '.git', 'dsport-claims.json'), encoding='utf-8') as f:
            return json.load(f).get(slug)
    except (OSError, ValueError):
        return None


def _git(wt, *args):
    return subprocess.run(['git', *args], cwd=wt, capture_output=True, text=True, encoding='utf-8',
                          errors='replace')


def loosened_text(wt):
    """receipt.loosened of the branch in WT for the verifier's prompt. A failure is said there, so the verifier
    reads the diff instead of taking an empty list for a clean one."""
    try:
        lines = receipt.loosened('main', 'HEAD', cwd=wt)
    except Exception as e:
        return f'(not computed, read the diff by hand: {type(e).__name__}: {e})'
    if len(lines) > LOOSENED_MAX:
        lines[LOOSENED_MAX:] = [f'({len(lines) - LOOSENED_MAX} more: run tools/receipt.py --loosened)']
    return '\n'.join(lines) or '(none found)'


def evidence_text(wt, slug):
    """receipt.evidence of the branch in WT (build identity, receipts, scenario reports, diff) for the verifier's
    prompt, collected by this checkout's code. A failure is said there, never passed off as clean."""
    try:
        return receipt.evidence(slug, [lay.name for lay in mainbuild.games()], cwd=wt)
    except Exception as e:
        return f'NOT COLLECTED, check the build, receipts and reports by hand: {type(e).__name__}: {e}'


def result_text(body):
    """The task file's Result: every `## Result...` section and every `Result:` line (never a Verifier section,
    which quotes the rules it checked)."""
    parts = re.findall(r'(?ms)^## Result[^\n]*\n(.*?)(?=^## |\Z)', body)
    parts += re.findall(r'(?m)^\W*Result:?\**:?\s*(.+)$', body)
    return '\n'.join(parts)


SITE_TOTALS = re.compile(r'\bDS[12]\b\D{0,20}\d+ *(?:->|\u2192) *\d+', re.I)     # `DS1 822 -> 820`


def sites_missing(wt, slug, base='main'):
    """AGENTS.md "Translator tasks report sites": a branch that changes tools/translate/ needs the before/after
    todo_summary totals in its Result: the tool named with a number, or a line about sites with `DS1 822 -> 820`
    (sites-check-accepts-totals). The reason to send it back, or '' (checked before the gate and the
    verifier, which would fail it anyway)."""
    d = _git(wt, 'diff', '--name-only', f'{base}...HEAD', '--', 'tools/translate/')
    if d.returncode or not d.stdout.strip():
        return ''
    try:
        with open(os.path.join(wt, '.okf', 'tasks', slug + '.md'), encoding='utf-8') as f:
            res = result_text(f.read())
    except OSError:
        return ''
    if 'todo_summary' in res and re.search(r'\d', res):
        return ''
    if any(re.search(r'\bsites?\b', ln, re.I) and SITE_TOTALS.search(ln) for ln in res.splitlines()):
        return ''                               # the totals themselves, the tool not named
    return ('the branch changes tools/translate/ but the task Result gives no before/after '
            '`tools/todo_summary.py <game>` site totals and targeted group (AGENTS.md, "Translator tasks report sites")')


def verify_prompt(wt, slug, budget, kind='claude'):
    """The verifier's prompt: the checklist, the task file, the branch's diffstat, its loosened_text and evidence_text
    (KIND gemini: the VENV as a WSL path, agy's time limit instead of the turn and dollar caps, GEMINI_NOTE)."""
    with open(os.path.join(wt, '.okf', 'tasks', slug + '.md'), encoding='utf-8') as f:
        task = f.read().strip()
    stat = _git(wt, 'diff', 'main...HEAD', '--stat').stdout.strip() or '(no changes)'
    values = {'slug': slug, 'venv': paths.VENV, 'max_turns': str(MAX_TURNS), 'budget': f'{budget:g}',
              'stat': stat, 'loosened': loosened_text(wt), 'evidence': evidence_text(wt, slug), 'task': task}
    prompt = VERIFY_PROMPT.replace('{ending}', VERIFY_LINES if kind == 'gemini' else VERIFY_STRUCTURED)
    if kind == 'codex':
        prompt = prompt.replace('You are capped at {max_turns} turns and ${budget}: ', '')
    if kind == 'gemini':
        values['venv'] = wsl_path(paths.VENV)
        prompt = prompt.replace('You are capped at {max_turns} turns and ${budget}',
                                f'You are stopped after {AGY_TIMEOUT_MIN} minutes')
        prompt = prompt.replace('\n\nAnswer each check', GEMINI_NOTE + '\n\nAnswer each check', 1)
    for k, v in values.items():         # task last: its text may hold other {placeholders}
        prompt = prompt.replace('{' + k + '}', v)
    return prompt


def parse_refused(text):
    """Parse machine-readable `REFUSED <kind> [args...]` lines printed by session.py finish."""
    out = []
    for line in (text or '').splitlines():
        m = re.match(r'^REFUSED\s+(\S+)(?:\s+(.*))?$', line.strip())
        if m:
            out.append((m.group(1), (m.group(2) or '').strip()))
    return out


def record_finish_refusal(wt, slug, reason, section='Finish', what='refusal', subject='finish refused'):
    """Write a finish refusal (or a failed gate, SECTION 'Gate') into the task file under "## Finish" (NOT
    "## Verifier"), set task_state to open (never escalated to needs-user by count: the task budget ends it), and
    commit that file alone on the task branch."""
    p = os.path.join(wt, '.okf', 'tasks', slug + '.md')
    with open(p, encoding='utf-8', newline='') as f:
        body = f.read()
    nl = '\r\n' if '\r\n' in body else '\n'
    n = len(re.findall(rf'(?m)^### {section} {what} ', body)) + 1
    body = re.sub(r'(?m)^task_state: \S+', 'task_state: open', body, count=1)
    entry = [f'### {section} {what} {n} ({time.strftime("%Y-%m-%d")})', '', f'Reason: {reason}']
    if not re.search(rf'(?m)^## {section}\s*$', body):
        body = body.rstrip() + nl + nl + f'## {section}'
    body = body.rstrip() + nl + nl + nl.join(entry).rstrip() + nl
    with open(p, 'w', encoding='utf-8', newline='') as f:
        f.write(body)
    _git(wt, 'add', f'.okf/tasks/{slug}.md')
    c = _git(wt, 'commit', '-m', f'docs(tasks): {slug}: {subject} ({n}), task_state open',
             '--', f'.okf/tasks/{slug}.md')
    if c.returncode:
        raise RuntimeError(f'commit in {wt}: {(c.stderr or c.stdout).strip()}')
    return 'open'


def _default_run_finish(slug):
    env = dict(os.environ, CLAUDE_HEADLESS_WORKER='1')      # finish files a worker's follow-ups `proposed`
    r = subprocess.run([paths.VENV, SESSION, 'finish', slug], cwd=MAIN, capture_output=True, text=True,
                       encoding='utf-8', errors='replace', env=env)
    return r.returncode, (r.stdout or '') + (r.stderr or '')


STALE_RE = re.compile(r'(?:STALE|PARTIAL) BUILD \((\w+)\).*?rebuild: .*?tools[\\/](build_\w+\.py) (ab|b)\b', re.S)


def stale_rebuild(output):
    """(build script, stage) from harness.py's `STALE BUILD (<game>): ... rebuild: <venv> tools/<script> <stage>`
    (check_build), or None: the gate stopped because the worktree's game is missing or out of date."""
    m = STALE_RE.search(output or '')
    return (m.group(2), m.group(3)) if m else None


def _default_run_gate(wt, slug, game, run=subprocess.run):
    """`harness.py --gate slug [--game]` in the worktree. A game that is not built there or is stale (the worker
    built and gated one game, but a tools/ change wants a receipt for every game: worker-gate-every-game) is
    built first with the stage harness.py names, then the gate runs once more."""
    cmd = [paths.VENV, os.path.join(wt, 'tools', 'harness.py'), '--gate', slug]
    if game != 'ds1':
        cmd.append('--' + game)
    r = run(cmd, cwd=wt, capture_output=True, text=True, encoding='utf-8', errors='replace')
    text = (r.stdout or '') + (r.stderr or '')
    rebuild = stale_rebuild(text) if r.returncode else None
    if not rebuild:
        return r.returncode, text
    full = ['--full'] if 'a' in rebuild[1] else []          # a worktree's a/ab alone is partial (partialstage.py)
    b = run([paths.VENV, os.path.join(wt, 'tools', rebuild[0]), rebuild[1], *full], cwd=wt, capture_output=True,
            text=True, encoding='utf-8', errors='replace')
    if b.returncode:
        return b.returncode, text + f'\n{rebuild[0]} {rebuild[1]} failed: ' + ((b.stdout or '') + (b.stderr or ''))[-400:]
    r = run(cmd, cwd=wt, capture_output=True, text=True, encoding='utf-8', errors='replace')
    return r.returncode, (r.stdout or '') + (r.stderr or '')


def _default_run_scenario(wt, game, scenario):
    cmd = [paths.VENV, os.path.join(wt, 'tools', 'harness.py'), scenario]
    if game != 'ds1':
        cmd.append('--' + game)
    r = subprocess.run(cmd, cwd=wt, capture_output=True, text=True, encoding='utf-8', errors='replace')
    return r.returncode, (r.stdout or '') + (r.stderr or '')


def _default_merge_main(wt):
    """finish-retry-merge-main: merge main into the worktree's branch (a signed merge commit through the user's git
    config). (True, note) when merged or already up to date; (False, note) on uncommitted tracked changes or a
    conflict, which is aborted so the worktree is left as it was."""
    if _git(wt, 'merge-base', '--is-ancestor', 'main', 'HEAD').returncode == 0:
        return True, 'main already merged'
    if _git(wt, 'status', '--porcelain', '--untracked-files=no').stdout.strip():
        return False, 'uncommitted changes to tracked files'
    r = _git(wt, 'merge', '--no-edit', 'main')
    if r.returncode == 0:
        return True, 'merged main'
    bad = _git(wt, 'diff', '--name-only', '--diff-filter=U').stdout.split()
    _git(wt, 'merge', '--abort')
    return False, 'conflict in ' + (', '.join(bad) or ' '.join(((r.stdout or '') + (r.stderr or '')).split())[-200:])


def handle_finish_refusal(wid, slug, wt, cost, out, first_output,
                          run_finish=_default_run_finish, run_gate=_default_run_gate,
                          run_scenario=_default_run_scenario, log_fn=log, merge_main=_default_merge_main):
    """Handle a session.py finish refusal (verifier-gate-refusal-retry).
    Never records a verifier fail or escalates to needs-user. Returns (label, ok)."""
    refused = parse_refused(first_output)
    kinds = {k for k, _ in refused}
    summary = ' '.join((first_output or '').split())[-600:]

    if refused and kinds <= {'receipt-stale', 'receipt-missing'}:
        games = sorted({arg.split()[0] for _, arg in refused if arg}) or ['ds1']
        merged = (True, '')
        if 'receipt-stale' in kinds:
            # main moved during the gate: the retry gates HEAD as it is, so bring main in first (stale games rebuild)
            merged = merge_main(wt)
        gate_ok = merged[0]
        for g in (games if gate_ok else []):
            rc, _ = run_gate(wt, slug, g)
            if rc != 0:
                gate_ok = False
                break
        if gate_ok:
            rc2, out2 = run_finish(slug)
            if rc2 == 0:
                log_fn(f'w{wid} GATE-RETRY {slug} {cost}: merged after --gate ({",".join(games)})  ({out})')
                return 'GATE-RETRY', True
            summary = 'after --gate retry, finish refused: ' + ' '.join((out2 or '').split())[-500:]
        elif not merged[0]:
            summary = (f'RECONCILE: merging main before the --gate retry failed: {merged[1]}; in the worktree run '
                       f'`git merge main`, resolve, commit (originally: {summary[:300]})')
        else:
            summary = f'--gate retry failed for {",".join(games)} (originally: {summary[:300]})'
    elif refused and kinds <= {'gate-failed', 'receipt-stale', 'receipt-missing'} and 'gate-failed' in kinds:
        failed_sc = []
        games = set()
        for k, arg in refused:
            parts = arg.split()
            if k == 'gate-failed' and len(parts) >= 2:
                games.add(parts[0])
                failed_sc.append((parts[0], parts[1]))
            elif parts:
                games.add(parts[0])
        still_bad = []
        for g, sc in failed_sc:
            rc, _ = run_scenario(wt, g, sc)
            if rc != 0:
                still_bad.append(f'{g}:{sc}')
        if not still_bad:
            gate_ok = all(run_gate(wt, slug, g)[0] == 0 for g in sorted(games))
            if gate_ok:
                rc2, out2 = run_finish(slug)
                if rc2 == 0:
                    log_fn(f'w{wid} GATE-RETRY {slug} {cost}: merged after rerun + --gate ({",".join(sorted(games))})  ({out})')
                    return 'GATE-RETRY', True
                summary = 'after rerun + --gate, finish refused: ' + ' '.join((out2 or '').split())[-500:]
            else:
                summary = f'--gate refresh failed after scenario rerun ({",".join(sorted(games))})'
        else:
            summary = f'gate-failed rerun still failed: {", ".join(still_bad)}'

    try:
        record_finish_refusal(wt, slug, summary)
    except (OSError, RuntimeError) as e:
        log_fn(f'w{wid} VERIFY-ERROR {slug} {cost}: finish refused, and recording it failed: {e}  ({out})')
        return 'VERIFY-ERROR', False
    log_fn(f'w{wid} FINISH-REFUSED {slug} {cost}: {summary[:300]}  ({out})')
    return 'FINISH-REFUSED', True


def gate_work(wid, slug, wt):
    """worker-automated-gate: the builds, gates and proofs finish will ask for, run here on the worker's last commit
    before a verifier is paid for (`session.py gate SLUG --missing` of the worktree; what is already good is not run
    again). '' when passed, the reason when not, None when the stop file ended it."""
    tool = os.path.join(wt, 'tools', 'session.py')
    with open(tool, encoding='utf-8') as f:     # a worktree forked before --missing existed has only --build
        flag = '--missing' if "'--missing'" in f.read() else '--build'
    out = os.path.join(LOGS, f'w{wid}-{time.strftime("%Y%m%d-%H%M%S")}-gate.log')
    _board.set('gating', 'builds, gates and proofs', slug=slug)
    t0 = fresh = time.time()
    why = None
    with open(out, 'w', encoding='utf-8') as f:
        p = subprocess.Popen([paths.VENV, tool, 'gate', slug, flag], cwd=wt, stdin=subprocess.DEVNULL, stdout=f,
                             stderr=subprocess.STDOUT, env=dict(os.environ, PYTHONUNBUFFERED='1', PYTHONIOENCODING='utf-8'))
        with _lock:
            _procs.add(p)
        try:
            while p.poll() is None:
                try:
                    p.wait(NAP_S)
                    break
                except subprocess.TimeoutExpired:
                    pass
                late = time.time() - t0 > GATE_MAX_MIN * 60
                if late or os.path.exists(STOP):
                    why = f'no end after {GATE_MAX_MIN} min, killed. ' if late else None
                    kill_tree(p)
                    if not late:
                        log(f'w{wid} GATE-STOPPED {slug}: stop requested  ({out})')
                        return None
                elif time.time() - fresh > ADOPT_S:
                    fresh = time.time()
                    adopt(slug, claim_of(slug))
        finally:
            if p.poll() is None:
                kill_tree(p)
            with _lock:
                _procs.discard(p)
    mins = (time.time() - t0) / 60
    if p.returncode == 0 and not why:
        # gate-excuse-main-failures: failures main's baseline also fails are a pass (no rerun, no refusal); say which
        with open(out, encoding='utf-8', errors='replace') as f:
            excused = sorted({m.group(1) for m in re.finditer(r'MAIN-FAIL (\S+?):', f.read())})
        log(f'w{wid} GATE-PASSED {slug} {mins:.1f} min'
            + (f' (MAIN-FAIL, main\'s own: {", ".join(excused)})' if excused else '') + f'  ({out})')
        return ''
    if os.path.exists(STOP) and not why:        # Ctrl+C or the stop file took its children first
        log(f'w{wid} GATE-STOPPED {slug}: stop requested  ({out})')
        return None
    with open(out, encoding='utf-8', errors='replace') as f:
        tail = ' '.join(f.read().split())[-GATE_TAIL:]
    log(f'w{wid} GATE-FAILED {slug} {mins:.1f} min, exit {p.returncode}: {tail[-300:]}  ({out})')
    return f'{why or ""}`session.py gate {slug} {flag}` exit {p.returncode}, output in {out}, its end: {tail}'


def kill_tree(p):
    if os.name == 'nt':
        subprocess.run(['taskkill', '/T', '/F', '/PID', str(p.pid)], capture_output=True)
    else:
        p.kill()
    p.wait()


def flip_done_state(wt, slug):
    """The worker said `outcome: done`: if the task file at the branch HEAD still says `task_state: in-progress`
    and the worktree has no uncommitted tracked change, set it to done and commit, so finish's task-state gate
    does not refuse work the verifier passed (worker-done-state-precheck, 2026-12-10). The verifier still judges
    the work. Return 'flipped', or None when nothing changed (another state, no file, a dirty worktree)."""
    rel = f'.okf/tasks/{slug}.md'
    shown = _git(wt, 'show', f'HEAD:{rel}')
    m = re.search(r'(?m)^task_state:[ \t]*([^\r\n]*)', shown.stdout) if shown.returncode == 0 else None
    if not m or m.group(1).strip().strip('\'"') != 'in-progress':
        return None
    if _git(wt, 'status', '--porcelain', '--untracked-files=no').stdout.strip():
        return None
    p = os.path.join(wt, *rel.split('/'))
    with open(p, encoding='utf-8', newline='') as f:
        body = f.read()
    new = re.sub(r'(?m)^task_state:[ \t]*[\'"]?in-progress[\'"]?[ \t]*(?=\r?$)', 'task_state: done', body, count=1)
    if new == body:
        return None
    body = new
    with open(p, 'w', encoding='utf-8', newline='') as f:
        f.write(body)
    _git(wt, 'add', rel)
    c = _git(wt, 'commit', '-m', f'docs(tasks): {slug}: task_state done (worker said done)')
    if c.returncode:
        raise RuntimeError(f'commit in {wt}: {(c.stderr or c.stdout).strip()}')
    return 'flipped'


def record_fail(wt, slug, reasons, checks):
    """Write a verifier fail into the task file (a new entry under "## Verifier"), set task_state to open, or
    to needs-user at the VERIFY_FAILS-th fail, and commit it on the task branch; return the new state."""
    p = os.path.join(wt, '.okf', 'tasks', slug + '.md')
    with open(p, encoding='utf-8', newline='') as f:
        body = f.read()
    nl = '\r\n' if '\r\n' in body else '\n'
    n = len(re.findall(r'(?m)^### Verifier fail ', body)) + 1
    state = 'needs-user' if n >= VERIFY_FAILS else 'open'
    body = re.sub(r'(?m)^task_state: \S+', 'task_state: ' + state, body, count=1)
    entry = [f'### Verifier fail {n} ({time.strftime("%Y-%m-%d")})', '', f'Reasons: {reasons}', '']
    entry += [f'- {k}: {v}' for k, v in checks.items()]
    if state == 'needs-user':
        entry += ['', f'**Question (workers.py):** the verifier sent this task back {n} times. Fix it by hand, '
                  'rewrite its "Done when", or merge it anyway (`session.py finish --force`, yours alone)?']
    if not re.search(r'(?m)^## Verifier\s*$', body):
        body = body.rstrip() + nl + nl + '## Verifier'
    body = body.rstrip() + nl + nl + nl.join(entry).rstrip() + nl
    with open(p, 'w', encoding='utf-8', newline='') as f:
        f.write(body)
    _git(wt, 'add', f'.okf/tasks/{slug}.md')
    c = _git(wt, 'commit', '-m', f'docs(tasks): {slug}: verifier fail {n}, task_state {state}')
    if c.returncode:
        raise RuntimeError(f'commit in {wt}: {(c.stderr or c.stdout).strip()}')
    return state


def record_over_budget(wt, slug, used, cap, role):
    """Write the used-up task budget into the task file under "## Budget", set needs-user (session.py start then
    passes the task over) and commit that file alone: the worktree may hold a killed session's edits."""
    rel = f'.okf/tasks/{slug}.md'
    p = os.path.join(wt, *rel.split('/'))
    with open(p, encoding='utf-8', newline='') as f:
        body = f.read()
    nl = '\r\n' if '\r\n' in body else '\n'
    body = re.sub(r'(?m)^task_state:[^\r\n]*', 'task_state: needs-user', body, count=1)
    if not re.search(r'(?m)^## Budget\s*$', body):
        body = body.rstrip() + nl + nl + '## Budget'
    entry = [f'### Budget used up ({time.strftime("%Y-%m-%d")})', '',
             f'Worker and verifier sessions spent ${used:.2f} of ${cap:g}; no {role} session was started.', '',
             f'**Question (workers.py):** set a higher total with `budget_usd: N` in this file\'s header and '
             f'`task_state: open`, both in the worktree\'s copy, to let workers go on? Or finish, split or drop the '
             'task by hand?']
    with open(p, 'w', encoding='utf-8', newline='') as f:
        f.write(body.rstrip() + nl + nl + nl.join(entry) + nl)
    c = _git(wt, 'commit', '-m', f'docs(tasks): {slug}: task budget used up, task_state needs-user', '--', rel)
    if c.returncode:
        raise RuntimeError(f'commit in {wt}: {(c.stderr or c.stdout).strip()}')


def require_checks(verdict, fields):
    """(verdict, note) after holding a verifier's `pass` to its own checklist (verifier-require-all-checks). A
    check that says fail makes it a `fail`. A check that is missing, has no pass/fail/n/a status, or is n/a for
    done-when makes it '' (no verdict: the verifier's slip, not the author's). A `fail` verdict stands as it is."""
    if verdict != 'pass':
        return verdict, ''
    failed, unanswered = [], []
    for k in VERIFY_CHECKS:
        m = re.match(r'[`*]*(pass|fail|n/a)(?!\w)', fields.get(k, ''), re.I)
        status = m.group(1).lower() if m else ''
        if status == 'fail':
            failed.append(k)
        elif not status or (status == 'n/a' and k == 'check-done-when'):
            unanswered.append(k)
    if failed:
        return 'fail', 'verdict was pass, but failed: ' + '; '.join(f'{k}: {fields[k]}' for k in failed)
    if unanswered:
        return '', 'verdict was pass, but unanswered: ' + ', '.join(unanswered)
    return 'pass', ''


def verify_once(wid, claude, slug, wt, model, budget, kind='claude'):
    """Run one fresh verifier session in SLUG's worktree WT. Pass (held to its checklist by require_checks):
    session.py finish merges it. Fail (or finish refusing): the reasons go into the task file (open, or needs-user
    after VERIFY_FAILS) and the worktree and claim stay, so the next start resumes it. Return
    True after a judgement, False when something failed that another run would not mend, 'retry' when the run
    ended without an accepted verdict and 'limited' when the 5-hour limit rejected it."""
    full = budget
    if kind != 'gemini':                    # agy reports no dollars: not booked, not held back
        budget, used, cap = session_budget(slug, full)
        if budget is None:
            return stop_for_budget(wid, slug, used, cap, 'verifier')
    out = os.path.join(LOGS, f'w{wid}-{time.strftime("%Y%m%d-%H%M%S")}-verify.jsonl')
    t0 = time.time()
    try:
        prompt = verify_prompt(wt, slug, budget, kind)
    except OSError as e:
        log(f'w{wid} VERIFY-ERROR {slug}: {e}')
        return False
    _board.set('verifying', log=out, slug=slug)
    if kind == 'gemini':
        rc = launch_gemini(prompt, out, wt)
    else:
        task_spend.begin(LOGS, out, slug, 'verifier', budget)
        rc = launch(claude, prompt, out, wt, model, budget, VERIFY_DISALLOWED, role='verifier', backend=kind)
        settle_spend(wid, out, slug, 'verifier', budget, full)
        if rc == PERMISSION_EXIT and _permission_failed.is_set():
            return False
        if kind == 'codex' and rc in (codex_limits.LIMIT_EXIT, codex_limits.ACCOUNTING_EXIT):
            log(f'w{wid} VERIFY-ERROR {slug}: Codex stopped without an accepted verdict')
            return False
    mins = (time.time() - t0) / 60
    again = 'limited' if note_limit(out) else 'retry'
    try:
        res = final_result(out)
    except (OSError, ValueError):
        res = {'is_error': True}
    f, errors = worker_result.read(res, 'verifier')
    verdict = '' if errors else f['verdict']
    # a sound fail verdict is judged on its reasons only: its checks' evidence may quote kb.py pitfall queries
    said = f.get('reasons', '') if not errors else (res.get('result') or '')
    if kind == 'codex' and verdict != 'pass' and permission_failure(said):
        stop_for_permission(f'w{wid} verifier {slug}', f.get('reasons') or str(out))
        return False
    cost = f'{mins:.1f} min, {res.get("num_turns", "?")} turns, ' + (
        f'gemini {(res.get("usage") or {}).get("total_tokens", "?")} tokens' if kind == 'gemini'
        else usage_text(res))
    if rc or res.get('is_error') or errors:
        # a crash, a limit or a malformed report is no judgement: the task stays as it is
        log(f'w{wid} VERIFY-ERROR {slug} {cost}: no verdict (exit {rc}; {"; ".join(errors)[:300] or "run failed"}); '
            f'task left as is  ({out})')
        return False if res.get('subtype') in CAP_SUBTYPES else again
    verdict, note = require_checks(verdict, f)
    if not verdict:
        log(f'w{wid} VERIFY-ERROR {slug} {cost}: {note}; not merged, task left as is  ({out})')
        return again
    checks = {k: f[k] for k in VERIFY_CHECKS if k in f}
    reasons = f'[workers.py: {note}]' if note else f.get('reasons') or 'no reasons given'
    dirty = _git(wt, 'status', '--porcelain', '--untracked-files=no').stdout.split()
    if dirty:
        verdict = 'fail'
        reasons += f' [workers.py: the verifier left tracked files changed: {" ".join(dirty)[:200]}]'
    if verdict == 'pass':
        return merge(wid, slug, wt, 'VERIFIED', cost, out)
    try:
        state = record_fail(wt, slug, reasons, checks)
    except (OSError, RuntimeError) as e:
        log(f'w{wid} VERIFY-ERROR {slug} {cost}: a fail, but recording it failed: {e}  ({out})')
        return False
    log(f'w{wid} {"VERIFY-NEEDS-USER" if state == "needs-user" else "VERIFY-FAIL"} {slug} {cost}: '
        f'{reasons[:300]}  ({out})')
    return True                         # a judgement, not a failed run: no backoff


def pending_path(slug):
    return os.path.join(LOGS, f'verify-pending-{slug}.json')


def branch_mark(wt):
    """[HEAD, changed tracked files] of WT: a verifier may only run again on the very work its author ended with."""
    return [_git(wt, 'rev-parse', 'HEAD').stdout.strip(),
            _git(wt, 'status', '--porcelain', '--untracked-files=no').stdout.strip()]


def clear_pending(slug):
    if os.path.exists(pending_path(slug)):
        os.remove(pending_path(slug))


def verify_pending(slug):
    """SLUG's worker ended `done`, no verifier judged it, and claim and worktree are as it left them."""
    c = claim_of(slug)
    try:
        with open(pending_path(slug), encoding='utf-8') as f:
            p = json.load(f)
        return bool(c) and not c.get('parked') and p['started'] == c.get('started') and not p['mark'][1] \
            and p['mark'] == branch_mark(paths.local_path(c['worktree']))
    except (OSError, ValueError, KeyError, TypeError, IndexError):
        return False


def adopt(slug, seen):
    """Refresh SLUG's claim, so no `session.py start` takes it for an orphan. The claim as saved, or None when it
    is no longer the one last SEEN (finished, dropped or taken over) or the claims file cannot be written."""
    import session
    try:
        with session.Lock():
            claims = session.load(prune_missing=False)
            if not seen or claims.get(slug) != seen:
                return None
            if current_run():
                worker_run.take(claims[slug], current_run())
            claims[slug]['adopted'] = time.time()
            session.save(claims)
            return claims[slug]
    except (OSError, ValueError, SystemExit) as e:      # SystemExit: the lock stayed busy
        log(f'ADOPT-ERROR {slug}: {e}')
        return None


def hold_claim(slug, c, until):
    """Wait until UNTIL (or the stop file), keeping claim C on SLUG fresh. False when the claim was lost."""
    while True:
        c = adopt(slug, c)
        left = until - time.time()
        if not c or left <= 0 or nap(min(left, ADOPT_S)):
            return bool(c)


def verify(wid, claude, slug, model, budget, kind='claude'):
    """Gate SLUG's finished work (gate_work; a failure sends it back without a verifier), then have it judged
    (verify_once), running the verifier alone again when it ends without a
    verdict (worker-verification-retry): up to VERIFY_TRIES runs, after the backoff of a failed run or, for
    Claude, the 5-hour limit's reset. Until a judgement a marker in LOGS says the verdict is missing, so after
    the last try, a stop or a killed supervisor the next resume runs the verifier, not the worker
    (verify_pending). Return False only when no judgement was recorded, so the worker backs off."""
    c = claim_of(slug)
    if not c:
        log(f'w{wid} VERIFY-SKIPPED {slug}: no claim left')
        return True
    wt = paths.local_path(c['worktree'])
    try:
        if flip_done_state(wt, slug):
            log(f'w{wid} STATE-FLIPPED {slug}: the worker said done but left task_state: in-progress; set done')
    except (OSError, RuntimeError) as e:
        log(f'w{wid} STATE-FLIP-ERROR {slug}: {e}')
    mark, tries = branch_mark(wt), 0
    with open(pending_path(slug), 'w', encoding='utf-8') as f:
        json.dump({'started': c.get('started'), 'mark': mark}, f)
    if not os.path.exists(STOP):
        try:
            why = sites_missing(wt, slug)
            if why:
                log(f'w{wid} SITES-MISSING {slug}: back to a worker before the gate and the verifier')
            else:
                why = gate_work(wid, slug, wt)
            if why:
                clear_pending(slug)
                record_finish_refusal(wt, slug, why, 'Gate', 'failure', 'gate failed')
                return True                 # back to a worker with the reason; no verifier was paid for
        except (OSError, RuntimeError) as e:
            log(f'w{wid} GATE-ERROR {slug}: {e}')
            return False
        c = claim_of(slug)                  # refreshed during a long gate
        if not c:
            clear_pending(slug)
            log(f'w{wid} VERIFY-SKIPPED {slug}: its claim was released during the gate')
            return True
    while not os.path.exists(STOP):
        got = verify_once(wid, claude, slug, wt, model, budget, kind)
        if supervisor_stopped():
            return got is True              # a permission or accounting failure is no judgement: keep the marker
        if got in (True, False):
            clear_pending(slug)
            return got
        if branch_mark(wt) != mark:
            clear_pending(slug)
            log(f'w{wid} VERIFY-ERROR {slug}: the verifier changed the branch or tracked files; not run again')
            return False
        reset = _limit_until if kind == 'claude' else 0.0
        if got != 'limited' or reset <= time.time():
            tries += 1
        if tries >= VERIFY_TRIES:
            log(f'w{wid} VERIFY-GAVE-UP {slug}: no verdict in {tries} run(s); the next resume verifies again')
            return False
        until = max(reset, time.time() + backoff_min(max(tries, 1)) * 60)
        log(f'w{wid} VERIFY-RETRY {slug}: {tries} of {VERIFY_TRIES} runs used, next at '
            f'{time.strftime("%H:%M", time.localtime(until))}')
        _board.set('backing off', 'before the verifier runs again', slug=slug, until=until)
        if not hold_claim(slug, c, until):
            clear_pending(slug)
            log(f'w{wid} VERIFY-SKIPPED {slug}: its claim was released or taken over during the wait')
            return True
        c = claim_of(slug)
    log(f'w{wid} VERIFY-PENDING {slug}: stop requested; the next resume runs the verifier')
    return True


def worker(wid, claude, idle, once, task, model, budget, verifier, backend='claude'):
    _board.start_worker(wid)
    _board.set('waiting', 'for its staggered start', until=time.time() + 20 * (wid - _first))
    try:
        if not _permission_failed.wait(20 * (wid - _first)):
            work_loop(wid, claude, idle, once, task, model, budget, verifier, backend)
    finally:
        _board.set('stopped')


@contextlib.contextmanager
def session_slot(wid, picked=False):
    """Hold one of the machine-wide session slots (tools/resources.py) for one task: its worker, its verifier and
    their retries, so finished work never queues behind a new task. Then wait, for a while, until new work has
    memory to run in (not for a --task the user PICKED). Yields False when the workers were stopped first."""
    def stopped():
        return os.path.exists(STOP) or supervisor_stopped()
    cap = worker_scaler.session_slots()     # worker-autoscale: the scaler's cap, else DS_SESSION_SLOTS
    if buildlock.slots_held(paths.SESSION_SLOTS_DIR, cap) >= cap:
        _board.set('waiting', f'for one of {cap} session slots (worker_scaler / DS_SESSION_SLOTS)')
    with buildlock.slot(paths.SESSION_SLOTS_DIR, cap, NAP_S, stop=stopped) as got:
        if got is not None and not picked:
            free = resources.available_gb()
            if free is not None and free < resources.SESSION_FLOOR_GB:
                log(f'w{wid} waiting for memory: {free:.1f} GB available, {resources.SESSION_FLOOR_GB} needed')
                _board.set('waiting', 'for memory to start a task',
                           until=time.time() + resources.SESSION_WAIT_MIN * 60)
                resources.wait_memory(resources.SESSION_FLOOR_GB, resources.SESSION_WAIT_MIN * 60, stopped)
        yield got is not None and not stopped()


SCALE_NAP_S = 120                       # a paused worker rechecks the scaler's target this often
SCALE_EVERY_S = 540                     # a supervisor recomputes work/worker-scale.json when it is older than this


def keep_scaled():
    """Recompute the scaler's targets (worker_scaler.compute: hosts up now, the hour) whenever SCALE is older than
    SCALE_EVERY_S, for every supervisor at once (the first one to see it old does it; a lock keeps two from both
    calling the hosts). Errors are logged and retried at the next turn: the last file stays until it goes stale."""
    force = True                            # at start, at once: the backends running changed
    while force or not nap(30):
        s = worker_scaler.read()
        if not force and s and time.time() - s['epoch'] < SCALE_EVERY_S:
            continue
        try:
            with buildlock.held(os.path.dirname(worker_scaler.SCALE), 'scaler', timeout=0, name='.worker-scale.lock'):
                s = worker_scaler.read()
                if not force and s and time.time() - s['epoch'] < SCALE_EVERY_S:
                    continue
                force = False
                new = worker_scaler.compute()
                worker_scaler.write(new)
                if not s or (s['workers'], s['session_slots']) != (new['workers'], new['session_slots']):
                    log(f'scale: {worker_scaler.describe(new)}')
        except TimeoutError:                # another supervisor is computing it now (force stays: retried)
            if nap(5):
                return
        except Exception as e:              # noqa: BLE001 - a scaler failure must not stop the workers
            force = False
            log(f'scale: compute failed ({type(e).__name__}: {e}); retrying in {SCALE_EVERY_S // 60} min')
            nap(SCALE_EVERY_S)


_paused = set()
_first = 1                              # this supervisor's first worker number (first_worker)


def first_worker(folder, now=None):
    """The first worker number free for a new supervisor (workers-unique-names-per-supervisor): one past the
    highest that any live supervisor (status-<pid>.json beaten within worker_status.STALE_S) holds, so two pools
    started one after the other log disjoint names (w1-w5, then w6-w10) and every log reader keeps its numeric wN."""
    now, top = now or time.time(), 0
    for path in glob.glob(os.path.join(folder, 'status-*.json')):
        try:
            if now - os.path.getmtime(path) > worker_status.STALE_S:
                continue
            with open(path, encoding='utf-8') as f:
                d = json.load(f)
        except (OSError, ValueError):
            continue
        if d.get('pid') == os.getpid():
            continue
        held = [int(w) for w in d.get('workers') or {} if str(w).isdigit()]
        top = max([top, d.get('first', 1) + d.get('n', 0) - 1] + held)
    return top + 1


def scaled_out(wid, backend):
    """Why worker `wid` must not start a task now (its place in this supervisor's pool is above worker_scaler's
    target for its backend), or '' (no target, or within it). Logs each pause and resume once."""
    t = worker_scaler.target(backend)
    if t is not None and wid - _first + 1 > t:
        if wid not in _paused:
            _paused.add(wid)
            log(f'w{wid} paused: the scaled target for {backend} is {t} (work/worker-scale.json)')
        return f'over the scaled target of {t} {backend} workers (worker_scaler)'
    if wid in _paused:
        _paused.discard(wid)
        log(f'w{wid} resumed: the scaled target for {backend} is {t if t is not None else "off"}')
    return ''


def work_loop(wid, claude, idle, once, task, model, budget, verifier, backend):
    fails = 0
    while not os.path.exists(STOP) and not supervisor_stopped():
        over = scaled_out(wid, backend) if not (once or task) else None
        if over:                            # worker-autoscale: the soft stop, checked between tasks only
            _board.set('paused', over, until=time.time() + SCALE_NAP_S)
            nap(SCALE_NAP_S)
            continue
        hold = _limit_until - time.time()
        if hold > 0:                        # the 5-hour limit: wait for its reset, not for a backoff
            if once or task:
                return
            _board.set('waiting', 'for the 5-hour limit to reset', until=_limit_until)
            nap(hold)
            continue
        with session_slot(wid, bool(task)) as go:
            if not go:
                continue                        # stopped while waiting
            if _limit_until > time.time() and not (once or task):
                continue                        # the limit was reached while this worker waited
            if task:
                free, why, _ = task_free(backend, task)
                if not free:
                    log(f'w{wid} NOT-STARTED {task}: {why[0]}')
                    return
                ran, res = True, run_session(wid, claude, task, model, budget, verifier, backend)
            else:
                ran, res = run_when_free(lambda: task_free(backend),
                                         lambda slug: run_session(wid, claude, None, model, budget, verifier,
                                                                  backend, slug),
                                         claim_of)
        if task:
            ok, none, limited = res
        else:
            if not ran:
                log(f'w{wid} idle: {res[0]}')
                if once:
                    return
                _board.set('idle', res[0], until=time.time() + idle * 60)
                nap(idle * 60)
                continue
            ok, none, limited = res
        if once or task or supervisor_stopped():
            return
        if limited:
            continue                        # not a failure of the task: the hold above waits for the reset
        if os.path.exists(STOP):
            break                           # checked at once, before any backoff
        fails = 0 if ok else fails + 1
        if fails:
            wait = backoff_min(fails)
            log(f'w{wid} failed {fails}x in a row: waiting {wait} min')
            _board.set('backing off', f'after {fails} failed run(s)', until=time.time() + wait * 60)
            nap(wait * 60)
        elif none:
            _board.set('idle', 'the task was taken before it could be claimed', until=time.time() + idle * 60)
            nap(idle * 60)
    log(f'w{wid} stopped')


def selftest():
    """fields_of on a verifier's closing lines, verify_prompt's fill, record_fail twice (open, then
    needs-user, CRLF kept, one "## Verifier" heading), the finish refusal kinds and flip_done_state in throwaway
    git repos."""
    import tempfile
    from unittest.mock import patch
    # worker-autoscale: no real work/worker-scale.json may steer these checks
    worker_scaler.SCALE = os.path.join(tempfile.gettempdir(), f'no-worker-scale-{os.getpid()}.json')
    with tempfile.TemporaryDirectory() as tmp:
        p, logs = os.path.join(tmp, 'scale.json'), []
        with patch.dict(globals(), log=logs.append, _paused=set()), patch.object(worker_scaler, 'SCALE', p):
            if scaled_out(3, 'codex'):
                raise AssertionError('paused without a scale file')
            worker_scaler.write({'session_slots': 4, 'workers': {'claude': 1, 'codex': 2}, 'capacity': 2.7,
                                 'hosts': {}}, None, p, os.path.join(tmp, 'l'))
            assert scaled_out(3, 'codex') and not scaled_out(2, 'codex') and scaled_out(2, 'claude')
            assert scaled_out(3, 'codex') and logs.count('w3 paused: the scaled target for codex is 2 '
                                                         '(work/worker-scale.json)') == 1, logs
            assert worker_scaler.session_slots() == 4
            worker_scaler.write({'session_slots': 8, 'workers': {'claude': 2, 'codex': 6}, 'capacity': 5,
                                 'hosts': {}}, None, p, os.path.join(tmp, 'l'))
            assert not scaled_out(3, 'codex') and logs[-1] == 'w3 resumed: the scaled target for codex is 6', logs
    codex_limits.selftest()
    # Replay a headless permission denial through the supervisor, including
    # the next worker waiting on the launch lock. Never launch a real agent.
    with tempfile.TemporaryDirectory() as tmp, patch.dict(globals(), LOGS=tmp,
            _permission_failed=threading.Event(), log=lambda line: None):
        def replay(*args, **kwargs):
            with open(args[2], 'w', encoding='utf-8') as stream:
                print(json.dumps(dict(type='item.completed', item=dict(type='agent_message', text=answer))), file=stream)
                print(json.dumps(dict(type='turn.completed')), file=stream)
            return 0

        with patch.dict(globals(), launch=replay):
            answer = 'slug: t\noutcome: failed\nwhy: Permission denied creating .git/index.lock'
            taken = ('t', tmp, 'CLAIMED t')
            with patch.dict(globals(), claim_task=lambda *a: (None, True, None)):       # lost the race: idle, no session
                assert run_session(1, None, None, MODEL, BUDGET, backend='codex') == (True, True, False)
            assert not supervisor_stopped()
            with patch.dict(globals(), claim_task=lambda *a: taken):
                assert run_session(1, None, None, MODEL, BUDGET, backend='codex') == (False, False, False)
            assert _permission_failed.is_set()
            assert not run_when_free(lambda: task_free('codex'), None, None)[0]
        _permission_failed.clear()
        with patch.object(subprocess, 'Popen') as popen, patch.object(threading, 'Thread'), \
                patch.object(codex_limits, 'supervise', return_value=0):
            for role in ('worker', 'verifier'):
                launch(None, 'test', os.path.join(tmp, role), tmp, MODEL, BUDGET, '', role, 'codex')
                cmd = popen.call_args.args[0]
                assert '--approve-for-me' in cmd and '--sandbox' not in cmd
                assert '--dangerously-bypass-approvals-and-sandbox' not in cmd
    assert permission_failure('Git claim lock creation was denied and the escalation request failed.')
    assert permission_failure('PermissionError: [WinError 5] Access is denied')
    start = 'CLAIMED t\nTASK {budget} {where} (TaskStop)'
    for backend in ('claude', 'codex'):
        prompt = worker_prompt(start, 'D:\\w\\t', 7.5, 'claude', backend)
        assert prompt.endswith(start) and 'EnterWorktree' not in prompt and 'ExitWorktree' not in prompt, prompt
        head = prompt[:-len(start)]
        assert 'D:\\w\\t' in head and '--missing' in head and 'fresh verifier' in head and '{' not in head, head
        assert ('killed at' in head and '$7.5' in head) == (backend == 'claude'), head
        assert ('Set command workdir' in head and 'infra-error' in head) == (backend == 'codex'), head
        # worker-prompt-done-when-and-sites: the two rules the verifier failed most often (2026-12-19)
        assert '"Done when" line you cannot meet' in head and 'never move it into a follow-up' in head, head
        assert 'tools/todo_summary.py <game>` site totals' in head and 'Translator tasks report sites' in head, head
    assert 'verifier session' not in worker_prompt(start, 'wt', 7, None, 'claude')
    selftest_sites()
    with tempfile.TemporaryDirectory() as tmp:
        path = os.path.join(tmp, 'events.jsonl')
        with open(path, 'w', encoding='utf-8') as out:
            print(json.dumps(dict(type='item.completed', item=dict(type='agent_message', text='verdict: pass'))), file=out)
            usage = dict(input_tokens=12, cached_input_tokens=8, output_tokens=6, reasoning_output_tokens=4)
            print(json.dumps(dict(type='turn.completed', usage=usage)), file=out)
        assert final_result(path)['result'] == 'verdict: pass'
        result = final_result(path)
        assert usage_text(result) == 'codex tokens (12 input, 8 cached, 6 output, 4 reasoning), cost unavailable'
        assert usage_text(dict(result, total_cost_usd=0.0123)).endswith('$0.0123')
        assert usage_text(dict(total_cost_usd=1.5)) == '$1.50'
        with open(path, 'a', encoding='utf-8') as out:
            print(json.dumps(dict(type='turn.failed')), file=out)
        assert final_result(path)['is_error']
    text = ['Ran it.', 'check-done-when: fail - expect reads back its own SetGlobal', 'Verdict: FAIL',
            'reasons: the scenario sets X then expects X: {x}']
    f = fields_of(text, VERIFY_CHECKS + ('verdict', 'reasons'))
    assert f['verdict'] == 'FAIL' and f['check-done-when'].startswith('fail') and f['reasons'].endswith('{x}'), f
    # verifier-require-all-checks: verify() merges a pass only with every check answered and none failed
    good = {k: 'pass - ran it' for k in VERIFY_CHECKS}
    good['check-scenarios'] = good['check-behavior'] = good['check-todo-delta'] = 'n/a - none'
    for change, verdict, want in (
            ({}, 'pass', 'merged'),
            ({'check-loosened': '`PASS` - ok'}, 'pass', 'merged'),
            ({'check-followups': None}, 'pass', 'error'),
            ({'check-behavior': None}, 'pass', 'error'),
            ({'check-behavior': 'fail - only a global is read'}, 'pass', 'recorded'),
            ({k: None for k in VERIFY_CHECKS}, 'pass', 'error'),
            ({'check-loosened': 'passable'}, 'pass', 'error'),
            ({'check-loosened': ''}, 'pass', 'error'),
            ({'check-done-when': 'n/a - no such line'}, 'pass', 'error'),
            ({'check-loosened': 'fail - wait raised'}, 'pass', 'recorded'),
            ({'check-loosened': 'fail - wait raised', 'check-followups': None}, 'pass', 'recorded'),
            ({'check-followups': None}, 'fail', 'recorded')):
        lines = [f'{k}: {v}' for k, v in {**good, **change}.items() if v is not None]
        answer = '\n'.join(lines + [f'verdict: {verdict}', 'reasons: none'])
        did, logs = [], []
        with tempfile.TemporaryDirectory() as tmp, patch.dict(
                globals(), LOGS=tmp, STOP=os.path.join(tmp, 'stop'), VERIFY_TRIES=1, log=logs.append,
                claim_of=lambda s: {'worktree': tmp},
                gate_work=lambda *a: '',
                flip_done_state=lambda *a: None, verify_prompt=lambda *a: '', launch=lambda *a, **k: 0,
                note_limit=lambda o: None, final_result=lambda o: {'result': answer},
                _git=lambda *a: subprocess.CompletedProcess(a, 0, '', ''),
                _default_run_finish=lambda s: (did.append('merged') or 0, ''),
                record_fail=lambda wt, s, reasons, checks: did.append('recorded') or 'open'):
            ok = verify(1, None, 't', MODEL, BUDGET)
        assert (did, ok) == (([], False) if want == 'error' else ([want], True)), (change, verdict, did, logs)
        assert want != 'error' or 'VERIFY-ERROR' in logs[-2] and 'unanswered' in logs[-2], logs
        assert 'loosened' not in str(change) or want != 'recorded' or 'wait raised' in logs[-1], logs
    with tempfile.TemporaryDirectory() as wt:
        os.makedirs(os.path.join(wt, '.okf', 'tasks'))
        p = os.path.join(wt, '.okf', 'tasks', 'smoke.md')
        with open(p, 'w', encoding='utf-8', newline='') as fh:
            fh.write('---\r\ntask_state: done\r\n---\r\n# Smoke {stat}\r\n\r\n## Done when\r\nIt works.\r\n')
        for a in (('init', '-q', '-b', 'main'), ('add', '.'), ('commit', '-qm', 'base')):
            assert _git(wt, *a).returncode == 0, a     # signed like any commit (the user's global config)
        prompt = verify_prompt(wt, 'smoke', 3)
        assert '# Smoke {stat}' in prompt and '(no changes)' in prompt and '{slug}' not in prompt, prompt[-400:]
        assert '--loosened`):\n(none found)\n' in prompt and '{loosened}' not in prompt, prompt[-900:]
        head = _git(wt, 'rev-parse', 'HEAD').stdout.strip()
        assert f'commit: {head}' in prompt and '{evidence}' not in prompt, prompt[-1800:]
        assert os.path.exists(os.path.join(wt, 'build', 'verify-evidence', 'evidence.json'))
        with patch.object(receipt, 'evidence', side_effect=OSError('locked')):
            assert 'reports by hand: OSError: locked' in verify_prompt(wt, 'smoke', 3)
        with patch.object(receipt, 'loosened', lambda *a, **k: ['f: removed: x'] * (LOOSENED_MAX + 2)):
            text = verify_prompt(wt, 'smoke', 3)
            assert text.count('f: removed: x') == LOOSENED_MAX and '(2 more: run' in text, text[-900:]
        with patch.object(receipt, 'loosened', side_effect=RuntimeError('no main')):
            assert '(not computed, read the diff by hand: RuntimeError: no main)' in verify_prompt(wt, 'smoke', 3)
        g = verify_prompt(wt, 'smoke', 3, 'gemini')
        for k in VERIFY_CHECKS:         # each check is explained in the prompt, and asked for where no schema does it
            assert f'\n- {k[len("check-"):]}: ' in prompt and f'\n{k}: ...' in g, k
        assert GEMINI_NOTE.strip() in g and wsl_path(paths.VENV) in g and '{max_turns}' not in g \
            and 'capped at' not in g, g[:1200]
        # agy's stream-json result (a fail, then a cut-off run) as final_result reads it
        log_p = os.path.join(wt, '.git', 'agy.jsonl')     # not in the worktree: status must stay clean
        with open(log_p, 'w', encoding='utf-8') as fh:
            fh.write('{"event":"init","init":{}}\nnot json\n' + json.dumps({'event': 'result', 'result': {
                'status': 'SUCCESS', 'response': 'x\nverdict: fail\nreasons: r\n', 'num_turns': 4,
                'usage': {'total_tokens': 9}}}) + '\n')
        r = final_result(log_p)
        assert not r['is_error'] and r['num_turns'] == 4 and r['usage']['total_tokens'] == 9, r
        assert fields_of(r['result'].splitlines(), ('verdict',)) == {'verdict': 'fail'}, r
        with open(log_p, 'a', encoding='utf-8') as fh:
            fh.write(json.dumps({'event': 'result', 'result': {'status': 'SUCCESS', 'response': 'part',
                                                               'finished_reason': 'print_timeout'}}) + '\n')
        assert final_result(log_p)['is_error']
        assert wsl_path('D:\\Downloads\\x y') == '/mnt/d/Downloads/x y'
        assert record_fail(wt, 'smoke', 'r1', {'check-done-when': 'fail - x'}) == 'open'
        assert record_fail(wt, 'smoke', 'r2', {}) == 'needs-user'
        body = open(p, encoding='utf-8', newline='').read()
        assert body.count('## Verifier\r\n') == 1 and 'task_state: needs-user' in body, body
        assert '### Verifier fail 2' in body and '\n' not in body.replace('\r\n', ''), body
        assert _git(wt, 'status', '--porcelain').stdout == '', 'record_fail left changes uncommitted'
        assert _git(wt, 'rev-list', '--count', 'HEAD').stdout.strip() == '3'
    # verifier-gate-refusal-retry: test every refusal kind without touching main or running GemRB
    with tempfile.TemporaryDirectory() as wt2:
        os.makedirs(os.path.join(wt2, '.okf', 'tasks'))
        p2 = os.path.join(wt2, '.okf', 'tasks', 'ref.md')
        with open(p2, 'w', encoding='utf-8', newline='') as fh:
            fh.write('---\ntask_state: done\n---\n# Ref\n')
        for a in (('init', '-q', '-b', 'main'), ('add', '.'), ('commit', '-qm', 'base')):
            assert _git(wt2, *a).returncode == 0, a
        logs = []
        # 1. receipt-stale -> runs --gate ds1, retries finish -> GATE-RETRY
        calls = []
        lbl, ok = handle_finish_refusal(
            1, 'ref', wt2, '1m', 'o.jsonl', 'REFUSED receipt-stale ds1\nstale',
            run_finish=lambda s: (calls.append(('finish', s)) or 0, 'MERGED'),
            run_gate=lambda w, s, g: (calls.append(('gate', g)) or 0, 'ok'),
            run_scenario=lambda w, g, sc: (calls.append(('sc', sc)) or 0, 'ok'),
            log_fn=logs.append)
        assert lbl == 'GATE-RETRY' and ok and calls == [('gate', 'ds1'), ('finish', 'ref')], (lbl, calls)
        assert 'GATE-RETRY' in logs[-1]
        # 2. receipt-missing ds2 -> runs --gate ds2, retries finish -> GATE-RETRY
        calls.clear()
        lbl, ok = handle_finish_refusal(
            1, 'ref', wt2, '1m', 'o.jsonl', 'REFUSED receipt-missing ds2\nmissing',
            run_finish=lambda s: (calls.append(('finish', s)) or 0, 'MERGED'),
            run_gate=lambda w, s, g: (calls.append(('gate', g)) or 0, 'ok'),
            run_scenario=lambda w, g, sc: (0, 'ok'),
            log_fn=logs.append)
        assert lbl == 'GATE-RETRY' and ok and calls == [('gate', 'ds2'), ('finish', 'ref')], (lbl, calls)
        # 2b. finish-retry-merge-main: receipt-stale merges main before the retry gate; receipt-missing does not
        calls.clear()
        lbl, ok = handle_finish_refusal(
            1, 'ref', wt2, '1m', 'o.jsonl', 'REFUSED receipt-stale ds1\nREFUSED receipt-stale ds2\nstale',
            run_finish=lambda s: (calls.append(('finish', s)) or 0, 'MERGED'),
            run_gate=lambda w, s, g: (calls.append(('gate', g)) or 0, 'ok'),
            run_scenario=lambda w, g, sc: (0, 'ok'), log_fn=logs.append,
            merge_main=lambda w: (calls.append(('merge', w)) or True, 'merged main'))
        assert lbl == 'GATE-RETRY' and calls == [('merge', wt2), ('gate', 'ds1'), ('gate', 'ds2'),
                                                 ('finish', 'ref')], (lbl, calls)
        calls.clear()
        handle_finish_refusal(
            1, 'ref', wt2, '1m', 'o.jsonl', 'REFUSED receipt-missing ds1\nmissing',
            run_finish=lambda s: (calls.append(('finish', s)) or 0, 'MERGED'),
            run_gate=lambda w, s, g: (calls.append(('gate', g)) or 0, 'ok'),
            run_scenario=lambda w, g, sc: (0, 'ok'), log_fn=logs.append,
            merge_main=lambda w: (calls.append(('merge', w)) or True, 'merged main'))
        assert calls == [('gate', 'ds1'), ('finish', 'ref')], calls
        # 2c. the merge conflicts -> no gate, no finish: FINISH-REFUSED with a RECONCILE line
        calls.clear()
        lbl, ok = handle_finish_refusal(
            1, 'ref', wt2, '1m', 'o.jsonl', 'REFUSED receipt-stale ds1\nstale',
            run_finish=lambda s: (calls.append(('finish', s)) or 0, 'MERGED'),
            run_gate=lambda w, s, g: (calls.append(('gate', g)) or 0, 'ok'),
            run_scenario=lambda w, g, sc: (0, 'ok'), log_fn=logs.append,
            merge_main=lambda w: (calls.append(('merge', w)) and False, 'conflict in a.txt'))
        assert lbl == 'FINISH-REFUSED' and ok and calls == [('merge', wt2)], (lbl, calls)
        assert 'RECONCILE' in logs[-1] and 'a.txt' in logs[-1], logs[-1]
        # 3. gate-failed flake (rerun passes) -> reruns scenario, runs --gate, retries finish -> GATE-RETRY
        calls.clear()
        lbl, ok = handle_finish_refusal(
            1, 'ref', wt2, '1m', 'o.jsonl', 'REFUSED gate-failed ds1 sc_x\nfailed',
            run_finish=lambda s: (calls.append(('finish', s)) or 0, 'MERGED'),
            run_gate=lambda w, s, g: (calls.append(('gate', g)) or 0, 'ok'),
            run_scenario=lambda w, g, sc: (calls.append(('sc', g, sc)) or 0, 'PASS'),
            log_fn=logs.append)
        assert lbl == 'GATE-RETRY' and ok and calls == [('sc', 'ds1', 'sc_x'), ('gate', 'ds1'), ('finish', 'ref')], (lbl, calls)
        # 4. gate-failed real failure (rerun fails) -> FINISH-REFUSED, ## Finish, open (not VERIFY-FAIL)
        calls.clear()
        lbl, ok = handle_finish_refusal(
            1, 'ref', wt2, '1m', 'o.jsonl', 'REFUSED gate-failed ds1 sc_x\nfailed',
            run_finish=lambda s: (calls.append(('finish', s)) or 0, 'MERGED'),
            run_gate=lambda w, s, g: (calls.append(('gate', g)) or 0, 'ok'),
            run_scenario=lambda w, g, sc: (calls.append(('sc', g, sc)) or 1, 'FAIL'),
            log_fn=logs.append)
        assert lbl == 'FINISH-REFUSED' and ok and calls == [('sc', 'ds1', 'sc_x')], (lbl, calls)
        assert 'FINISH-REFUSED' in logs[-1] and 'VERIFY-FAIL' not in logs[-1]
        # 5. conflict -> FINISH-REFUSED, still open (even on 2nd refusal, never needs-user, never ## Verifier)
        lbl, ok = handle_finish_refusal(
            1, 'ref', wt2, '1m', 'o.jsonl', 'REFUSED conflict tools/foo.py\nconflict',
            run_finish=lambda s: (1, ''), run_gate=lambda w, s, g: (1, ''),
            run_scenario=lambda w, g, sc: (1, ''), log_fn=logs.append)
        assert lbl == 'FINISH-REFUSED' and ok
        # 6. prove-missing -> FINISH-REFUSED, still open (3rd refusal, never needs-user)
        lbl, ok = handle_finish_refusal(
            1, 'ref', wt2, '1m', 'o.jsonl', 'REFUSED prove-missing new_sc\nno prove',
            run_finish=lambda s: (1, ''), run_gate=lambda w, s, g: (1, ''),
            run_scenario=lambda w, g, sc: (1, ''), log_fn=logs.append)
        assert lbl == 'FINISH-REFUSED' and ok
        # 7. unknown refusal -> FINISH-REFUSED
        lbl, ok = handle_finish_refusal(
            1, 'ref', wt2, '1m', 'o.jsonl', 'something unexpected',
            run_finish=lambda s: (1, ''), run_gate=lambda w, s, g: (1, ''),
            run_scenario=lambda w, g, sc: (1, ''), log_fn=logs.append)
        assert lbl == 'FINISH-REFUSED' and ok
        body2 = open(p2, encoding='utf-8').read()
        assert '## Verifier' not in body2 and 'needs-user' not in body2, body2
        assert body2.count('## Finish\n') == 1 and '### Finish refusal 5' in body2 and 'task_state: open' in body2, body2
        assert _git(wt2, 'status', '--porcelain').stdout == ''
    # finish-retry-merge-main: _default_merge_main on a real repo: up to date, a clean merge, a conflict aborted
    with tempfile.TemporaryDirectory() as wm:
        def put(name, text):
            with open(os.path.join(wm, name), 'w', encoding='utf-8', newline='') as fh:
                fh.write(text)
        put('a.txt', 'base\n')
        for a in (('init', '-q', '-b', 'main'), ('add', '.'), ('commit', '-qm', 'base'), ('checkout', '-qb', 'task/t')):
            assert _git(wm, *a).returncode == 0, a
        assert _default_merge_main(wm) == (True, 'main already merged')
        put('b.txt', 'task\n')
        assert _git(wm, 'add', '.').returncode == 0 and _git(wm, 'commit', '-qm', 'task').returncode == 0
        assert _git(wm, 'checkout', '-q', 'main').returncode == 0
        put('c.txt', 'main\n')
        assert _git(wm, 'add', '.').returncode == 0 and _git(wm, 'commit', '-qm', 'main moved').returncode == 0
        assert _git(wm, 'checkout', '-q', 'task/t').returncode == 0
        assert _default_merge_main(wm) == (True, 'merged main')
        assert _git(wm, 'merge-base', '--is-ancestor', 'main', 'HEAD').returncode == 0
        assert os.path.exists(os.path.join(wm, 'c.txt')) and _git(wm, 'status', '--porcelain').stdout == ''
        assert _git(wm, 'checkout', '-q', 'main').returncode == 0
        put('a.txt', 'main side\n')
        assert _git(wm, 'commit', '-qam', 'main a').returncode == 0
        assert _git(wm, 'checkout', '-q', 'task/t').returncode == 0
        put('a.txt', 'task side\n')
        assert _git(wm, 'commit', '-qam', 'task a').returncode == 0
        head = _git(wm, 'rev-parse', 'HEAD').stdout
        ok, note = _default_merge_main(wm)
        assert not ok and 'a.txt' in note, note
        assert _git(wm, 'rev-parse', 'HEAD').stdout == head and _git(wm, 'status', '--porcelain').stdout == ''
        put('a.txt', 'dirty\n')
        assert _default_merge_main(wm) == (False, 'uncommitted changes to tracked files')
    # worker-done-state-precheck: a done outcome left in-progress is flipped before the verifier (CRLF kept);
    # another state, a dirty worktree or a missing file is left alone
    with tempfile.TemporaryDirectory() as wt3:
        os.makedirs(os.path.join(wt3, '.okf', 'tasks'))
        p3 = os.path.join(wt3, '.okf', 'tasks', 'fl.md')
        p4 = os.path.join(wt3, '.okf', 'tasks', 'nu.md')
        with open(p3, 'w', encoding='utf-8', newline='') as fh:
            fh.write('---\r\ntask_state: in-progress\r\n---\r\n# Fl\r\n')
        with open(p4, 'w', encoding='utf-8', newline='') as fh:
            fh.write('---\ntask_state: needs-user\n---\n# Nu\n')
        for a in (('init', '-q', '-b', 'main'), ('add', '.'), ('commit', '-qm', 'base')):
            assert _git(wt3, *a).returncode == 0, a
        assert flip_done_state(wt3, 'nu') is None and flip_done_state(wt3, 'missing') is None
        with open(p4, 'a', encoding='utf-8') as fh:
            fh.write('dirty\n')
        assert flip_done_state(wt3, 'fl') is None, 'flipped in a dirty worktree'
        assert _git(wt3, 'checkout', '--', '.okf/tasks/nu.md').returncode == 0
        assert flip_done_state(wt3, 'fl') == 'flipped'
        body3 = open(p3, encoding='utf-8', newline='').read()
        assert body3 == '---\r\ntask_state: done\r\n---\r\n# Fl\r\n', body3
        assert 'task_state: needs-user' in open(p4, encoding='utf-8').read()
        assert _git(wt3, 'status', '--porcelain').stdout == ''
        assert 'worker said done' in _git(wt3, 'log', '-1', '--format=%s').stdout
        assert flip_done_state(wt3, 'fl') is None, 'flipped twice'

    # worker-gate-every-game: a gate stopped by a missing/stale build builds the game, then gates again
    stale_out = ('STALE BUILD (ds2): no Stage A output in D:\\w\\work\\ds2\\src\n  rebuild: D:\\v\\python.exe '
                 'tools/build_ds2.py ab   (or pass --stale-ok to run anyway)\n')
    assert stale_rebuild(stale_out) == ('build_ds2.py', 'ab'), stale_rebuild(stale_out)
    assert stale_rebuild('STALE BUILD (ds1): x\n  rebuild: v tools\\build_game.py b   (or') == ('build_game.py', 'b')
    assert stale_rebuild('--gate s (ds1): 3 scenario(s)\n1 failed') is None

    class R:
        def __init__(self, rc, out=''):
            self.returncode, self.stdout, self.stderr = rc, out, ''

    def fake(results):
        calls = []

        def run(cmd, **_kw):
            calls.append(os.path.basename(cmd[1]) + ' ' + ' '.join(cmd[2:]))
            return results.pop(0)
        return run, calls
    run, calls = fake([R(2, stale_out), R(0), R(0, 'gate ok')])
    assert _default_run_gate('wt', 's', 'ds2', run=run) == (0, 'gate ok')
    assert calls == ['harness.py --gate s --ds2', 'build_ds2.py ab --full', 'harness.py --gate s --ds2'], calls
    assert stale_rebuild('PARTIAL BUILD (ds1): x\n  rebuild: v tools/build_game.py ab --full   (or') == ('build_game.py', 'ab')
    run, calls = fake([R(2, stale_out), R(1, 'boom')])
    rc, text = _default_run_gate('wt', 's', 'ds2', run=run)
    assert rc == 1 and 'build_ds2.py ab failed' in text and len(calls) == 2, (rc, calls)
    run, calls = fake([R(1, '1 failed')])
    assert _default_run_gate('wt', 's', 'ds1', run=run) == (1, '1 failed') and calls == ['harness.py --gate s'], calls
    # workers-claim-race: one freed task launches one session among several waiting workers
    claims, launched = {}, []

    def check():                        # the dry run: the task is free until a session has claimed it
        return ('t' not in claims, ['no free task'] if 't' in claims else ['WOULD CLAIM t'],
                None if 't' in claims else 't')

    def session(slug):                  # the child: claims a few polls after launch, then works a while
        launched.append(slug)
        time.sleep(0.15)
        claims.setdefault(slug, {'worktree': 'wt'})
        time.sleep(0.3)
        return 'ran'
    results = []
    ths = [threading.Thread(target=lambda: results.append(run_when_free(check, session, claims.get, 5, 0.02)))
           for _ in range(5)]
    for th in ths:
        th.start()
    for th in ths:
        th.join()
    assert launched == ['t'] and sorted(r[0] for r in results) == [False] * 4 + [True], (launched, results)
    assert (True, 'ran') in results and not _launch_lock.locked()
    # a session that never claims holds the lock only WAIT_S; one that ends at once releases it at once
    launched.clear()
    claims.clear()
    t0 = time.time()
    th = threading.Thread(target=run_when_free, args=(check, lambda s: time.sleep(0.6), lambda s: None, 0.2, 0.02))
    th.start()
    time.sleep(0.05)
    assert run_when_free(check, lambda s: 'second', lambda s: None, 0.2, 0.02) == (True, 'second')
    assert time.time() - t0 < 0.5, 'lock held past WAIT_S'
    th.join()
    assert run_when_free(lambda: (False, ['idle'], None), session, claims.get) == (False, ['idle'])
    assert not _launch_lock.locked()
    # worker-structured-results: only a sound report reaches the verifier; a bad one is a failed run
    worker_result.selftest()
    good = {'slug': 't', 'outcome': 'done', 'why': 'ok', 'proposed': [], 'consulted': []}
    for change, task, label, want in (
            ({}, 't', 'DONE', (True, False, False)),
            ({'outcome': 'failed'}, None, 'FAILED', (True, False, False)),
            ({'outcome': 'needs-user'}, None, 'NEEDS-USER', (True, False, False)),
            ({'outcome': 'infra-error'}, None, 'INFRA-ERROR', (False, False, False)),
            ({'slug': 'none', 'outcome': 'no-task'}, 't', 'INVALID-RESULT', (False, False, False)),
            ({'outcome': 'done-ish'}, None, 'INVALID-RESULT', (False, False, False)),
            ({'slug': 'none'}, None, 'INVALID-RESULT', (False, False, False)),
            ({'slug': 'other'}, None, 'INVALID-RESULT', (False, False, False)),
            ({'outcome': 'parked'}, None, 'PARKED', (True, False, False)),
            (None, None, 'NO-SUMMARY', (False, False, False))):
        late = {'type': 'result', 'result': 'The late job is done too.', 'num_turns': 1, 'total_cost_usd': 1}
        first = dict(late, structured_output={**good, **change}) if change is not None else late

        def replay_report(*args, **_kw):
            with open(args[2], 'w', encoding='utf-8') as stream:
                stream.write(json.dumps(first) + '\n' + json.dumps(late) + '\n')
            return 0
        verified, landed, logs = [], [], []
        with tempfile.TemporaryDirectory() as tmp, patch.dict(
                globals(), LOGS=tmp, STOP=os.path.join(tmp, 'stop'), log=logs.append, launch=replay_report,
                claim_task=lambda *a: ('t', tmp, 'CLAIMED t'), park=lambda wid, slug: landed.append('park'),
                land=lambda wid, slug, outcome, out: landed.append(outcome) or True,
                verify=lambda wid, claude, slug, *a: verified.append(slug) or True):
            got = run_session(1, None, task, MODEL, BUDGET, 'claude')
        assert got == want and logs[-1].startswith(f'w1 {label} '), (change, got, logs)
        assert verified == (['t'] if label == 'DONE' else []), (change, verified)
        assert landed == {'NEEDS-USER': ['needs-user'], 'PARKED': ['park']}.get(label, []), (change, landed)
    # workers-permission-false-stop: a sound Codex report stops the supervisor on its `why` only, never on a kb.py
    # pitfall query in `consulted` (2026-12-19: a needs-user report stopped all 8 workers); no report: its raw text
    pitfall = ['kb.py --src pitfalls -- WinError 5', 'Access is denied']
    for change, stops in (({'outcome': 'needs-user', 'consulted': pitfall}, False),
                          ({'outcome': 'failed', 'consulted': pitfall}, False),
                          ({'outcome': 'infra-error', 'consulted': pitfall}, False),
                          ({'outcome': 'infra-error', 'why': 'PermissionError: [WinError 5] Access is denied'}, True),
                          ({'outcome': 'needs-user', 'why': 'git index.lock: Permission denied'}, True),
                          ({'outcome': 'done', 'why': 'Access is denied at first, then fixed'}, False),
                          (None, True)):
        report = {'structured_output': {**good, **change}} if change is not None else {}
        msg = {'type': 'result', 'result': json.dumps(report.get('structured_output') or
                                                       'git: index.lock: Permission denied'), 'num_turns': 1,
               'total_cost_usd': 1, **report}

        def codex_report(*args, **_kw):
            with open(args[2], 'w', encoding='utf-8') as stream:
                stream.write(json.dumps(msg) + '\n')
            return 0
        logs = []
        with tempfile.TemporaryDirectory() as tmp, patch.dict(
                globals(), LOGS=tmp, STOP=os.path.join(tmp, 'stop'), log=logs.append, launch=codex_report,
                claim_task=lambda *a: ('t', tmp, 'CLAIMED t'), park=lambda wid, slug: None,
                land=lambda *a: True, verify=lambda *a: True):
            _permission_failed.clear()
            run_session(1, None, None, MODEL, BUDGET, 'claude', backend='codex')
            assert _permission_failed.is_set() == stops, (change, logs)
    _permission_failed.clear()
    # worker-task-cumulative-budget: worker, verifier and resumed sessions share one cap, then the user is asked
    task_spend.selftest()
    with tempfile.TemporaryDirectory() as tmp:
        wt, logs, caps, merged = os.path.join(tmp, 'wt'), [], [], []
        p = os.path.join(wt, '.okf', 'tasks', 't.md')
        os.makedirs(os.path.dirname(p))
        with open(p, 'w', encoding='utf-8', newline='') as fh:
            fh.write('---\r\ntask_state: done\r\n---\r\n# T\r\n')
        for a in (('init', '-q', '-b', 'main'), ('add', '.'), ('commit', '-qm', 'base')):
            assert _git(wt, *a).returncode == 0, a
        with open(os.path.join(wt, 'edit.py'), 'w') as fh:
            fh.write('a killed session left this')
        _git(wt, 'add', 'edit.py')
        costs = []

        def paid(claude, prompt, out, cwd, model, budget, *a, role='worker', **_kw):
            caps.append((role, budget))
            report = good if role == 'worker' else {
                **{k: {'status': 'pass', 'evidence': 'ran it'} for k in VERIFY_CHECKS}, 'verdict': 'fail',
                'reasons': 'x'}
            with open(out, 'w', encoding='utf-8') as stream:
                print(json.dumps(dict(type='result', result='', structured_output=report,
                                      total_cost_usd=costs.pop(0))), file=stream)
            return 0
        tick = iter(range(100))
        real = time.strftime
        with patch.dict(globals(), LOGS=tmp, STOP=os.path.join(tmp, 'stop'), log=logs.append, launch=paid,
                        claim_task=lambda *a: ('t', wt, 'CLAIMED t'),
                        TASK_BUDGET=None, gate_work=lambda *a: '', claim_of=lambda s: {'worktree': wt, 'started': 1} if s == 't' else None,
                        verify_prompt=lambda *a: '', flip_done_state=lambda *a: None,
                        record_fail=lambda *a: merged.append('fail') or 'open',
                        _git=lambda w, *a: subprocess.CompletedProcess(a, 0, '', '') if a[0] == 'status'
                        else subprocess.run(['git', *a], cwd=w, capture_output=True, text=True)), \
                patch.object(time, 'strftime', lambda f, *a: f'{next(tick)}' if f == '%Y%m%d-%H%M%S' else real(f, *a)):
            def go():
                return run_session(1, None, None, MODEL, 10, 'claude', slug='t')
            costs[:] = [9, 4, 9.5, 3]
            assert go() == go() == (True, False, False), logs
            assert caps == [('worker', 10), ('verifier', 10), ('worker', 10), ('verifier', 7.5)], caps
            costs[:] = [4]                  # resumed with 4.50 left; 0.50 is too little for its verifier
            assert go() == (True, False, False) and caps[4:] == [('worker', 4.5)], (caps, logs)
            assert logs[-1].startswith('w1 BUDGET-NEEDS-USER t: $29.50 of $30 spent, no verifier'), logs
            with open(p, encoding='utf-8', newline='') as fh:
                text = fh.read()
            assert 'task_state: needs-user\r\n' in text and '## Budget\r\n' in text and '\n' not in text.replace(
                '\r\n', ''), text
            assert _git(wt, 'show', '--name-only', '--format=', 'HEAD').stdout.split() == ['.okf/tasks/t.md']
            assert go() == (True, False, False) and len(caps) == 5 and 'no worker session' in logs[-1], logs
            with open(p, 'w', encoding='utf-8', newline='') as fh:     # the user's answer
                fh.write(text.replace('task_state: needs-user', 'budget_usd: 45\r\ntask_state: open', 1))
            costs[:] = [1, 1]
            assert go() == (True, False, False) and caps[5:] == [('worker', 10), ('verifier', 10)], caps
            assert merged == ['fail'] * 3, merged
    selftest_retry(good)
    selftest_gate()
    selftest_interrupted()
    selftest_slots()
    selftest_preflight()
    selftest_names()
    selftest_claims()
    print('workers.py selftest: ok')


def selftest_retry(report):
    """worker-verification-retry: a verifier without a verdict runs again alone, on an unchanged branch only, and a
    later resume goes straight to the verifier. A throwaway repo and claims file; no agent is launched."""
    import tempfile
    from unittest.mock import patch
    import session
    passed = {**{k: {'status': 'pass', 'evidence': 'ran it'} for k in VERIFY_CHECKS}, 'verdict': 'pass', 'reasons': 'ok'}
    limit = {'type': 'rate_limit_event', 'rate_limit_info': {'status': 'rejected', 'resetsAt': time.time() + 7200}}
    with tempfile.TemporaryDirectory() as tmp:
        wt, stop = os.path.join(tmp, 'wt'), os.path.join(tmp, 'stop')
        os.makedirs(os.path.join(wt, '.okf', 'tasks'))
        os.makedirs(os.path.join(tmp, '.git'))
        with open(os.path.join(wt, '.okf', 'tasks', 't.md'), 'w') as f:
            f.write('---\ntask_state: done\n---\n')
        for a in (('init', '-q', '-b', 'main'), ('add', '.'), ('commit', '-qm', 'base')):
            assert _git(wt, *a).returncode == 0, a
        claims = os.path.join(tmp, '.git', 'dsport-claims.json')
        runs, roles, logs, waits, merged, clock = [], [], [], [], [], iter(range(1000))
        real, gates = time.strftime, []

        def session_run(claude, prompt, out, cwd, *a, role='worker', **_kw):
            roles.append(role)
            how = 'ok' if role == 'worker' else runs.pop(0)
            lines = {'crash': [], 'malformed': [dict(type='result', result='', structured_output={'verdict': 'maybe'})],
                     'limit': [limit, dict(type='result', result='', is_error=True)],
                     'turns': [dict(type='result', subtype='error_max_turns', is_error=True)]}.get(how)
            if how == 'dirty':
                with open(os.path.join(wt, '.okf', 'tasks', 't.md'), 'a') as f:
                    f.write('x')
                lines = []
            if how == 'stop':
                open(stop, 'w').close()
                lines = []
            if lines is None:
                lines = [dict(type='result', result='', total_cost_usd=0.1,
                              structured_output=report if role == 'worker' else passed)]
            with open(out, 'w', encoding='utf-8') as f:
                f.writelines(json.dumps(e) + '\n' for e in lines)
            return 0 if how in ('ok', 'malformed') else 1

        def claimed(*_a):
            c = adopt('t', claim_of('t'))
            c.pop('interrupts', None)               # one claim serves every case: not a worker that died that often
            session.save({'t': c})
            return 't', wt, 'CLAIMED t'

        def waited(slug, c, until):
            waits.append(round((until - time.time()) / 60))
            return bool(adopt(slug, c))
        with patch.dict(globals(), MAIN=tmp, LOGS=tmp, STOP=stop, log=logs.append, launch=session_run,
                        claim_task=claimed,
                        hold_claim=waited, verify_prompt=lambda *a: '', _limit_until=0.0,
                        gate_work=lambda *a: gates.pop(0) if gates else '',
                        _default_run_finish=lambda s: (merged.append(s) or 0, '')), \
                patch.multiple(session, CLAIMS=claims, LOCK=claims + '.lock'), \
                patch.object(time, 'strftime', lambda f, *a: f'{next(clock)}' if f == '%Y%m%d-%H%M%S' else real(f, *a)):
            def go(*how):
                global _limit_until
                _limit_until = 0.0
                runs[:] = how
                for x in (roles, logs, waits, merged):
                    x.clear()
                ok = run_session(1, None, None, MODEL, 10, 'claude', slug='t')[0]
                assert not runs, (how, runs, logs)
                return ok, roles.count('worker'), roles.count('verifier'), list(waits), bool(merged)
            session.save({'t': {'worktree': wt, 'started': 1}})
            assert go('crash', 'malformed', 'ok') == (True, 1, 3, [1, 15], True), logs
            assert not os.path.exists(pending_path('t'))
            ok, workers, _, (first, second), done = go('limit', 'crash', 'ok')      # the limit costs no try
            assert (ok, workers, done) == (True, 1, True) and 119 <= first <= 121, (waits, logs)
            assert '0 of 3' in ' '.join(logs) and '1 of 3' in ' '.join(logs), logs
            assert go('turns') == (False, 1, 1, [], False) and not verify_pending('t'), logs
            assert go('crash', 'crash', 'crash') == (False, 1, 3, [1, 15], False) and verify_pending('t'), logs
            assert worker_run.interrupted(claim_of('t')) and 'RELEASED t' in logs[-1], logs  # free without an idle wait
            assert go('ok') == (True, 0, 1, [], True) and 'VERIFY-RESUME' in logs[0], logs   # no worker session
            assert 'adopted' in claim_of('t') and not verify_pending('t')
            assert go('stop') == (True, 1, 1, [1], False) and verify_pending('t'), logs
            os.remove(stop)
            _git(wt, 'commit', '-q', '--allow-empty', '-m', 'someone went on')
            assert not verify_pending('t')                                  # changed work goes to a worker
            assert go('dirty') == (False, 1, 1, [], False) and not verify_pending('t'), logs
            _git(wt, 'checkout', '-q', '--', '.')
            # worker-automated-gate: a stopped gate waits for the next resume, a failed one costs no verifier
            gates[:] = [None]
            open(stop, 'w').close()
            assert verify(1, None, 't', MODEL, 10) and gates and verify_pending('t') and not roles[2:], logs
            os.remove(stop)
            gates[:] = ['ds1 failed']
            assert go() == (True, 0, 0, [], False) and not verify_pending('t'), logs
            with open(os.path.join(wt, '.okf', 'tasks', 't.md')) as f:
                text = f.read()
            assert 'task_state: open' in text and '## Gate\n\n### Gate failure 1 (' in text, text
            assert 'Reason: ds1 failed' in text and not _git(wt, 'status', '--porcelain').stdout, text
            seen = claim_of('t')
            assert adopt('t', dict(seen, adopted=5)) is None and claim_of('t') == seen      # taken over
    with patch.dict(globals(), adopt=lambda s, c: c and c - 1, nap=lambda s: False):
        assert hold_claim('t', 9, 0) and not hold_claim('t', 3, time.time() + 60)


def selftest_sites():
    """sites_missing: a tools/translate/ branch without todo_summary totals in its Result goes back; one with
    them, or one not touching tools/translate/, passes; a Verifier section quoting the rule does not count."""
    import tempfile
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
        wt, cfg = os.path.join(tmp, 'wt'), os.path.join(tmp, 'gitconfig')
        os.makedirs(wt)
        with open(cfg, 'w') as f:              # a throwaway global config, as selftest_claims uses
            f.write('[user]\n name = t\n email = t@example.invalid\n[core]\n autocrlf = false\n')
        env = dict(os.environ, GIT_CONFIG_GLOBAL=cfg, GIT_CONFIG_NOSYSTEM='1')

        def git(*a):
            r = subprocess.run(['git', *a], cwd=wt, capture_output=True, text=True, env=env)
            assert not r.returncode, (a, r.stderr)

        def write(rel, text):
            p = os.path.join(wt, *rel.split('/'))
            os.makedirs(os.path.dirname(p), exist_ok=True)
            with open(p, 'w', encoding='utf-8') as f:
                f.write(text)
        git('init', '-q', '-b', 'main')
        write('.okf/tasks/t.md', 'task_state: done\n')
        git('add', '-A')
        git('commit', '-qm', 'base')
        git('checkout', '-qb', 'task/t')
        write('tools/other.py', 'x\n')
        git('add', '-A')
        git('commit', '-qm', 'other')
        assert sites_missing(wt, 't') == ''
        write('tools/translate/a.py', 'x\n')
        write('.okf/tasks/t.md', 'task_state: done\n**Result:** done.\n\n## Verifier\n'
                                 'Reasons: no todo_summary 905 totals\n')
        git('add', '-A')
        git('commit', '-qm', 'translate')
        assert 'Translator tasks report sites' in sites_missing(wt, 't')
        write('.okf/tasks/t.md', 'task_state: done\n**Result:** done; `todo_summary.py ds1` 905 -> 880 sites '
                                 '(group: cull loops).\n')
        assert sites_missing(wt, 't') == ''
        write('.okf/tasks/t.md', 'task_state: done\n## Result (agent)\ntodo_summary ds1: 905 before, 880 after\n')
        assert sites_missing(wt, 't') == ''
        write('.okf/tasks/t.md', "task_state: done\n## Result\n- Sites, against main's build: DS1 822 -> 820 "
                                 '(`GO of a computed object` 3 -> 2).\n')      # other1-if-not-then-set's wording
        assert sites_missing(wt, 't') == ''
        for other in ('- DS1 suite 340 -> 343 passing.', '- Sites: fewer than before.',
                      '- Fewer sites.\n- DS1 suite 340 -> 343 passing.'):
            write('.okf/tasks/t.md', f'task_state: done\n## Result\n{other}\n')
            assert sites_missing(wt, 't'), other


def selftest_names():
    """workers-unique-names-per-supervisor: a second supervisor started while the first runs takes the next free
    worker numbers (w1-w5, then w6-w10); a dead supervisor's stale status file frees its range; the scaler's target
    and the staggered start count from the pool's own first worker."""
    import tempfile
    from unittest.mock import patch
    with tempfile.TemporaryDirectory() as tmp:
        firsts = []
        for pid in (101, 102):
            board = worker_status.Board()
            with patch.object(os, 'getpid', lambda: pid):
                first = first_worker(tmp)
                board.open(tmp, n=5, first=first)
                board.beat()
            firsts.append(first)
        assert firsts == [1, 6], firsts
        names = [{f'w{i}' for i in range(f, f + 5)} for f in firsts]
        assert not names[0] & names[1], names
        assert first_worker(tmp) == 11
        old = time.time() - worker_status.STALE_S - 5
        os.utime(os.path.join(tmp, 'status-102.json'), (old, old))
        assert first_worker(tmp) == 6                                   # the dead one's range is free again
        with patch.object(os, 'getpid', lambda: 101):
            assert first_worker(tmp) == 1                               # its own status file never counts
    logs = []
    with patch.dict(globals(), log=logs.append, _first=6, _paused=set()), \
            patch.object(worker_scaler, 'target', lambda backend: 2):
        assert scaled_out(7, 'claude') == '' and scaled_out(8, 'claude'), logs
    assert logs == ['w8 paused: the scaled target for claude is 2 (work/worker-scale.json)'], logs


def selftest_preflight():
    """worker-automated-preflight: task_free passes --task on, logs each refusal once and keeps the dry run's answer."""
    from types import SimpleNamespace
    from unittest.mock import patch
    logs, cmds, line = [], [], 'PREFLIGHT x refused: no `size:`'
    answers = [(0, 'WOULD CLAIM y (agent claude)\n', line + '\n'), (1, '', line + '\nno free ready task\n'),
               (1, '', 'PREFLIGHT z refused: no `size:`\nz fails the worker preflight\n')]

    def run(cmd, **_kw):
        cmds.append(cmd)
        rc, out, err = answers.pop(0)
        return SimpleNamespace(returncode=rc, stdout=out, stderr=err)
    with patch.dict(globals(), log=logs.append, _refused=set(), supervisor_stopped=lambda: False), \
            patch.object(subprocess, 'run', run):
        assert task_free() == (True, ['WOULD CLAIM y (agent claude)'], 'y')
        assert task_free() == (False, ['no free ready task'], None)
        assert task_free('claude', 'z') == (False, ['z fails the worker preflight'], None)
    assert logs == [line, 'PREFLIGHT z refused: no `size:`'], logs
    assert '--task' not in cmds[0] and cmds[2][-2:] == ['--task', 'z'], cmds


def selftest_slots():
    """worker-resource-scheduler: two workers with one session slot never overlap, a verifier included (it runs
    inside run_session); one waiting for a slot or for memory leaves at once when the workers are stopped."""
    import tempfile
    from unittest.mock import patch
    with tempfile.TemporaryDirectory() as tmp:
        stop, seen, most, mem, logs = os.path.join(tmp, 'stop'), [], [], [99.0], []

        def session_run(wid, *a):
            seen.append(wid)
            most.append(len(seen))
            time.sleep(0.4)
            seen.remove(wid)
            return True, False, False

        def loops(*wids, task=None):
            ts = [threading.Thread(target=work_loop, args=(w, None, 1, True, task, MODEL, 10, 'claude', 'claude'),
                                   daemon=True) for w in wids]
            for t in ts:
                t.start()
            return ts

        def ended(ts):
            for t in ts:
                t.join(15)
            return not any(t.is_alive() for t in ts)
        with patch.dict(globals(), STOP=stop, NAP_S=0.05, log=logs.append, run_session=session_run, _limit_until=0.0,
                        task_free=lambda b, t=None: (t != 'bad', ('why',), None), claim_of=lambda s: None), \
                patch.multiple(paths, SESSION_SLOTS_DIR=os.path.join(tmp, 'slots'), SESSION_SLOTS=1), \
                patch.multiple(resources, available_gb=lambda: mem[0], POLL_S=0.05):
            assert ended(loops(1, 2)) and most == [1, 1], most
            mem[0] = 1.0
            assert ended(loops(1, task='t')) and len(most) == 3, logs       # a --task does not wait for memory
            assert ended(loops(1, task='bad')) and len(most) == 3, most      # refused by the preflight: no session
            assert 'w1 NOT-STARTED bad: why' in logs, logs
            held = loops(1)                                                 # takes the slot, waits for memory
            time.sleep(0.5)
            queued = loops(2)                                               # waits for the slot
            time.sleep(0.5)
            assert held[0].is_alive() and queued[0].is_alive() and len(most) == 3, logs
            open(stop, 'w').close()
            assert ended(held + queued) and len(most) == 3 and 'waiting for memory' in ' '.join(logs), logs


def selftest_gate():
    """gate_work with a stand-in session.py: passed, failed with its output, an older worktree, hung and stopped."""
    import tempfile
    from unittest.mock import patch
    with tempfile.TemporaryDirectory() as tmp:
        tool, stop, logs = os.path.join(tmp, 'tools', 'session.py'), os.path.join(tmp, 'stop'), []
        os.makedirs(os.path.dirname(tool))

        def go(body, **more):
            with open(tool, 'w') as f:
                f.write('import sys, time\n' + body)
            with patch.dict(globals(), LOGS=tmp, STOP=stop, NAP_S=0.2, log=logs.append, **more):
                return gate_work(1, 't', tmp)
        assert go("assert sys.argv[1:] == ['gate', 't', '--missing']") == '' and 'GATE-PASSED t' in logs[-1], logs
        assert go("assert sys.argv[1:] == ['gate', 't', '--build']") == '', logs     # forked before --missing
        # gate-excuse-main-failures: only MAIN-FAIL failures: session.py gate exits 0, a pass naming them
        assert go("print('GATE ds1: MAIN-FAIL sc_m: main fails it too'); print('GATE t: passed for ds1')") == '' \
            and 'GATE-PASSED t' in logs[-1] and 'MAIN-FAIL' in logs[-1] and 'sc_m' in logs[-1], logs
        why = go("print('x' * 5000); sys.exit('GATE t: failed: ds1')")
        assert 'exit 1' in why and why.endswith('GATE t: failed: ds1') and len(why) < GATE_TAIL + 400, why
        t0 = time.time()
        assert go('time.sleep(60)', GATE_MAX_MIN=0.01).startswith('no end after'), logs
        open(stop, 'w').close()
        assert go('time.sleep(60)') is None and 'GATE-STOPPED t' in logs[-1], logs
        assert time.time() - t0 < 30 and not _procs, 'left running'


def selftest_interrupted():
    """worker-interrupted-claim-recovery: a real session process that claims a task and dies: while it runs the claim
    is held, the build it left is killed, and the claim is free as soon as run_session returns."""
    import tempfile
    from unittest.mock import patch
    if os.name != 'nt':
        return
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
        os.makedirs(os.path.join(tmp, '.git'))
        claims, job = os.path.join(tmp, '.git', 'dsport-claims.json'), os.path.join(tmp, 'harness.py')
        with open(job, 'w') as f:
            f.write('import time; time.sleep(120)')
        body = ('import json, os, subprocess, sys, time; sys.stdin.read(); sys.path.insert(0, sys.argv[1]); '
                'import worker_run; run = os.environ["DS_WORKER_RUN"]; p = subprocess.Popen([sys.executable, sys.argv[3]]); '
                'c = {"run": run, "worktree": sys.argv[1], "started": 1, "held": not worker_run.gone(run), "job": p.pid}; '
                'json.dump({"t": c}, open(sys.argv[2], "w")); time.sleep(1); os._exit(3)')
        real, logs = subprocess.Popen, []

        def popen(cmd, **kw):
            if cmd[0] == 'fake-claude':         # the base interpreter: a venv python.exe is a launcher with a child
                cmd = [getattr(sys, '_base_executable', sys.executable), '-c', body,
                       os.path.dirname(os.path.abspath(__file__)), claims, job]
                kw['cwd'] = tmp
            return real(cmd, **kw)
        with patch.dict(globals(), MAIN=tmp, LOGS=tmp, STOP=os.path.join(tmp, 'stop'), log=logs.append,
                        claim_task=lambda *a: ('t', tmp, 'CLAIMED t')), patch.object(subprocess, 'Popen', popen):
            assert run_session(1, 'fake-claude', None, MODEL, 10) == (False, False, False), logs
            c = claim_of('t')
            assert c['held'] and worker_run.interrupted(c) and 'RELEASED t' in logs[-1], (c, logs)
            assert worker_run.created(c['job']) == 0 and 'left running' in ' '.join(logs), logs
            os.remove(claims)
            with patch.dict(globals(), launch=lambda c, p, out, *a, **k: open(out, 'w').close() or 1):
                run_session(1, 'fake-claude', None, MODEL, 10)
            assert 'RELEASED' not in logs[-1] and len(os.listdir(os.path.join(tmp, 'runs'))) == 1, logs


def selftest_claims():
    """worker-supervisor-claims: the real session.py in a throwaway main (tools/ copied, one text file per task):
    run_session claims, starts the session in the new worktree, and merges, gates, sends back or parks by its report."""
    import tempfile
    from unittest.mock import patch
    here = os.path.dirname(os.path.abspath(__file__))
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
        main_dir, cfg, stop = os.path.join(tmp, 'main'), os.path.join(tmp, 'gitconfig'), os.path.join(tmp, 'stop')
        tasks = os.path.join(main_dir, '.okf', 'tasks')
        os.makedirs(tasks)
        shutil.copytree(here, os.path.join(main_dir, 'tools'), ignore=lambda d, names: [
            n for n in names if not (n.endswith('.py') or n == 'hooks')])
        venv = os.path.join(main_dir, '.venv', 'Scripts', 'python.exe')
        os.makedirs(os.path.dirname(venv))
        open(venv, 'w').close()                 # the preflight looks for it; nothing here runs it
        with open(cfg, 'w') as f:
            f.write('[user]\n name = t\n email = t@example.invalid\n[core]\n autocrlf = false\n')
        with open(os.path.join(main_dir, '.gitignore'), 'w') as f:
            f.write('.claude/\n.venv/\nSESSION.md\nwork/\nbuild/\n__pycache__/\n')
        for n, slug in enumerate(('a-done', 'b-asks', 'c-lies', 'd-parks', 'e-verified'), 1):
            with open(os.path.join(tasks, slug + '.md'), 'w', newline='\n') as f:
                f.write(f'---\ntype: task\ntitle: T\ndescription: D\ntask_state: open\npriority: {n}\nsize: S\n'
                        f'touches: [{slug}.txt]\nverify_none: a text file\n---\n\n# T\n\nWrite {{budget}}.\n')
        logs, seen, plan = [], [], {}

        def agent(claude, prompt, out, cwd, *a, **_kw):
            slug = os.path.basename(cwd)
            seen.append((slug, prompt))
            state, outcome = plan[slug]
            with open(os.path.join(cwd, slug + '.txt'), 'w') as f:
                f.write('work')
            p = os.path.join(cwd, '.okf', 'tasks', slug + '.md')
            with open(p, encoding='utf-8') as f:
                body = f.read()
            assert claim_of(slug)['run'] == current_run() and ('RESUME' in prompt or 'task_state: in-progress' in body), body
            with open(p, 'w', encoding='utf-8', newline='\n') as f:
                f.write(re.sub(r'(?m)^task_state: \S+', f'task_state: {state}', body, count=1))
            if outcome != 'parked':
                _git(cwd, 'add', '-A')
                assert _git(cwd, 'commit', '-qm', slug).returncode == 0
            with open(out, 'w', encoding='utf-8') as f:
                json.dump(dict(type='result', result='', total_cost_usd=0.1, structured_output=dict(
                    slug=slug, outcome=outcome, why='x', proposed=[], consulted=[])), f)
            return 0

        def in_main(slug):
            shown = _git(main_dir, 'show', f'HEAD:.okf/tasks/{slug}.md').stdout
            return re.search(r'(?m)^task_state: (\S+)', shown).group(1), os.path.exists(
                os.path.join(main_dir, slug + '.txt'))

        def go(slug, state, outcome, verifier=None):
            plan[slug] = state, outcome
            logs.clear()
            return run_session(1, None, None, MODEL, 10, verifier, slug=slug)
        with patch.dict(os.environ, {'GIT_CONFIG_GLOBAL': cfg, 'GIT_CONFIG_NOSYSTEM': '1'}), \
                patch.object(paths, 'VENV', sys.executable), patch.dict(
                    globals(), MAIN=main_dir, SESSION=os.path.join(main_dir, 'tools', 'session.py'), LOGS=tmp,
                    STOP=stop, log=logs.append, launch=agent):
            subprocess.run([sys.executable, 'tools/okf_tasks.py'], cwd=main_dir, capture_output=True)     # the board
            for a in (('init', '-q', '-b', 'main'), ('add', '-A'), ('commit', '-qm', 'base')):
                assert _git(main_dir, *a).returncode == 0, a
            done = (True, False, False)
            assert go('a-done', 'in-progress', 'done') == done, logs            # --verifier off
            assert in_main('a-done') == ('done', True) and not claim_of('a-done'), logs
            assert 'GATE-PASSED a-done' in ' '.join(logs) and 'MERGED a-done' in ' '.join(logs), logs
            start = seen[0][1].split('`session.py start` printed:\n')[1]
            assert start.startswith('CLAIMED a-done') and 'Write {budget}.' in start, start
            assert go('b-asks', 'needs-user', 'needs-user', 'claude') == done, logs     # merged, no verifier
            assert in_main('b-asks') == ('needs-user', True) and not claim_of('b-asks'), logs
            assert go('c-lies', 'done', 'needs-user', 'claude') == done, logs   # said one thing, committed another
            assert in_main('c-lies') == ('open', False) and claim_of('c-lies'), logs
            assert go('c-lies', 'needs-user', 'failed') == done and 'RESUME c-lies' in seen[-1][1], logs  # kept, resumed
            assert in_main('c-lies') == ('open', False) and claim_of('c-lies'), logs
            assert go('d-parks', 'in-progress', 'parked', 'claude') == done and claim_of('d-parks')['parked'], logs
            assert 'wip(d-parks)' in _git(main_dir, 'log', '-1', '--format=%s', 'task/d-parks').stdout, logs
            assert go('d-parks', 'done', 'done') == done and in_main('d-parks') == ('done', True), logs
            with patch.dict(globals(), verify=lambda wid, c, slug, *a: merge(wid, slug, claim_of(slug)['worktree'],
                                                                             'VERIFIED', '', '')):
                assert go('e-verified', 'done', 'done', 'claude') == done, logs
            assert in_main('e-verified') == ('done', True) and 'VERIFIED e-verified' in ' '.join(logs), logs
            n = len(seen)
            assert go('e-verified', 'done', 'done') == (True, True, False) and len(seen) == n, logs   # none free
            assert 'NO-TASK' in logs[0], logs


def main(args):
    global MAX_TURNS, TASK_BUDGET, _first
    if args[:1] == ['--selftest']:
        return selftest()
    if args[:1] == ['--watch']:
        return watch(args[1] if len(args) > 1 else None)
    n, idle, once, task, model, budget, verifier = 3, 15, False, None, MODEL, BUDGET, 'claude'
    backend = 'claude'
    it = iter(args)
    for a in it:
        if a == '-n':
            n = int(next(it))
        elif a == '--model':
            model = next(it)
        elif a in ('--budget', '--task-budget'):
            try:
                usd = float(next(it, ''))
                if not math.isfinite(usd) or usd <= 0:
                    raise ValueError
            except ValueError:
                sys.exit(f'{a} requires a finite positive dollar amount')
            if a == '--budget':
                budget = usd
            else:
                TASK_BUDGET = usd
        elif a == '--max-turns':
            try:
                MAX_TURNS = int(next(it, ''))
                if MAX_TURNS <= 0:
                    raise ValueError
            except ValueError:
                sys.exit('--max-turns requires a positive integer')
        elif a == '--idle-min':
            idle = float(next(it))
        elif a == '--once':
            once = True
        elif a == '--backend':
            backend = next(it, '')
            if backend not in ('claude', 'codex'):
                sys.exit('--backend takes claude or codex')
        elif a == '--verifier':
            verifier = next(it, '')
            if verifier not in ('claude', 'gemini', 'codex', 'off'):
                sys.exit('--verifier takes claude, gemini, codex or off')
            verifier = None if verifier == 'off' else verifier
        elif a == '--task':
            task, n = next(it), 1
        else:
            sys.exit(__doc__)
    if backend == 'codex' and '--verifier' not in args:
        verifier = 'codex'
    if backend == 'codex' and '--model' in args:
        sys.exit('--model applies to Claude workers only. Codex pricing is pinned to ' + codex_limits.MODEL)
    for tool in ('claude', 'codex'):
        if tool in (backend, verifier) and not shutil.which(tool):
            sys.exit(f'{tool} is not on PATH')
    claude = shutil.which('claude')
    os.makedirs(LOGS, exist_ok=True)
    if os.path.exists(STOP):
        os.remove(STOP)
    engine = codex_limits.MODEL if backend == 'codex' else model
    settings = f'{engine}, {MAX_TURNS} turns, ${budget:g} list price per session, ${TASK_BUDGET or TASK_SESSIONS * budget:g} per task'
    with buildlock.held(LOGS, 'worker names', name='.worker-names.lock'):     # two supervisors starting at once
        _first = first_worker(LOGS)
        _board.open(LOGS, n=n, first=_first, engine=engine, verifier=verifier, max_turns=MAX_TURNS, budget=budget,
                    backend=backend, scaled=not (once or task))
        _board.beat()                       # status-<pid>.json claims the range before the lock is let go
    log(f'starting {n} worker(s) w{_first}-w{_first + n - 1}{" for " + task if task else ""} on {settings}'
        f'{", verifier " + verifier if verifier else ", verifier OFF"}; '
        f'stop with: New-Item "{STOP}"; proposed tasks waiting: {proposed_count()} (okf_tasks.py --proposed)')
    threads = [threading.Thread(target=worker, args=(i, claude, idle, once, task, model, budget, verifier, backend),
                                daemon=True)
               for i in range(_first, _first + n)]
    for t in threads:
        t.start()
    if not (once or task):
        threading.Thread(target=keep_scaled, daemon=True).start()
    try:
        beat = sampled = 0.0
        while any(t.is_alive() for t in threads):
            if time.time() - sampled >= worker_status.SAMPLE_S:
                _board.track()
                sampled = time.time()
            if time.time() - beat >= worker_status.BEAT_S:
                _board.beat()
                beat = time.time()
            time.sleep(1)
    except KeyboardInterrupt:
        with _lock:
            for p in _procs:
                p.kill()
        log('interrupted: running sessions killed (the next start resumes their claims)')
    _board.close()
    log(f'workers stopped; proposed tasks waiting: {proposed_count()} (okf_tasks.py --proposed)')
    if _permission_failed.is_set():
        sys.exit(PERMISSION_EXIT)
    if _accounting_failed.is_set():
        sys.exit(codex_limits.ACCOUNTING_EXIT)


if __name__ == '__main__':
    main(sys.argv[1:])
