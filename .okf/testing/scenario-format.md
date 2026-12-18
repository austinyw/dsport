---
type: reference
title: "Scenario format"
description: "How to run harness scenarios and the JSON format of tests/scenarios/*.json."
status: draft
tags: [harness, scenarios, testing, format]
resource: tests/scenarios/
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-11-24T07:51:15Z
sources:
  - id: scenarios-readme
    resource: git:77ea09f:tests/scenarios/README.md
    title: "tests/scenarios/README.md (removed; content moved here)"
---

# Scenario format

The driver and its internals: [Play-test harness](/testing/play-test-harness.md).

## Running
`.venv/Scripts/python.exe tools/harness.py <name>` (a file in `tests/scenarios/`) or a path to any scenario JSON.
Options: `--raw` (also dump all events), `--log-all` (no noise filter on the GemRB log), `--keep-open`, `--foreground`, `--windowed` (force the windowed harness path for `"runner": "lib"` scenarios), `--res WxH` (run at another screen size: sets `cfg` Width/Height; the hidden desktop takes 1920x1080). By default the game runs on a private Windows desktop that is never shown, so no window appears, flashes or takes the focus; screenshots still work (PrintWindow). (Moving the window off-screen was tried first: SDL shows a white window at screen centre for ~200 ms before it can be moved.) The report is printed and saved with events, `run.log` and screenshots in `build/harness/runs/<time>-<name>/`. Exit status 0 = PASS (all steps ran, every `expect` held, no step failed).

**Full suite**: `.venv/Scripts/python.exe tools/harness.py --all [-j N] [--retry N] [name ...]` runs every scenario (or the named ones) N GemRB instances at once (default 4), prints one line per scenario as it ends, reruns each failure alone (default once; one that passes then is listed as *flaky*), then a summary with each remaining failure's failing lines and report path. Exit status 1 if any scenario still fails. Each instance works in `build/harness/slot<n>/` (own cache, saves and hidden desktop); runs are archived as above. Measured 2026-11-27 (41 scenarios, other sessions' games running too): `-j1` 658 s, `-j4` 176 s, `-j6` 128 s but more dialog flakes (see [Play-test harness](/testing/play-test-harness.md) "Parallel runs"). Under `-j4` load a fixed `wait` before an `expect` can be too short (init_arm_sets missed a script tick at 500 ms, 2026-12-02): poll with an `until` for the state itself, and make sure the `until` cannot pass before the change starts (wait for a value the change sets, not one that is also the starting value). The same holds for `GemRB.ExecuteString(action, slot)` in a `py` step: it only queues the action in front of the actor's queue, so under load it may not have run after a fixed `time`. `party_member_vanishes` read stale `DSPP` positions from an earlier `SaveObjectLocation` that way (party-member-vanishes-flaky, 2026-12-03): it now zeroes the globals with `GemRB.SetGlobal(..., 0)` in the same `py` step and waits with `{"until": "!Global(\"DSPP1\",\"GLOBAL\",0)"}` per member before reading them. "In front" is not "now": `AddActionInFront` waits for the actor's current action (a `MoveToPoint` still walking) to end, and nothing in the queue runs while a dialog is open. So a `SaveObjectLocation` probe right after a scripted event that opens a dialog (D1RG2A's stage-2 announcer after GN003 = 2) never runs; probe before it, or test with a trigger the game already checks (party-member-vanishes-load-timeout, 2026-12-03). To still say *who* is to blame when that trigger times out, keep a per-actor state in an area-slot probe BAF and guard each expect with the trigger: `party_member_vanishes` reads `OR(2) Global("GN003","GLOBAL",2) Global("DSPEN<n>","GLOBAL",0)` per member from `tests/baf/penprobe.baf` (`Exists(Player<n>[rect])` works compiled; party-member-vanishes-stage2-probe, 2026-12-10).

**Proving a new scenario** (scenario-fails-without-fix, 2026-12-04): `.venv/Scripts/python.exe tools/harness.py --prove <name> [--ds2]` runs it twice: on main's built game, then on this checkout's build, and writes both results to `build/prove.json` (bound to the scenario, game, test driver, test files, sources and build it ran: see "What a proof is bound to" below). It must FAIL on main's game (it tests what the branch changes) and PASS on the branch's; `session.py finish` refuses a branch that adds a scenario under `tests/scenarios/` without such an entry (`receipt.check_proves`; scenarios that are only edited need none). A scenario of behaviour that already worked (pure coverage) says `"covers_existing": "<reason>"` at its top level: `--prove` then skips the first run and `finish` asks for no entry. The first run uses `build/prove-base/` as its `DS_OUT`: main's game folders linked (junctions), `override/`, small files, GUI folder and test cfg copied once per main build (a few seconds), so main's `build/` is never written; `DS_WORK` = main's `work/`. Limits: that run syncs main's GUIScripts but this checkout's `DSHarness.py`, scenario, test BAF/STO and `harness.py`, so a change to the test driver itself is on both sides. A scenario that tests a `DSHarness*.py` change says `"proves_driver"` (harness-prove-driver-changes, 2026-12-10; `harness.prove_driver`): `true` = the first run takes main's `DSHarness*.py` (the change is still on the branch), `"<commit>"` = that commit's own `DSHarness*.py` diff reversed (`git apply`) on this checkout's driver (the change is merged; later driver edits stay; `--prove` stops if they overlap it). `dialog_trace_stale` says `"proves_driver": "5b2043bf"`: FAIL with the `DT<dlg>` reset taken out, PASS with it. Changes to `harness.py` itself are not taken out; a crash or timeout on main's game is a FAIL that counts only when declared (next paragraph); main's build may be newer than the branch's start (it is main as it is now).

**The failure on main must be the intended one** (prove-expected-failure, 2026-12-17; `receipt.failure_lines`, `receipt.check_base_fails`): a scenario without `covers_existing` says which lines of main's report fail and why, so a broken setup, a timeout or a crash on the way does not count as proof:

```json
"base_fails": {"expect FAIL the door opens": "main drops the OpenDoor action",
               "UNTIL timeout: Global(\"DOOR\",\"GLOBAL\",1)": "same cause: the flag is set after the door"}
```

- A key is plain text (no regex, case-sensitive) found in a failing line; the value is the reason main fails it. Every key must fail on main, and every failing line must hold a key: declare a knock-on failure too, or fix the scenario when it is not one.
- `--prove` prints the failing lines. Both runners use one form: `expect FAIL <label>`, `UNTIL timeout: <condition>`, `FAIL   {...}`, `ERROR  {...}`, `end: <how the run ended>` (only when it did not end with "steps done": a timeout, a crash), `expect_trace_mismatch: ...` and `expect_fail: ...` for the negative tests. An intended crash is declared by its `end:` line.
- A key that fits any failure of its kind (`expect FAIL`, `end:`) is refused, and so is an empty reason.
- No report, a scenario the lib runner skips and a crash beside a low-memory event are no proof: the run counts as ERROR and no entry is written.
- `finish` checks the recorded lines again from `build/prove.json`. An entry written by an older `harness.py` has none: merge main into the branch and prove again. Scenarios already on main need `base_fails` only when they are proven again.

**What a proof is bound to** (prove-build-identity, 2026-12-17; `receipt.prove_ids`, `receipt.build_id`, `receipt.prove_stale`): the entry in `build/prove.json` names what it ran, and `finish` (and `session.py gate`'s precheck) refuses it, saying which part differs, when the branch tip or the worktree's build is another:

| Field | What it is | Outdated by |
|---|---|---|
| `blob` | the scenario file | any edit of it |
| `game` | `ds1` or `ds2` | the scenario's `game` naming the other one |
| `ids.driver` | `harness.py`, `DSHarness*.py` and the other run tools (`buildstamp.RUN_TOOLS`) | a change to one |
| `ids.fixtures` | `tests/` without the scenarios, `tests/repro/`, `smoke.json` and `quarantine.json` | a changed test BAF |
| `ids.sources` | the other build inputs, GUIScripts included | a changed translator module, patch, GUIScript |
| `build` | the built game: both stages' sources and the GemRB path from its build stamp | a rebuild from other sources or for another GemRB (not one from the same sources) |
| `main_build` | main's game the first run used | nothing: main moves on with every merge |

- So prove last: after the final code change and build, before the gate. Another scenario, a doc or a workflow tool changed later keeps the proof.
- No entry is written when one of these changes while `--prove` runs, or when main's game is rebuilt during the first run: run it again.
- An entry without these fields (written by an older `harness.py`) is refused: prove again.

**Engine-fix scenarios** live in `tests/scenarios/upstream/`, which `--all` does not glob: each one fails (often crashes) on the shipped GemRB and passes only on a GemRB with an upstream fix not yet released. Run one by path with `DS_GEMRB` set to the patched install (`$env:DS_GEMRB='D:\Downloads\gemrb\gemrb-build\<build>-install'`), and move it into `tests/scenarios/` once the shipped GemRB has the fix. First one was `missing_stance_anim` ([gemrb-crash-missing-animation](/tasks/gemrb-crash-missing-animation.md)), promoted to `tests/scenarios/` after `ship-install` picked up #2614 ([missing-stance-anim-scenario-promote](/tasks/missing-stance-anim-scenario-promote.md)).

The game half is `gemrb/GUIScripts/darksun/DSHarness.py` (the driver syncs GUIScripts before each run). It needs a traced build (the default) to attribute variable changes to dialog choices.

**Machine-wide GemRB cap** (harness-instance-cap, 2026-12-04): every scripted run (single, `--all`, `--ds2`, main's baseline, any worktree) first takes one of `paths.GEMRB_SLOTS` slots, OS locks on `work/gemrb-slots/slot<k>.lock` in the main checkout (`buildlock.slot`; a dead process frees its slot). So five workers running `--all -j 4` together still run at most that many GemRB instances; the rest wait, and the wait does not count against the scenario's timeout. A wait of a second or more shows in the report as a note (`waited 42 s for a GemRB slot`), and the `--all` line's seconds exclude it. `--manual`, `--keep-open` and `--foreground` do not wait. Override the number with `DS_GEMRB_SLOTS`; the default and how it was chosen: [harness instance cap](/testing/harness-instance-cap.md). `tools/gemrb_peak.py [seconds] [interval] [--match TEXT]` samples the process list and prints the peak number of `gemrb.exe`.

## Format
```json
{
  "name": "prisoner_free",
  "runner": "lib",                 // optional: run headless on game ticks via tools/lib_ticks.py (library-runner-logic-suite; --windowed overrides)
  "about": "free text",
  "timeout": 60,
  "start": {                       // these keys work only in here: at the top level the run fails (harness.py misplaced_start_keys)
    "area": "D1RG2A",              // travel there if the game starts elsewhere
    "pos": [2100, 1060],           // party position (always travels with LeaveAreaLUA); must be free and walkable, see below
    "globals": {"GF026": 0},       // SetGlobal(..., "GLOBAL", n) before the first step
    "items": ["ITEMRES"],          // CreateItem on Player1
    "actions": ["IE action"],      // anything else, run as Player1
    "pre_globals": {"DS_AREA": 1042}, // set before any game script runs (1042: skip the start area's
                                      // init and with it the arena opening)
    "party": 3                     // a pregen party 1-5 (SetupGame.py, tools/pregens.py) as Player1-4;
                                   // default 1 ("Slaves of the Pens": Torvak, Seline, Navo, Kitik; since
                                   // scenarios-on-pregens, 2026-12-03); 0: the demo's protagonist alone
                                   // ("Jora the Seeker", class 155, no DS class: only for what needs one PC).
                                   // Or a custom party, a list of member specs (Player1-N, custom_party):
                                   // [{"name": "Pip", "race": "HALFLING", "sex": "F", "class": "THIEF",
                                   //   "kit": "GLADIATOR", "stats": {"CHA": 15} or [STR,DEX,CON,INT,WIS,CHA],
                                   //   "alignment", "profs", "skills", "psionics", "portrait",
                                   //   "items": ["DI01013"]}]  -- every key optional (HUMAN FIGHTER "PC<n>");
                                   // DSHarness.PartyDrafts fills the rest like chargen's quick fill (abilities
                                   // from a fixed seed per slot) and FinalizePC builds them as chargen does;
                                   // an illegal draft (a class the race can't take) raises in SetupGame.py.
                                   // "items" are created on that member at setup.
    "save": "harness start",       // load this save instead of a new game ("party" is then ignored); the
                                   // other start keys still apply on top of it (see "Starting from a save")
    "save_by": "save_fixture"      // optional: the scenario that makes that save, run first every time
  },
  "baf": {"DSTEST": "tests/baf/dstest.baf"},   // compiled to build/ds1/override/DSTEST.BCS first
  "sto": {"DSTSVC": {"type": "tavern", "flags": ["buy", "sell", "drink"], "items": [["DI01010", 1]]}},  // a test STO written to the override (harness.write_stores; open it with GemRB.EnterStore)
  "watch": ["EXTRA_GLOBAL"],       // globals to diff; dialog globals are added automatically
  "expect_trace_mismatch": true,   // negative test of the dialog trace check: passes only when a choice's DT<dlg> does not match (dialog_trace_stale)
  "expect_fail": "^click: target",  // negative test of a step's own failure message (regex): passes only when there are step
                                   //   fails and each msg matches it (harness_click_unseen: a click on a creature in the fog of
                                   //   war fails "click: target not in sight", via the PCCanSeePoint trigger, DS ids 0x40EA)
  "watch_actors": ["DS248"],       // optional: emit a death event when Dead(actor) becomes true
  "auto_continue": true,           // a "say" passes reply-less pages first (default true)
  "random": 1,                     // dialog RandomNum(n,k) is true only for k = this (default 1; 0 = really random)
  "psi_check": 1,                  // DSPsionics power check: 1 every check passes (default), 2 every one fails, 0 rolled
  "seed": 1234,                    // optional rng_seed for this run (default: a random one); see "Dice" below
  "aim_hover": "topleft",          // harness test only: aimed clicks hover near the client's top left, as SDL's garbage
                                   //   does (harness_aim_topleft; play-test-harness.md, "Aim from the view estimate")
  "mouse_garbage": [-390, -300],   // harness test only: game px off the posted point where SDL's leave garbage lands (the
                                   //   driver places the window that far off; harness_aim_garbage, "Aim from the view estimate");
                                   //   each aimed click appends its path (mouse/topleft/view) to DSHarness.S["aims"],
                                   //   which a py step can assert (harness_aim_view)
  "cfg": {"Width": 1280, "Height": 720},   // GemRB cfg keys that replace the build cfg's for this run (widescreen); {DSPORT} in a value = this checkout's folder (ds2_import_party)
  "game": "ds2",                   // optional: the game to run on, "ds1" (default) or "ds2" (paths.DS2: build/ds2,
                                   //   darksun-ds2-test.cfg; same as `harness.py --ds2`; --all runs one game's scenarios)
  "debugmode": 4,                  // optional: GemRB DebugMode bits this run's log-based checks need (default 0, debugmode-flags.md);
                                   //   --manual/--record add 4, `--debugmode N` replaces it, an explicit cfg DebugMode wins
  "audio": true,                   // optional: a real but silent audio driver (no -q; AudioDriver=SDLAudio, env SDL_AUDIODRIVER=dummy),
                                   //   so MUSImporter logs "Playing <PL>/<file>" (with -q it logs only "Loading"); default off
  "video": "hidden",               // optional: auto (default) | hidden | dummy. auto: no window at all (the no-OpenGL GemRB on SDL's
                                   //   dummy driver; DSHarness takes the "shot"s with SDL_RenderReadPixels) unless, with no in-game
                                   //   input (below), a step needs the window: click, key, type, press, view, continue "mouse",
                                   //   continue_shown, shots_differ (a dummy "input": "window" run skips its shots, one note). hidden: always a window on the private desktop (for the
                                   //   screenshots). --video on the command line wins. The report's "video" line says which ran and
                                   //   why, plus ", input in game" (harness-dummy-video, harness-input-in-game)
  "input": "window",               // optional: on a dummy run DSHarness pushes the input itself (SDL events, see play-test-harness,
                                   //   "In-game input"); "window" (or DS_HARNESS_INPUT=window) keeps the driver's posted Windows
                                   //   messages, so input steps run on the hidden desktop again
  "movies": {"DSINTRO": [{"shot": "a", "delay": 3000}, {"key": "space", "delay": 1000}]},
                                   // optional: shots and keys during a movie that TextScreen.PlayMovie starts (Start.py's intro,
                                   //   DSDECREE). GemRB runs no timers in a movie, so the driver gets them all before it starts,
                                   //   each "delay" ms after the one before; the run uses window input on the hidden desktop
  "menu_steps": [                  // optional: runs on Start.py / DSCharGen before Game.EnterGame() (bypasses SkipIntroVideos);
    {"py": "...", "time": 400},    // supports py, shot, wait, key, press, type; when they enter the game, normal "steps" continue
    {"shot": "chargen_hub"},
    {"press": ["WIN_CG_HUB", 10]}, // press a button through GemRB's own events: [window alias, control ID or button text].
                                   //   Default: a real left click. The driver posts move/down/up at the control's centre
                                   //   (window frame + CHU frame), then F11 (a sentinel: the step waits until GemRB has
                                   //   dispatched the press), so GemRB's hit test decides what gets the click: a button
                                   //   covered by another control fails through what that control does, and the step itself
                                   //   fails when the CHU frame lies outside its window, has zero size or its centre is off
                                   //   screen. A click moves the key focus to the clicked control: before a "type", press the
                                   //   TextEdit (mouse presses may target one), as a player clicks the field.
                                   //   "mouse": false on the step (or "press_mouse": false on the scenario): bind F12 as the
                                   //   button's window hotkey, focus the window, post F12 then F11 (no frame/hit test check).
                                   //   "right": true on the step: a right click (mouse path only), for a button's
                                   //   OnRightPress, e.g. a store row's item info (store_window, store-harness-helpers).
                                   //   "double": true on the step: two clicks back to back (mouse path only), so GemRB's
                                   //   EventMgr counts a double click (repeats 2: same button and spot, within DCDelay) and the
                                   //   button's OnDoublePress runs (ui_portrait_column); posted by the driver or, with in-game
                                   //   input, queued by DSHarness._InputQueue from the event's "clicks".
                                   //   GemRB skips the press if the button is hidden or disabled. Fails the run if the window
                                   //   is missing/hidden or the control is missing, hidden, disabled or not a button. Text
                                   //   matches exactly one visible button (case-insensitive, "> "/"* " markers ignored); use
                                   //   it for data rows, IDs for fixed buttons.
                                   //   Aliases: WIN_START, WIN_CG_PARTY, WIN_CG_HUB, WIN_CG_LIST, WIN_CG_ALLOC, WIN_CG_PORTRAIT.
                                   //   "time" (default 300 ms) after the press was handled, before the next step.
                                   //   A press on a disabled button fails the run, so check "stays disabled" in a py step:
                                   //   `ctrl.Flags & IE_GUI_VIEW_DISABLED` (GUIDefines; SetState(IE_GUI_BUTTON_DISABLED)
                                   //   sets it), then call the handler to prove it changes nothing. QueryText() of a DS
                                   //   button returns its text upper-cased (store-identify-drinks-press-coverage).
    {"type": "Kai"}                // the driver types text (WM_CHAR) into the focused control, e.g. the name TextEdit
                                   //   (menu and game steps; in game, "time" default 1500 ms from when it is sent)
                                   // shot, key, type: "time" counts from when the driver has done them (driver.ack)
  ],
  "steps": [
    {"talk": "DS318"},             // actor script name; dialog resolved from the ARE/CRE ("dlg" to override; "pc": N speaks as PlayerN, default 1)
    {"dialog": "S002E051"},        // wait for a dialog a script starts, then follow it like a talk
                                   //   ("speaker": "DS2151" sets whom Myself means in triggers; talk/click set it).
                                   //   a talk/dialog step first waits for a dialog the harness still follows to close
    {"say": "water"},              // reply by case-insensitive substring, or a transition index
    {"continue": true},            // press continue / end ("mouse": by a real left click on the button)
    {"continue_shown": "shotname", "label": "..."},   // expect: the continue/end button is drawn. Takes shots
                                   //   shotname and shotname_hidden (its window moved off screen); the driver
                                   //   fails the expect when they are equal inside the button's frame. A click
                                   //   reaches a button the dialog panel covers, so only a picture shows it.
    {"no_reply": "untie", "label": "..."},   // expect: no offered reply contains the text (passes reply-less
                                   //   pages first, like say; the page stays open)
    {"move": [x, y], "time": 3000},
    {"jump": [x, y]},
    {"click": [x, y]},             // left click on that area point (an info point; the view is moved there and
                                   //   the click aimed like a creature's, once the view stands still near it (3
                                   //   ticks in a row, DSHarness.AIM_STILL_TICKS: a stalled frame faked one still
                                   //   tick mid-scroll, aim-still-several-ticks) or
                                   //   after 3 s: a blind centre click missed while MoveViewPoint ran late), or a creature's
    {"click": "DS2002"},           //   script name (view centred on it; the click is aimed at its feet circle
                                   //   with the same 3 s settle, and off screen only fails at aim_timeout (5000)
                                   //   and after 60 aim ticks (DSHarness.AIM_MIN_TICKS: under -j8 a view arrived
                                   //   just after the 5 s, click-scenarios-flaky-j4):
                                   //   MoveViewObject runs late under load, talk-click-serf-flaky;
                                   //   never while a dialog is open: it freezes scripts, so the area's
                                   //   SaveObjectLocation never runs and the aim fails "a dialog is open"
                                   //   (a do of ActionOverride(X,StartDialogNoSet(Player1)) opens X's dialog
                                   //   within ~50 ms; end it first: harness-click-aim-jasmine, click_jasmine);
                                   //   "center": false leaves the view as it is, e.g. right after a dialog;
                                   //   "aim": "view" (harness test only) ignores the mouse point, waits out the
                                   //   3 s settle and aims from the view estimate: harness_aim_view)
                                   //   Use a click to take an exit: a `do` MoveToPoint into a DS2 exit opened its
                                   //   dialog but dropped the chosen transition's actions (ds2_exit_d2rg01, ds2-exit-walk-in)
    {"do": "IE action", "who": 1, "time": 500},   // who 0 = the area (the harness drops a hovered actor first); GemRB drops an action missing from action.ids/gemact.ids silently, so the report prints "WARN ... not in action.ids" for one (harness.unknown_do_actions; add missing GemRB actions to tools/gen_ids.py EXTRA_ACTIONS)
    {"key": "esc", "time": 1000},  // the driver posts a key press (esc, space, enter, tab, a-z, f1-f12: harness.KEYS;
                                   //   "ctrl+space" holds Ctrl around it: GemRB's Python console, see tests/repro/savegame_console_no_preview.json)
    {"until": "<trigger>", "timeout": 10000},   // or a list of lines with OR(n) groups, as in expect
    {"expect": "<trigger>", "label": "what it means"},
    {"view": [648, 2229], "label": "...", "timeout": 3000},   // expect: the view is centred on that area point (after GameControl's
                                   //   edge clamp; "not": true = it is not). GUIScript has no viewport getter: DSHarness.ViewAt reads it as
                                   //   Aim does (mouse on the window centre, or SDL's top-left garbage + half the window). Turn
                                   //   SF_CENTERONACTOR off first (py step) or the view follows the party (ds2_request_codes)
                                   // An actor's facing: expect IsRotation("DS264",4) (GemRB's, 0 south 4 west 8 north 12 east;
                                   //   trigger.ids 0x40E8 from tools/gen_ids.py; ds2_request_facing)
    {"combat": {"attacker": "Guard", "target": "Jora", "result": "hit", "min_damage": 9}, "label": "..."},
                                   // expect on parsed combat log (attacker, target, result, min_damage, [a hit takes only its first damage line; later ones are unattributed "Damage"]
                                   // max_damage, min_count, max_count) and/or death events ("death": "name")
                                   // result (a string or list) matches as a substring ("Hit" also matches "Critical Hit");
                                   // "result_exact": true compares the whole result (Hit, Critical Hit, Missed, Critical Miss)
    {"log": "Actions.*PlaySound\\(d1s058\\)", "label": "..."},
                                   // expect a regex match in GemRB's run.log (sounds, music playlists, etc.)
    {"no_log": "Couldn't create animationfactory", "label": "..."},
                                   // expect NO match anywhere in run.log (the whole run, checked at the end)
    {"journal": 1000, "section": "quest", "label": "..."},
                                   // expect a journal entry: a strref (int) or a text fragment (any case);
                                   //   "section" main / quest / done / user (any if left out); "absent": true
                                   //   expects no such entry. A failed check lists the journal's entries
                                   //   (journal_entries)
    {"shot": "name"},              // screenshot to shots/name.png
    {"shot_pixels": "name", "rgb": [180, 117, 0], "tol": 8, "rect": [x, y, w, h], "min": 50, "max": 0},
                                   // expect: the pixels of an earlier shot whose R, G, B are each within tol
                                   //   (default 8) of rgb, inside rect (game pixels; none: whole shot), between
                                   //   min and max (either optional); the report gives the count (harness.py
                                   //   shot_pixels; dialog_spoken_reply_dim)
    {"py": "import GUIINV\nGUIINV.OpenInventoryWindow()", "time": 800},
                                   // Python run in-game (GemRB in scope): open windows, equip into a slot
                                   // (GemRB.CreateItem(1, res, slot)); an exception fails the step with its
                                   // message, which also makes it a quick probe of in-game state.
                                   // "retry": ms reruns the code every tick (250 ms) while it raises and fails
                                   //   only when it still raises after ms: use it for code that needs a state
                                   //   that arrives late, e.g. GemRB.ChangeContainerItem raises "No current
                                   //   container!" until the clicked pile's container window is open
                                   //   (pickup_pile keeps it as a guard for a slow walk to the pile)
    {"wait": 1000},
    {"press": ["DSPAUSE", "Save game"], "time": 1000}, // press a button of an in-game window, as the menu step
                                   //   does (mouse click by default); pressing the pause menu's "Main menu" quits
                                   //   to the start menu and acts as a to_menu step (pause_save_quit)
    {"to_menu": true}              // quit to the start menu (QuitGame + SetNextScript("Start"), as GUISAVE does);
                                   //   the "return_steps" then run there like menu_steps (e.g. load a save), and once
                                   //   a game is entered again the steps continue after this one, without the
                                   //   "start" setup (load_game)
  ],
  "return_steps": [ ... ]          // menu steps for the start menu after a to_menu step (same kinds as menu_steps)
}
```
(JSON has no comments; they are only here for explanation.)

A `do` naming a creature by script name (`Kill("DS269")`) takes the first actor with that name, dead or alive (`Map::GetActorByScriptName`): with copies, a second `Kill("DS269")` hits the first one's corpse again. A spec without a name skips the dead, so kill copies with `Kill([ENEMY])` (from the area, `who` 0) and watch `SPRITE_IS_DEAD<name>` to see what died ([arena-celgor-stats](/tasks/arena-celgor-stats.md); `arena_opening` had only passed because Celgor died). Kill before the other side can win: Celgor (18 HP, no spells yet) dies to the rampager in round 1 or 2, which ends the bout by his death and opens the next script dialog, so `Kill` steps queued after it never run. `arena_opening` waited 8 s before killing and lost that race in 3 of 4 parallel runs (arena-opening-flaky, 2026-12-02); it now waits 2 s and expects `!Dead("DS296")`. A `combat` expect is evaluated after the run on the whole run.log, so it needs no long wait, only that the attack happened before the kill.

The same goes for triggers: `expect`/`until` lines run through `GemRB.EvaluateString` in the area's context, where `HPPercentLT("DS269",100)` sees only the first copy, and an object function around an IDS spec can't reach the others: GemRB's text parser breaks `Nearest([ENEMY])`, `SecondNearest([PC])` and every other `Func([spec])`, so they are always false (gemrb-facts, Triggers). A quoted name inside a function (`NearestEnemyOf("DS296")`) doesn't parse either. Chains without a spec parse and run in expects (`Nearest(Player1)` true; `Name("DS318",LastTalkedToBy(Player1))` true in `record_dialog_starts`). `NearestEnemyOf(Player1)` was false in the arena through `ActionOverride` too, so the EvaluateString context is not the cause; most likely no foe passed Player1's sight checks (range and LOS from Player1, `Matching.cpp:770`; not verified). To check every copy, compile a small BAF (`"baf"`) and install it on an actor whose current action doesn't matter (`ActionOverride` releases the target's current action: on Celgor it cost him his first cast), and have it set a global. `arena_opening` installs `tests/baf/celgorhit.baf` on the rampager (`Myself`, `Nearest([ENEMY])` and `SecondNearest([ENEMY])`: IDS targeting skips the Sender, so `[ENEMY]` there lists only the two copies of 269). The hurt until ORs its `DTCGHIT` with the name checks, after a guard until/expect on `DTCGSEE` (the probe resolves both copies) so a silent probe is caught (arena-opening-celgor-swing-flaky, 2026-12-05: a magic missile on the second copy timed out the name-only until).

**Walking one member onto a trigger cell** (trap-request-flaky, 2026-12-03): `move` sends every party member to the same point, and a DS move-trigger region is one 48x48 px cell: whoever arrives first takes the spot and the others stop around it, so under load Player1 can end up outside the region and an `Entered(Player1)` script never runs (`trap_request` failed 2 of 4 parallel runs that way). To step one member onto a region, walk only that one: `{"do": "MoveToPoint([x.y])"}` (`who` 1 by default), and poll the result with an `until`. `move_trigger`, `place_effect` and `yes_no_exit` do the same (scenario-party-move-onto-cell).

## Report
For each dialog page it shows the NPC line and the options the engine offered, computed with GemRB's own rule (transitions from last to first; a true reply-less one is continue/end and hides those above it). Triggers are evaluated in-game with `GemRB.EvaluateString`, so they reflect real state. It runs in the area script context only (`NextTriggerObject` works in compiled scripts only), so `Myself` is rewritten to the speaker's script name, a bare `LastTalkedToBy` to `Player1` (a talk sets the speaker's LastTalkedToBy to Player1, as a click does; `LastTalkedToBy(<object>)` is left alone, 2026-12-01; before 2026-12-01 a `Gender(LastTalkedToBy,1)` greeting was labelled wrong, stat-roll-scenarios), and `Range(o, n)`, which measures from the owner, is taken as true while a speaker is set (2026-11-28): the harness's page label can then differ from what the engine opened, which shows as a trace var mismatch. `vars:` after a choice are the global changes its actions made. Dialog actions run when the next choice is made, so they are matched through the `DT<dialog>` trace variable. A choice whose trace never shows (`(trace var mismatch!)`) fails the scenario: that is how a wrong dialog is caught, since GemRB gives Python no way to read the open dialog's resref (`TextArea.QueryText` returns the selected option while options show). The value is state*1000 + transition + 1, so state 0 transition 0 is not confused with an unset variable (2026-11-26, [task](/tasks/harness-dialog-resref.md)). Log errors are deduplicated; known noise is filtered (`NOISE` in `tools/harness.py`).

Existing scenarios (all pass as of 2026-11-24): `prisoner_free`, `door_blocks`, `set_door`, `door_stuck`, `cell_door`, `creature_items`, `esc_menu`, `yes_no_exit`, `area_init`, `baf_roundtrip`, `move_trigger`, `arena_opening`, `click_look`, `hostile_turn`, `click_use_creature`, `items_inventory`, `give_items`, `water_jug`, `usewith_creature`, `usewith_object`, `usewith_infopoint`, `field_conditions`; later `dialog_call_loop` (a dialog's text-free loop run by its host's script).

**Dice** (harness-rng-seed, 2026-12-03): GemRB seeds its `mt19937` once per process from a hash of `time(NULL)` (`core/RNG.cpp`) and has no cfg key, env var or console command to set a seed, so `--all -j4` runs that start in the same second rolled the same dice (bout-pacing-flaky). The harness now writes `rng_seed` into scenario.json (the scenario's `"seed"`, else a random one) and `DSHarness.SpreadRandom` skips `rng_seed % 4096` rolls (`GemRB.Roll`) once per process, right after the `start` event; the report prints `rng_seed N (skipped K rolls)`. This makes parallel runs independent samples, but a seed cannot replay a run or pin a combat's dice: the time part of GemRB's seed still varies. Pinning needs a seed hook in GemRB itself, which dsport may not patch locally ([upstream-rng-seed](/tasks/upstream-rng-seed.md)). Until then, combat scenarios check rules (AC, damage caps), not dice outcomes.

**`until` timeouts are wall-clock** (`time.time()` in DSHarness), and an `until` ends as soon as its trigger holds, so a generous timeout costs a passing run nothing. Size it for a loaded machine, not for a lone run: in use_toggle (use-toggle-flaky, 2026-12-03) a click on a lever, the walk to it and the toggle took 3.0-3.7 s alone and at `-j12`, yet a 6 s until timed out once in `--all -j4` while other workers built; it now waits 15 s. Use roughly 3-4x the time measured under `-j` load.

**Where the party really starts** (harness-start-pos-drift, 2026-12-02): `LeaveAreaLUA` places with jump=true, so `Actor::SetPosition` runs `Map::AdjustPosition`, which moves an actor whose point is unwalkable or occupied to the nearest free searchmap point, which can be over 100 px away (D1RG29 (3312, 4330), south of the bottom wall, became (3192, 4422)). Before `ready`, the harness reads Player1's position by script (`SaveObjectLocation("GLOBALDSHPOS","",Player1)`; GUIScript has no actor position, this GemRB has no `NearLocation`, and a quoted `"Player1"` is a script name, which matches nothing). `ready` prints `at=[x, y]` when it differs from `pos`, and a `start.pos` more than 32 px off (`START_POS_SLACK`) fails the run with `start.pos [..] is not a free walkable point: the engine placed Player1 at [..]`. Only Player1 is checked: the others are placed around Player1. A later drift (the party walking, an area script moving it) is not caught. When the probe gets no answer within 3 s (a greeting dialog, or a trigger box the moved point lands in, opens right after the jump and holds Player1's queue), `ready` has no `at` and the probe stays queued: it runs once the dialog closes, the report prints `start  pos=[..] at=[..] (probed after the start dialog)`, and a point more than 32 px off fails the run then (`... (read late: the probe had no answer during the start setup)`). If it never answers by the end (the dialog cleared Player1's actions, or never closed), the report has a `WARN` line `start.pos [..] was not checked` ([harness-start-pos-null-probe](/tasks/harness-start-pos-null-probe.md), 2026-12-10; before it, the check was skipped silently: search_flag hid an unfree start point ([search-flag-start-flaky](/tasks/search-flag-start-flaky.md)) and yes_no_exit started inside its Move3 box for days). Hold such a greeting from `pre_globals`.

**Default party** (scenarios-on-pregens, 2026-12-03): a scenario without `start.party` runs on pregen party 1, "Slaves of the Pens" (`DSHarness.DEFAULT_PARTY`): Player1 is Torvak (the name `<CHARNAME>` and `combat` `target` see), and the party has a preserver and a thief, so dialogs branch on them: the D1RG03 statue (S067E77F) adds a second page ("Your magical attunings..."), and the slave-pen door's USE dialog (G1380362) asks "Try to pick the lock?". Four members also enter a move box one after another, and each entry runs the handler again ([move-box-party-retrigger](/tasks/move-box-party-retrigger.md)). Use `"party": 0` (the demo protagonist alone, no DS class) only where a scenario needs one PC or rebuilds Player1 by hand (`rule_tables`: a pregen's opcode 233 proficiency effects put the stars back), and say why in `about`.

`pre_globals` `DS_AREA` only skips the init of the area the game *starts* in (each area's init sets DS_AREA on entry). A scenario in another area gets that area's init: if it arms an in-sight greeting (e.g. `TL13` in D1RG2C), start out of range and clear the trigger variable in `globals`, or the greeting dialog opens on arrival and freezes the queued actions. Clearing it in `globals` is a race: `globals` are set 1.5 s after the jump, and the greeting can fire first (more often since build-size changed area-load timing). A greeting that is out of range or can't be avoided is safest blocked from `pre_globals` by a variable its guard tests: in `read_orders`, Mow's greeting (`TL25` = 2) needs `!OR25 = 11`, so `"pre_globals": {"OR25": 11}`. The greeting that slipped through had run the offer's actions (`TN25` = 1), and a NOORDERS handler then put OR25 back after the scenario cleared it. The race also hits areas with shared trigger arms (bafbuild ArmSets): the init only sets a bit in `P<area>_ARM` and the arms (`TL232` = 2 in D1RG27) are set a tick later, so a `globals` clear can come before them. `follow_clone` failed half its `-j4` runs that way with 232's greeting open (follow-clone-flaky, 2026-12-03); it now blocks the greeting with `"pre_globals": {"PL232_2": 1}`, a variable only that greeting's guard tests. An area's resume variable (`PD1RG03` = 3) cannot block its init from `pre_globals`: the area script's resume fallback resets it to 0 and the init runs again. Where no guard variable blocks the arm, wait it out instead, as `place_effect` does (baseline-regression-2026-12-05-1): `until` `DS_AREA` = the area's number (the init ran), `until` `P<area>_ARM` = 0 (the arm tick consumed it), then clear the trigger in a `py` step. When a scenario ends in "steps finished while still in dialog", look at its last shot to see which greeting opened.

**A scenario that only needs the arena as a backdrop** (pc-stances-flaky, 2026-12-03): the D1RG2A area script is a stage machine that opens one dialog after the other (the announcer, 'Step forward' S002C980 when Celgor's bout ends, 'Citizens of Draj!' S002DEFB at once if the party already stands outside the pen). Each open dialog freezes queued actions, so a later `do` (e.g. `LeaveAreaLUA`) silently waits, and when the bout ends depends on load. After the announcer, hold the bout instead of ending it: remove the fighters with `ActionOverride("DS171",DestroySelf())`, twice for `DS269`, then `DS296` (Celgor), as Player1. No one dies, so `DSBOUT` stays 1 and the stage machine holds every script dialog; check `Global("DSBOUT","GLOBAL",1)`, not `GF016` (only the reply to 'Step forward' sets it, so it stays 0 while that dialog is open). As `pc_stances` does (pc-stances-load-timeout, 2026-12-03). Turning the area script off with `{"do": "ChangeAIScript(\"\",7)", "who": 0}` (slot 7 = `MAX_SCRIPTS-1`; `SetAreaScript` is not in the built action.ids) is unreliable: a `who` 0 action is only queued on the area (`AddActionInFront`), `GameScript::Update` `Stop()`s that queue whenever the area script fires another block, and under `-j4` even three calls in a row did not take; `who` 0 also picks the actor under the mouse first ([harness-who0-hover-object](/tasks/harness-who0-hover-object.md)).

**Waiting for a jump or a cast in a `py` step** (spell-area-cone-flaky, 2026-12-03): there is no GUIScript call that reads an actor's position, and NearLocation is not in the built trigger.ids. To confirm `JumpToPoint`s, zero `DSPP1-4`, then poll with a `py` step with `"retry"`: it reads each `DSPP<n>` (`x = v & 0xFFFF`, `y = v >> 16`), queues a new `SaveObjectLocation("GLOBALDSPP<n>","",Player<n>)` for each member not yet within 20 px of its target, and raises until all are there. Re-queuing on every tick makes it work even when a probe ran before the jump it was meant to check (both are queued in front). To confirm a damage spell, poll with a `py` `"retry"` until the target's HP is below the value saved before the cast, wait 1 s, then check the members it should miss. `spell_area_line_cone` does both and holds the bout as above. Its real flake was not load: a 2d6 bolt rolled 12 and killed Seline (Player2, 10 HP), and resetting HP to max does not revive the dead, so the cone then "missed" her (1 run in 6). A scenario that hits a member with several spells sets `IE_MAXHITPOINTS` to 40 before resetting `IE_HITPOINTS`.

**Starting from a save** (task harness-start-from-save): `start.save` names a save. `tools/harness.py` finds it (a save folder path, absolute or from `dsport/`; else by name, the part of the folder name after the number, case-insensitive, newest first, in `build/harness/saves/`, the build's `saves/`, then main's `build/saves/`, where the user's own games are), copies it into the run's save folder as `save/<folder>`, and `Start.py` (no `menu_steps`) loads it with `GemRB.LoadGame` + `EnterGame` instead of `NewGame` (`DSHarness.ScenarioSave`). A missing save fails the run before GemRB starts. With `start.save_by` the harness first runs that scenario in the same slot, every time (a save from an older build may not load), and keeps its save of that name in `build/harness/saves/`; the save scenario should delete an older save of the name first, as `save_fixture` does, and should not need a `baf` (under `--all` it is prepared inside a worker thread, not in the serial prepare pass, so a BAF compile could race another's). `start_from_save` is the example. `pre_globals`, `area`/`pos`, `globals`, `items`, `actions` still run on the loaded game; `party` is ignored. A save made in the user's game holds that build's areas: a save from before a rebuild that changed an area keeps the old area data.

A scenario can also save and load within one run: `GemRB.SaveGame(None, "<name>")` in a `py` step (after `GUICommon.SetSaveDir()`), `to_menu`, then press LOAD SAVED GAME in the `return_steps` (`load_game`). Saves go to the harness slot's own save folder and stay there between runs: delete an older save of the same name first. The pause menu's save-name window (`DSSAVENAME`) offers "Save N" (the first unused N), so `pause_save_quit` deletes the slot's "Save " saves before it saves; `pause_save_name` deletes its "Kai camp" save, then clicks the field (`press` on control 30) and `type`s the name.

**Lost press clicks** (task harness-lost-click-after-save, 2026-12-04): a mouse `press` used to be lost now and then (the button played its press sound, its callback never ran), most often under load, e.g. `pause_save_name`'s Save game and Cancel presses with an 800 ms `time`. Not the save, not the window's layout: logging the button's mouse enter/leave showed the down landing on the button, then a *leave* while the button was held, then nothing. The driver held the button 100 ms; when GemRB handled the second move and the down in one frame, SDL's `WM_MOUSELEAVE` for that move (its garbage motion on the hidden desktop, [Building GemRB from source](/reference/gemrb-source-build.md)) came before the up, the up went to another view, and `Window::DispatchMouseUp` gives the up to the tracking button only when that button is the up's target. `press` clicks now carry `"hold": 0`: the driver posts move, down and up back to back, so the leave comes after the up. With it `pause_save_name` passed 4/4 with the Cancel wait back at 800 ms (2/2 failed before, at the first press). No padded wait is needed after a press; the in-game `time` still counts from when the step is emitted, and the driver needs ~0.5 s for a click (centring, 100 ms delay, 300 ms hover). Area `click`s keep the hold (GameControl).

**`who: 0` and the mouse** (harness-who0-hover-object, 2026-12-03): `GemRB.ExecuteString(action, 0)` runs on GameControl's hover object (the actor under the mouse, else a door, container or info point under it) and on the area only when nothing is hovered. A `do` step with `who: 0` first calls `GemRB.GameControlLocateActor(-1)`, which drops the hovered actor, so an actor under the resting mouse no longer takes area actions (`ChangeAIScript("",7)`, `Kill([ENEMY])`); `harness_who0_hover` proves it, with a control step showing the raw call lands on the hovered Player1. A door, container or info point under the mouse (`overMe`, which GameControl picks every frame in `UpdateCursor` from the mouse and the view; GUIScript cannot clear it) would still take the action, so after any `click` or `hover` event (harness-who0-area-explicit, 2026-12-03) a `who: 0` step first moves the mouse off the area (`DSHarness.OffArea`): `MoveViewPoint([0.y])` scrolls the view to the area's west edge (GameControl lets the view origin go to x -64), the driver rests the mouse 8 game pixels from the window's left edge (a `hover` event with `dx`/`dy`/`w`), and once `GetAreaInfo` shows an area point with x < 0 (nothing lies there) the action runs; then the view and the mouse go back. It costs about a second per such step; `harness_who0_door` proves it on a clicked door. Steps before any mouse event skip it. A `py` step calling `ExecuteString(..., 0)` itself gets none of this.

**Quarantined scenarios** (`tests/quarantine.json`, suite-flaky-quarantine, 2026-12-07): scenarios listed in `tests/quarantine.json` (`{"<name>": {"since", "task", "why"}}`) still run in `harness.py --all`, with no rerun on failure, and print on a separate `quarantined: <P> passed, <F> failed` line. Their failures do not fail the `--all` exit code, do not block `session.py finish` (unless named in the task's `verify:`), and do not trigger `mainbuild` baseline-regression tasks. Use `tools/receipt.py --flaky [--days N]` to inspect repeat flakers; remove a scenario from `tests/quarantine.json` when its fix task lands.
