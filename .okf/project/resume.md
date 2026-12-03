---
type: playbook
title: "Shared session notes"
description: "Notes every session reads at start: open questions for the user and pitfalls. Per-session progress lives in each worktree's SESSION.md."
status: draft
tags: [workflow, tasks, resume]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-11-26T03:00:00Z
---

# Shared session notes

Read at session start (after `AGENTS.md`'s session loop, plus `CLAUDE.md` or `GEMINI.md` for your harness). Since 2026-11-26 every task runs in its own worktree via `tools/session.py`; where a session stopped is in that worktree's `SESSION.md` (gitignored), and an orphaned worktree is resumed by the next `session.py start`. Add to this file only in a task commit (a question or a pitfall), never rewrite it whole: several branches merge into it.

## State of main
All 30 scenarios pass (2026-11-26, after parallel-worktrees). Uncommitted in main and not ours: bg1_dialogue.jpg, dsun_dialogue.png.

## Questions for the user
- Area transitions (2026-11-28): confirm by ear/eye what DS1/DS2 show and play on a region change: [area-transition-confirm](/tasks/area-transition-confirm.md).
- Party-to-creature RANGE (2026-12-01): mirror globals in the creature's script, wait for an upstream NextTriggerObject fix, or leave ~65 bodies skipped: [range-party-distance](/tasks/range-party-distance.md). Pitfall: GemRB's `NextTriggerObject` does not change the Sender (it only swaps the next trigger's object parameter).
- Fullscreen window shrink (2026-12-01): it comes from WindowBlinds on this PC. Check with `gemrb.exe` excluded from WindowBlinds, then choose no PR, PR anyway, or own build only: [upstream-fullscreen-window-size](/tasks/upstream-fullscreen-window-size.md).

## Pitfalls seen this session
- Fixed (read-orders-regression): `read_orders` failed because Mow's in-sight greeting fired before `start.globals` were applied. Block a greeting with `pre_globals` (see scenario-format). `session.py start` left the claimed task file with CRLF line endings, and Python `open(..., "w")` writes CRLF too: check `git diff --stat` for whole-file diffs before committing.
- `prisoner_free` and `usewith_creature` fail now and then on dialog timing in a full run and pass alone: rerun before investigating. `harness.py --all` reruns failures by itself and lists them as flaky; cause: [harness-dialog-drift](/tasks/harness-dialog-drift.md).
- GemRB seeds its RNG from `time()` (bout-pacing-flaky, 2026-12-02): `harness.py --all` runs that start in the same second roll the same dice, so a combat scenario that fails on a bad roll fails in every parallel copy, then passes on the one-at-a-time rerun. Combat expects must hold for any roll (or wait on [harness-rng-seed](/tasks/harness-rng-seed.md)).
- Bash heredocs on this shell collapse a doubled backslash to one even with a quoted 'EOF': a Python string `dsport\\build` became `dsport<backspace>uild` in .md files. Write Windows paths with Edit/Write.
- Don't write scratch files with relative `../` chains from a worktree: one level too many lands in the GemRB folder.
- A heredoc edit of a CRLF .py file rewrote every line ending and turned \0 into a NUL (formats.py, reverted): Edit tool only, as the rules say.
- Harness: a jump onto a ground pile can land outside its box; click the pile instead (opens it), then ChangeContainerItem(0, slot, 1).
- Editing Python through a bash heredoc turned `b'\0'` into a NUL byte (twice): use Edit/Write for `.py` files, or fix with a script file.
- `hostile_turn` damage expects failed once (combat timing) and passed twice on rerun: a flake.
- `set_door` failed once in a full run (4/6, 19s) and passed alone: a timing flake, watch for it.
- Talk flake (2026-11-27, installer-stage-split): `prisoner_free`, then `usewith_creature` and `usewith_object` each failed once in full runs with "dialog did not start" / trace var mismatch (prisoner_free opened in s8 instead of s6) and passed alone: rerun before investigating.
- A `*` in a 2DA whose default is `0` reads back as `0` with GTV_STR: write `-1` where a GUIScript tests for "no table".
- Three scenarios in a row once died 1s after launch (exit -1, no done event) during a full run and passed on rerun: rerun before investigating.
- A full build peaked at 10.8 GB once: memo hits must count against a budget (MAX_COPIES). Watch build memory after translator changes.
- Concurrent builds need no cap (build-concurrency-cap, 2026-12-02): `build_game.py ab` in separate `DS_OUT`/`DS_WORK` took 660 s alone, 683 s two at once, 711 s four at once (queued: 2640 s); the machine peaked at 45 GB of 64 with four, beside other sessions. Each build is single-threaded Python, so 32 cores absorb them. Re-measure if a build goes multi-process ([faster-builds](/tasks/faster-builds.md)).
- Copies of a multiply placed object share its CRE script, so all of them run any block whose guard is GLOBAL. SetGlobal is instant but IncrementGlobal is queued, so the copies read the same counter. Claim through LOCALS (see bafbuild call_baf).
- A scenario's start `items` are created after the first script pass: a sight block that tests PartyHasItem can fire first and see no item. Create the item with a `do` step, then re-arm the trigger variable (search_flag).
- The report's `[DLG sN]` page labels come from the dialog the scenario names, not from the engine: a different dialog that opened only shows up as a trace var mismatch.
- A scenario next to an NPC with an in-sight greeting (TLnn = 2 after the area init) opens the greeting instead and freezes the talk's actions (trace var mismatch): start out of range and clear TLnn in globals.
- `usewith_creature` is random: G00503A3's greeting is picked by RandomNum. In the failing branch (engine state 10, harness label s8: the labels disagree with DT) L005F08 becomes 1 and "Goodbye" (s116) frees the prisoner (318 destroyed, 319 created), so the pot can no longer be used on him. Rerun; whether that branch is a translation bug is open. On 2026-11-27 (build-size) it failed 3 of 4 runs: rerun until one passes.
- Fixed (harness-dialog-drift, 2026-11-27): the G00503A3 random-greeting flakes above and below. Dialog `RandomNum` is pinned in traced builds (DSRAND, scenario `"random"`, default 1), so a scenario now always takes the k = 1 branch; set `"random": 0` to test real randomness, or another k for another branch. A DS_TRACE=0 build is not pinned and can still drift.
- `prisoner_free` has the same random greeting (G00503A3): 2 of 4 runs on 2026-11-27 failed with "trace var mismatch" (once 3/4 expects, once 6/6), the others passed. Rerun before investigating.
- Exits are scripted travel regions now: a scenario that leaves an area clicks the exit (`click`), and only an exit away from the map edge can be clicked (the view cannot centre on an edge point). See `exit_side_effects`.
- `usewith_creature` failed 3 runs in a row (2026-11-27, computed-teleport-destinations; its dialogs byte-identical to the baseline build) and passed on the 4th: the random greeting can lose several times running.
- `exit_side_effects` failed once in a full run (4/7, 2026-11-27, movement-orders) and passed alone: a timing flake, rerun before investigating.
- Two sessions once resumed the same orphaned worktree (faster-builds, 2026-11-28: the first was only paused, idle > 2 h) and built in the same `work/` at once: Stage A outputs got doubled (a usewith root twice in G0050304.d -> "duplicate state label"). A Stage B error that a clean rerun does not reproduce: check `session.py status` / other sessions before debugging. Since main-rebuild-race (2026-12-01) every `build_game.py` stage holds `WORK/.build.lock` (`tools/buildlock.py`), so a second build in the same `work/` waits ("waiting for another build using ..."), and Stage A raises if it finds a usewith state already inserted. A build that seems to hang is probably waiting there: look for the other build.
- `pickup_pile` failed once in a full run (2026-11-27, ds2-gpl37-fix, DS1 output unchanged) and passed on rerun: a timing flake.
- Fixed (2026-11-28, by outcast-dialog-explosion): `search_flag` failed on main since script-fresh-locals (2026-11-28, seen in ds1-party-chargen's baseline before any change, and on rerun): expects 3/3 but "trace var mismatch" on Cragg's body dialog (S1686355 s1 -> s421 on "Goodbye."). Not a flake; task [search-flag-regression](/tasks/search-flag-regression.md).
- Since script-dialog-portraits (2026-11-28) a script dialog first creates its helper owner (DSNAR<id>), so an in-sight greeting can now open during a scenario's setup where before it was lost (read_orders: Mow's S0502999). The harness takes an open dialog for the one it asked for: block the greeting with a pre_global (DSBOUT = 1, cleared in start.globals).
- A translator change can push a dialog over the budget with no failing scenario: talk-range-guards made the Outcast's G2010001 TOO BIG (not built, the NPC can't talk). After a translator change, compare `grep -h "TOO BIG\|RECURSION" work/ds1/src/todo/todo_rgn*.txt` with main's build.
- Bisecting one dialog without a build: `git archive <rev> tools | tar -x -C <dir>/<rev>`, then from `<dir>/<rev>/tools` run `translate/try_dialog.py 1E G2010001` with `DS_DS1`, `DS_EXTRACT` set; older revs find the game as `<dir>/Dark Sun`, so put a junction to it there.
- A translator change that frees a dialog from the state budget can blow up its transitions (outcast-dialog-explosion: S211067A 17 KB -> 36 MB, one state with 32,860 transitions; the build took > 10 min). Besides the TOO BIG list, compare .d sizes against a baseline build (`MAX_TRANS` now caps a state at 4096).
- The Outcast's G2010001 is close to `MAX_STATES` (1500): 1445 states since dialog-switch-print-merge (was 1142; a sentence cut by a switch is now one state per case), 1444 after dialog-split-sentence-actions. G1870250 is at 1285 too.
- `work/` in main is rewritten by the background rebuilder and may mix files from several builds while it runs: it is no clean baseline for `.d` sizes. To measure a translator change, build single dialogs with the change on and off (monkeypatch the new path in a `try_dialog.py`-style script) and compare states/transitions. A translator change that adds states there makes it TOO BIG first; the driver then retries with less path sensitivity.
- Scenarios that expect `DT<dialog>` trace values hard-code state numbers: a translator change that merges or splits states renumbers them (dialog-switch-print-merge moved four scenarios). Read the new numbers from the failing run's transcript, not by guessing.
- On WSL (Antigravity), Windows `.exe` binaries (`.venv/Scripts/python.exe`, `git.exe`) launched over WSL interop hang on the Linux PTY stdin unless `< /dev/null` is passed; see `GEMINI.md`. Also fixed in `workflow-harness-agnostic`: `session.py` now writes LF (`newline='\n'`) in `set_in_progress`/`save`, and `paths.local_path` lets WSL `python3` read Windows worktree paths in `session.py status` and `okf_tasks.py`.
- This PC runs Stardock WindowBlinds, and it is loaded into `gemrb.exe` (also on the harness's hidden desktop): window frames are 12/36/12/14 px where Windows reports 4/32/4/4, so window sizes and positions seen here need not hold on a stock Windows. Rule it out before calling a window bug an engine bug (upstream-fullscreen-window-size, 2026-12-01).
- Dark Sun crashes on a GemRB master build (ds-on-gemrb-master); test master builds with GemRB's demo game. `DS_GEMRB` alone does not switch engines: the cfgs in `build/` keep the old `GemRBPath` until `build_game.write_cfgs()` runs with it set (the run dies after 1 s with "Skipping plugin ... version mismatch").
- `gemrb_fullscreen_probe.py --fg` moves the real mouse: if someone touches the mouse during the run the "moved to" point differs from the one asked for and the cursor numbers are void. In GemRB, `SDL_GetMouseFocus()` was seen unset while the pointer was over the window: test the pointer against the window rectangle instead.
- The permission classifier of an unattended worker refuses to run a downloaded binary (an SDL2.dll from libsdl's releases): don't plan a test around one.
- `GemRB.SetPlayerStat`/`GetPlayerStat` take ie_stats.h numbers: race is `IE_RACE` = **231** (201 is another stat, and setting it changes nothing `Race()` sees); check numbers in `D:\Downloads\gemrb\gemrb\gemrb\GUIScripts\ie_stats.py` (race-field-tests).
- A scenario `click` on an area point where a party member stands is a selection click in GemRB (the actor under the mouse wins): nothing walks or USEs. Start the party clear of the clicked spot; `start.pos` is not always where the party ends up (well-click-dead-zone, harness-start-pos-drift). This GemRB has no `NearLocation` trigger.
- Audio tests on a GemRB build: a build directory configured once has **no OpenAL EFX** (`[OpenAL]: EFX not available.`, `/* #undef HAVE_OPENAL_EFX_H */` in its `config.h`); running `tools/gemrb_build.py` on it again enables it (upstream-efx-configure-order). The demo has no music: drop a WAV in as `demo/music/MX0100/MX0100A.wav`, and capture output with OpenAL Soft's wave writer (`ALSOFT_CONF` with `drivers=wave`; run GemRB from `D:\Downloads\gemrb`) (upstream-openal-sticky-reverb-error).
