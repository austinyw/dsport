---
type: playbook
title: "Task workflow"
description: "How a session plans work into atomic tasks in /tasks/, picks one, works it and closes it."
status: draft
tags: [workflow, tasks, planning]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-11-24T07:51:15Z
sources:
  - id: plan-md
    resource: git:77ea09f:PLAN.md
    title: "PLAN.md §7 checklist (removed; replaced by /tasks/)"
---

# Task workflow

All open work lives in [/tasks/](/tasks/index.md), one concept per task. The board is generated: never edit `tasks/index.md` by hand.

## Task fields
| Field | Meaning |
|---|---|
| `task_state` | `open`, `in-progress`, `done`, `needs-user` (a decision or check only the user can give), `later` (epic, to be split) |
| `priority` | 1 first … 10 last (user decision, 2026-12-01; was 1–3). 1: breaks the game or the workflow now; 2–3: next up; 4–6: planned; 7–10: someday. |
| `size` | S (under an hour), M (a session), L (several sessions; split if you can) |
| `depends_on` | tasks that must be `done` first. A task with none open is **ready**. |
| `touches` | the repo files/directories it mainly edits. Two tasks may run in parallel only if their `touches` do not overlap. |

Body: Goal, Context (links to the concepts to read first), Approach (a suggested plan, not binding), Done when (the acceptance check, normally a harness scenario), Depends on.

## Commands (from dsport/)
- `.venv/Scripts/python.exe tools/okf_tasks.py` rewrites the board and prints counts.
- `… tools/okf_tasks.py --ready` lists ready tasks by priority.
- `… tools/okf_tasks.py --plan N` picks up to N ready tasks with disjoint `touches` (tasks that do not conflict, e.g. to batch into one session).
- `… tools/okf_tasks.py --check` fails on unknown dependencies or cycles.

## Taking a task
1. Read [Working rules](/project/working-rules.md) and the concepts the task links under Context. `session.py start` prints two lines that say how much building and testing the task needs (scoped-baseline, 2026-12-03):
   - `BUILD needed (touches ...)` / `BUILD not needed` / `BUILD unknown (new task)`: from the task's `touches` (`buildstamp.touched_inputs`). Needed when a touched path is a build input (`gemrb/`, `patches/`, a `tools/` file the build imports), a scenario (`tests/`) or a tool checked only by running GemRB (`buildstamp.RUN_TOOLS`: the harness, `play2scenario.py`, `gemrb_*` tests, `tools/blender/`). A task that touches none of them (notes, research, `.okf/`, dev tools, upstream work in `gemrb-wt/`) skips the worktree build and the suite. If the work then needs one, add the path to `touches` and build. A task with no `touches` counts as needing a build.
   - `BASELINE ...`: main's last `tools/harness.py --all`, which `mainbuild.py` runs in the background on main's freshly built game whenever the game or the scenarios change. It stands in for a run of your own before you change anything: scenarios it lists as failing on main are not yours to fix (unless that is the task). When it says `none for this commit` or `being made` and the task needs a build, build and run `tools/harness.py --all` yourself first ([Scenario format](/testing/scenario-format.md)).
2. Set `task_state: in-progress` and regenerate the board.
3. Work. Edit only what the task needs; if you must touch a file outside `touches`, add it to the list.
4. Prove it: add or extend a scenario that shows the behaviour (the "Done when" line).
5. Write what you learned into the relevant concept (not into the task), set `task_state: done`, add a one-line result under the task's Goal, regenerate the board, commit (one commit per task, message names the task slug).
6. New work you discover becomes a new task file with honest `depends_on` and `touches`, written without asking the user, in this task's commit (AGENTS.md, "File follow-up tasks yourself"); a decision only the user can make becomes `needs-user`, with the question in the body, and the work that waits for it is filed as a task depending on it.

## Planning
- Each session works one task at a time in its own worktree; several sessions may run in parallel (see below). Subagents are not used (user instruction, 2026-11-24).
- Before starting a request, plan it: split it into atomic tasks (one goal, one acceptance check, one commit each) with honest `depends_on` and `touches`, then take them in dependency order.
- `touches` still matters: it shows which tasks can be batched and which files several tasks regenerate (e.g. `gemrb/override/action.ids`).
- Long dependency chains: items ([Convert DS items to ITM](/tasks/item-itm-conversion.md) → [GIVE/TAKE/SEARCH/DROP](/tasks/item-script-actions.md) → [USEWITH replies](/tasks/usewith-dialogue-replies.md)) and the installer ([plaintext areas](/tasks/plaintext-areas.md) → [stage split](/tasks/installer-stage-split.md) → [round trip](/tasks/round-trip-test.md)).

## Parallel sessions (worktrees)
Every task is worked in its own git worktree (default `dsport/.claude/worktrees/<slug>`, or `$DS_WORKTREES/<slug>`; branch `task/<slug>`), and several sessions may run at once. Sessions manage this themselves with `tools/session.py`; the loop is in `AGENTS.md` ("Session loop"), with harness-specific notes in `CLAUDE.md` (Claude Code on Windows PowerShell CLI) and `GEMINI.md` (Antigravity on WSL under Windows).
- **Claims** keep sessions apart: `session.py start` takes a lock, reads `<main>/.git/dsport-claims.json` (shared by all worktrees, never committed) and claims the first ready task that is not held and whose `touches` overlap no held task (so honest `touches` matter more than ever). A task tagged `claude-only` or `gemini-only` goes only to that harness: `start` takes the caller from `--agent claude|gemini`, else `CLAUDECODE` (Claude Code) or `ANTIGRAVITY_AGENT` / a launch from WSL (Antigravity), and skips the other's tasks when resuming orphans, picking, and on `--task`; `okf_tasks.py --ready` marks them `(gemini only)`. `start --dry-run` prints `WOULD CLAIM`/`WOULD RESUME` and changes nothing (also from a worktree). `start`, `finish`, `drop`, `status`: an unknown option, a missing value or `-h/--help` prints the usage and exits 2 without touching claims. `okf_tasks.py --ready/--plan` also skip held tasks; the board (`index.md`) shows only committed states.
- **Orphans**: a claim whose worktree saw no change (sources, `SESSION.md`, git index, harness run, GemRB.log) for 2 h belongs to a stopped session; the next `start` adopts it (once) and that session continues from the worktree's `SESSION.md`. `start` skips claims whose worktree is gone or no longer registered with git.
- **Finish**: `session.py finish <slug>` merges `--no-ff` into main, regenerates the board (an `index.md` conflict is resolved that way; any other conflict aborts the merge), removes the worktree's `build/`/`work/`, the worktree and the branch, and releases the claim. Before leaving the worktree and running `finish` or `drop`, stop every background task still running (`TaskStop` in Claude Code, `manage_task kill` in Antigravity): a background task started in the worktree keeps the folder open on Windows even after the main shell leaves it, and wait loops must rely on the task's completion notification or match a line the tool actually prints (e.g. `built ` for `build_game.py`) so they cannot poll forever. If Windows still refuses to delete the folder after git unregisters the worktree, `finish` and `drop` warn about the leftover folder and still delete the branch and release the claim; retrying `finish` on a branch already merged into main completes the cleanup.
- **Main's game is rebuilt on finish** (main-build-stale; in the background since concurrent-main-rebuilds, 2026-12-01): after the merge, `finish` queues a rebuild and returns within seconds (`tools/mainbuild.py`). It sets `build/.rebuild.pending` and starts a detached `mainbuild.py serve` unless one already holds `build/.rebuild.lock`. That one rebuilder builds main's current sources when `tools/buildstamp.py` says stale (Stage A+B when a `tools/` file the build imports changed (`buildstamp.build_modules`, the import closure of `build_game.py`: test and dev tools never count; build-queue-slow, 2026-12-03), else Stage B; log `build/build_last.txt`, its own log `build/rebuild.log`) into the staging `build/.next`, then swaps `ds1/`, `gui/`, the cfgs and `BUILD_STAMP.json` into `build/` (saves, cache, playlogs stay). Merges landing during a build coalesce into one more build at the end. A failed build or a failed swap leaves main's previous game in place and playable; while the user's game runs from main's build the swap waits (a newer merge rebuilds `.next` first). `session.py status` prints `main build: <state>` and `baseline: <main's last --all result>` (queued, running, built, failed, waiting-for-game, swap-failed, up-to-date), and the next `finish` repeats a failed state as a NOTE. `session.py rebuild` queues one by hand, `rebuild --wait` builds in the foreground; `finish --no-build` skips it. Stage A still writes main's `work/` (into `work/ds1/src.next`, swapped in at its end, so lock-free readers such as a worktree's harness keep the previous output meanwhile), which `WORK/.build.lock` (`tools/buildlock.py`, main-rebuild-race) keeps to one build at a time, so a manual `build_game.py` in main and the rebuilder run one after the other. A failed rebuild only warns (the merge stands): fix it as new work.
- Worktrees are created by `session.py start` (`git worktree add` from main's HEAD, since this repo has no remote). Always run mutating `session.py` commands (`start`, `finish`, `drop`) with Windows `.venv/Scripts/python.exe` so `.git/worktrees` and `dsport-claims.json` keep Windows paths shared by both WSL and Windows harnesses.
- Every build, test run and log goes to the worktree's own `build/` (`tools/paths.py`; GUIScripts deploy to `build/gui`, not the GemRB folder). `extract/`, `ref/` and `.venv/` come from the main checkout (`session.py start` prints `VENV <path>`). A worktree build is a full one (~105 s, ~1.5 GB): build before running scenarios, and only when `start` printed `BUILD needed` (or the work turned out to need it).
- Timing flakes (hostile_turn, set_door) may show up more often while two games run: rerun before investigating.

## Unattended workers (worker-supervisor, 2026-12-01)
`tools/workers.py` runs the session loop without the user: from the main checkout in a plain PowerShell window, `.venv/Scripts/python.exe tools/workers.py -n 3` starts 3 workers (20 s apart). Each worker loops: `session.py start --dry-run --agent claude`; when a task or an orphan is free it runs `claude -p --permission-mode auto --output-format stream-json --verbose` in the main checkout with a fixed prompt: do ONE task through the AGENTS.md loop, turn a blocker into `needs-user` (questions in the task file) instead of waiting, finish, stop. Every task therefore gets a fresh context (the manual `/clear`). Nothing free: the worker sleeps `--idle-min` (15) and looks again; a failed run (a usage limit, a crash) backs off, doubling up to 60 min.
- `--once`: each worker does at most one task. `--task <slug>`: one worker does that task once (testing, a hand-picked task).
- Stop gently: `New-Item D:\Downloads\gemrb\dsport\work\workers.stop` (workers exit after their task). Ctrl+C kills the running sessions; their claims and `SESSION.md` stay and are adopted as orphans after 2 h.
- Logs: `work/worker-logs/summary.log`, one line per session: worker, label, minutes, turns, the session's slug/outcome/why/filed lines; `w<N>-<stamp>.jsonl` holds the session's stream-json events, written live (the last is the result). Labels: `DONE`, `NEEDS-USER`, `FAILED` (the session's own outcome), `NO-TASK` (it claimed nothing, e.g. a `--task` whose `touches` overlap a held task; the line says why), `NO-SUMMARY` (it ended without the closing lines), `ERROR` (the run itself failed). Watch it with `Get-Content D:\Downloads\gemrb\dsport\work\worker-logs\summary.log -Wait -Tail 20`; follow a running session (one line per tool call or text) with `.venv/Scripts/python.exe tools/workers.py --watch [LOG]`, default the newest log. What needs the user shows on the board's "Needs the user" section; `session.py status` shows what is in flight.
- Quiet: `claude -p` still runs every settings.json hook, so the child environment sets `CLAUDE_HEADLESS_WORKER=1` and the user's notification hooks (`~/.claude/hooks/ding-when-idle.ps1`, `tab-attention.ps1`) exit on it (user instruction, 2026-12-01: workers must not ding). The repo's guard hooks still run.
- The child environment drops `CLAUDECODE`, so `workers.py` also runs from inside a Claude session (the smoke test did), but a separate window is the normal way.

## Ideas
The user drops ideas into [the ideas inbox](/ideas/inbox.md). At the start of a session, turn each into an idea concept in `/ideas/` (`idea_state: open`); when accepted, link or create the tasks and set `idea_state: accepted`; when rejected, set `rejected` with the reason. Remove handled bullets from the inbox.
