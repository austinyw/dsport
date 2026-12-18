---
type: playbook
title: "Working rules"
description: "How sessions work on dsport: commits, testing, editing, focus, token use."
status: draft
tags: [workflow, rules]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-11-24T07:51:15Z
sources:
  - id: plan-md
    resource: git:77ea09f:PLAN.md
    title: "PLAN.md §4 tooling lessons and §7 (removed; content moved here)"
  - id: features-md
    resource: git:77ea09f:FEATURES.md
    title: "FEATURES.md (removed)"
---

# Working rules

Applies to every session (subagents are not used). How to pick work: [Task workflow](/project/task-workflow.md).

## Ownership (user instruction, 2026-11-28)
You are responsible for maintaining the dsport code base: tools, port content, scenarios and the OKF bundle. Keep it healthy without being asked: fix what you break, clean up or refactor what has grown hard to work with, keep docs and tasks current, and file tasks for problems you notice. GemRB is not ours. Never modify the shipped engine or its source worktree `D:\Downloads\gemrb\gemrb-wt\ship`. An engine change becomes a task: an upstream PR or a custom build, decided by the user. The one GemRB git clone is `D:\Downloads\gemrb\gemrb` (remotes `origin` = the user's fork, `upstream` = gemrb/gemrb): read upstream code there, and stage each upstream MR in its own worktree `D:\Downloads\gemrb\gemrb-wt\pr-<slug>` (see `.okf/reference/gemrb-upstream-mrs.md`). GemRB builds go only to `D:\Downloads\gemrb\gemrb-build`, the original games are in `D:\Downloads\gemrb\games` (full layout: `.okf/reference/repository-layout.md`).

## Native engine features first (user instruction, 2026-11-26)
Wherever possible, use what GemRB already does: IE formats and fields, 2DA tables, `unhardcoded/` and gem-*.ini flags, script actions/triggers, GUIScript APIs. Don't build a parallel mechanism in scripts or Python. Before a new mechanism, check [GemRB reference](/reference/gemrb-reference.md): the local `doc/en` (Engine/, Tables/), then the shipped source `D:\Downloads\gemrb\gemrb-wt\ship` and the web docs. When the engine can't do it, write down why in the task's Result.

## Never modify GemRB (user instruction, 2026-11-26)
The port must run on other people's stock GemRB installs. Never edit GemRB's binaries, core code, or its shipped files outside our game folder; all fixes go into dsport's tools and the files they generate (override, GUIScripts/darksun, cfg). When GemRB rejects our data (e.g. an assertion), fix the data we write. For inspecting upstream GemRB master or staging commits on branches for upstream MRs (once the user decides on an engine change), use the GemRB clone `D:\Downloads\gemrb\gemrb` with one worktree per MR, `D:\Downloads\gemrb\gemrb-wt\pr-<slug>` from `upstream/master`; keep `D:\Downloads\gemrb\gemrb-wt\ship` (which matches our shipped 0.9.5 binary) read-only.

## Git
- dsport is a local git repo (no remote). **Commit after each working step**; files once vanished in a checkpoint rewind (2026-11-23 13:08), which is why the repo exists.
- Never commit `build/`, `work/`, `extract/` or `ref/` (SSI data or clones).

## Editing
- **Never** write or edit Python or non-ASCII files through shell heredocs, `sed`, `-c`, or shell redirection: both Bash heredocs and Windows shells mangle `\n`/`\0` escapes and non-ASCII characters (e.g. §) — it corrupted files five times. Use your file-editing tools (`Edit`/`Write`) only.
- Run Python tools that need numpy/PIL or GemRB with `.venv/Scripts/python.exe` (under WSL, redirect `< /dev/null` so Windows `.exe` interop does not stall on the PTY stdin); system Python lacks numpy/PIL.
- Keep shell commands portable across Windows PowerShell and WSL bash where possible, and prefer Python stdlib or `git` over Unix-only text utilities when documenting shared commands.

## Testing
- Write a harness scenario for each translated behaviour or bug and read its report, never raw GemRB logs ([Play-test harness](/testing/play-test-harness.md), [Scenario format](/testing/scenario-format.md)). Logs are expensive to read.
- **Never show a window or steal focus**: the user watches videos while tests run. The harness runs GemRB on a hidden desktop; `--foreground` only when the user asks. Own launchers (probes, one-off tests) start `gemrb.exe` with `harness.HiddenProcess(cmd, cwd, log, '<desktop name>')` (see `tools/gemrb_bcs_trigger_id_test.py`), never `subprocess.Popen`: a worker's `reverbprobe.py` did, and its window appeared on the user's screen (2026-12-05).
- A test that passes may pass by accident (`move_trigger` once did): check that the setup really puts the party where the scenario says.
- Don't run smoke tests before archiving the user's GemRB.log (run_capture and the harness archive it to build/playlogs/ first).
- Run the targeted finish gate before finishing a branch that touches the translator, build, tests or harness: `tools/session.py gate <slug> --build` (every game finish wants a receipt for, building a missing or stale game first; one game: `tools/harness.py --gate <slug> [--ds2]`; only what finish's check still lacks, new scenarios' proofs included: `gate <slug> --missing`, which `workers.py` runs itself after a worker's `done`) (smoke set + task `verify:` + changed scenarios; see [Scenario format](/testing/scenario-format.md)). The full suite (`tools/harness.py --all [--ds2]`) runs once on main's post-merge baseline.
- While still fixing failures, run them with `--retry 0`: the default rerun of a real failure only waits out its timeout again (430 s of one 10-minute run in master-guiscripts-api-drift).

## Building
A full `build_game.py ab` takes 11 min alone and up to ~18 with other sessions running; most of it is Stage A. Rebuild only the stage you need (`tools/buildstamp.py`, or the harness's `STALE BUILD` line, names it):
- A new worktree: the first `build_game.py` / `build_ds2.py` `b` (or `r`), or the first `buildstamp.stale()` check of that game (`harness.py`, `session.py gate`), copies main's last good Stage A output of that game into it (`tools/stageseed.py`, worktree-lazy-seeding, 2026-12-17; it prints `SEEDED ...`, also while main rebuilds, and also when main's Stage A predates HEAD's tools/). `session.py start` copies nothing, so a task that builds neither game costs no copy. The first build is `build_game.py b` (~1 min); the worktree's `buildstamp.stale()` asks for `ab` only once the branch itself changes a Stage A input in `tools/` (stage-a-last-good-seed). Otherwise it prints why, and the first build is `ab`.
- A change to the rule tables alone (`tools/rules.py`'s output): `build_game.py rb` refreshes Stage A's rule tables in about a second, then runs Stage B. It refuses, and says to run `ab`, if another tools/ file changed or rules.py changed data other modules read (`RACES`, `PC_ANIM_BASE`, ...).
- Another GemRB install (`DS_GEMRB`, e.g. master vs `ship-install`): `build_game.py b`. Stage A reads only the demo's `dialog.tlk` and `rabbit.cre` from the install (`buildstamp.DEMO_A_INPUTS`); the stamp asks for `ab` if those differ.
- GUIScripts changes need no build: the harness syncs them.
- Where the time goes (build-stage-timing-breakdown, 2026-12-17): each completed Stage A or B prints a `timing:` line and appends its phases to main's `work/build-times.jsonl` (all worktrees; a failed stage logs nothing). `tools/build_times.py [--game ds1|ds2] [--stage A|B] [--last N] [--workers N]` prints median, min, max and newest seconds per phase. Slot waits are their own phase (`pool-wait`); only Stage A takes a slot (stage-b-no-pool-slot, 2026-12-18: Stage B runs a pool of at most `build_game.STAGE_B_WORKERS` = 4 that only books its memory, and runs serial at once when memory is short). Compare builds with the same worker count. Stage A's `script-dialogs` is the dialogs that scripts start (`driver.drain` inside `bafbuild.translate_inits`), apart from `scripts` (build-times-script-dialog-phase, 2026-12-18). A new step in `extract` / `translate_game` / `compile_game` gets a `buildslots.phase('<name>')` when it is worth measuring.
- Both tools print line by line, so `until grep -q "^built " build/build.log` sees progress in a redirected log (no `python -u` needed).

## Knowledge
- This bundle replaces PLAN.md, NOTES.md, FEATURES.md and the docs/ notes (removed 2026-11-24). Record durable findings in the relevant concept, open work as a task in [/tasks/](/tasks/index.md), and the user's ideas in [/ideas/](/ideas/index.md).
- Token economy (user idea, accepted): prefer local tools and scripts that print compact summaries over reading large files or logs into context; review periodically which tasks are token-heavy ([task](/tasks/token-usage-review.md)). `tools/token_report.py` ranks what the worker logs carried; `tools/pydef.py FILE [NAME]` reads a Python file by outline or by function instead of whole (the translator modules are 16-31 k tokens each). Before reading a screenshot or sprite montage (`build/*.png`), crop or downscale it to the region you are checking with `tools/imgcrop.py SRC --crop x,y,w,h` (or `--scale 0.5` / `--max-dim N`; `tools/sprite_sheet.py` accepts the same flags directly) so you don't carry a 1 k+ token full frame for one actor or UI panel. Doc lookups are exempt (user request, 2026-12-04, [task](/tasks/worker-prompt-doc-lookups.md)): `tools/kb.py <words>` and the one concept section or GemRB page it points to cost less than rediscovering the same fact from C++ source, which 50% of worker runs read while 4% opened GemRB docs and none opened its bundle. The economy is about bulk (whole files, raw logs, rereads), not about looking things up. Workers report what they consulted in a `consulted:` closing line, logged in `work/worker-logs/summary.log`; `tools/doc_usage.py` counts doc use per run from the worker logs.
