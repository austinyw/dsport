---
type: tool
title: "Play-test harness"
description: "Scenario-driven in-game test runner (host driver plus in-game DSHarness) that runs GemRB hidden and reports PASS/FAIL."
status: draft
tags: [testing, harness, scenarios]
generated:
  by: okf-backfill/0.12.0
  at: 2026-11-24T08:00:00Z
sources:
  - id: session-a8a6b7a9-76f6-4076-859e-9e21fd04e81d.jsonl-1435
    resource: session:a8a6b7a9-76f6-4076-859e-9e21fd04e81d.jsonl:1435
    last_modified: 2026-11-23T16:43:33Z
  - id: session-a8a6b7a9-76f6-4076-859e-9e21fd04e81d.jsonl-1733
    resource: session:a8a6b7a9-76f6-4076-859e-9e21fd04e81d.jsonl:1733
    last_modified: 2026-11-23T17:28:52Z
  - id: git-36a672af2973a26915368f1971f0ea82423d4fef
    resource: git:36a672af2973a26915368f1971f0ea82423d4fef
    last_modified: 2026-11-23T18:35:45Z
  - id: git-3f8fc60839623bd540c175062f83baf27e7c63e2
    resource: git:3f8fc60839623bd540c175062f83baf27e7c63e2
    last_modified: 2026-11-23T18:43:43Z
  - id: git-ff14f47252b9179945d1de45f8ae11662f94117f
    resource: git:ff14f47252b9179945d1de45f8ae11662f94117f
    last_modified: 2026-11-23T18:57:36Z
  - id: session-a49ba506-41a4-45b6-9d9e-f1db036620a7.jsonl-1033
    resource: session:a49ba506-41a4-45b6-9d9e-f1db036620a7.jsonl:1033
    last_modified: 2026-11-23T19:02:56Z
  - id: git-b46b2d5cb305b941a6084e5bb65e59fa6d906347
    resource: git:b46b2d5cb305b941a6084e5bb65e59fa6d906347
    last_modified: 2026-11-23T21:57:24Z
  - id: git-e12aaa1b63942bd753783414ed1ffeb8124188c3
    resource: git:e12aaa1b63942bd753783414ed1ffeb8124188c3
    last_modified: 2026-11-23T22:04:43Z
  - id: git-fde24901bd74374c685fedaae87362e1698071c3
    resource: git:fde24901bd74374c685fedaae87362e1698071c3
    last_modified: 2026-11-23T22:09:41Z
  - id: git-c4180e82e4d6d14f89b3f18a337b137081109b88
    resource: git:c4180e82e4d6d14f89b3f18a337b137081109b88
    last_modified: 2026-11-24T01:07:46Z
  - id: git-063e0df07b1d35ca783acaad92e75817828b5b41
    resource: git:063e0df07b1d35ca783acaad92e75817828b5b41
    last_modified: 2026-11-24T02:39:17Z
  - id: session-24741933-6db6-4803-9c9f-581007d2c142.jsonl-1985
    resource: session:24741933-6db6-4803-9c9f-581007d2c142.jsonl:1985
    last_modified: 2026-11-24T02:45:46Z
  - id: session-24741933-6db6-4803-9c9f-581007d2c142.jsonl-2005
    resource: session:24741933-6db6-4803-9c9f-581007d2c142.jsonl:2005
    last_modified: 2026-11-24T02:45:47Z
  - id: git-0f562e3dffb306c838696495202ff3f6c6c8b515
    resource: git:0f562e3dffb306c838696495202ff3f6c6c8b515
    last_modified: 2026-11-24T02:55:28Z
  - id: git-fa22e60f895f403270db61a4e5cccd0b94f53281
    resource: git:fa22e60f895f403270db61a4e5cccd0b94f53281
    last_modified: 2026-11-24T03:54:53Z
  - id: git-b2d90a8571082e81dd9874820cad78d59b14f9af
    resource: git:b2d90a8571082e81dd9874820cad78d59b14f9af
    last_modified: 2026-11-24T04:08:20Z
  - id: git-841ddc15a907cf6cb32c00f4fc173ba775c5c456
    resource: git:841ddc15a907cf6cb32c00f4fc173ba775c5c456
    last_modified: 2026-11-24T04:15:17Z
  - id: git-6afee7b2250c8266b2fab070780236fca2cd3374
    resource: git:6afee7b2250c8266b2fab070780236fca2cd3374
    last_modified: 2026-11-24T04:49:03Z
  - id: session-24741933-6db6-4803-9c9f-581007d2c142.jsonl-4933
    resource: session:24741933-6db6-4803-9c9f-581007d2c142.jsonl:4933
    last_modified: 2026-11-24T05:28:40Z
---

# Play-test harness

## Layers

- **Early autotest**: `DSAutoTest.py` Points list (steps can name module functions such as ProbeDialog and PressContinue) plus `tools/run_capture.ps1` (screenshots, posted keys as real scancodes, `CLICK@x.y` and `MOVE@x.y` steps, archiving the previous GemRB.log). The first self-test route targeted four actors: the Announcer, the Tied-up Prisoner, the Ragged-looking Man and the Vulture. A click-driven exit test was also used.
- **Scenario harness**: `tools/harness.py` (host) writes a scenario to the game dir, runs GemRB with `DSHarness=1`, and prints a report; `gemrb/GUIScripts/darksun/DSHarness.py` runs the steps in game (`move`, `jump`, `do`, `talk`, `say`, `continue`, `expect`, `until`, `shot`, `wait`, `dialog`, `click`), records dialog choices, trigger expects and variable changes, and mirrors the engine's rule for which replies are offered. The report replaces reading raw logs, and each bug or feature gets its own scenario in `tests/scenarios/` (format in its README).
- Scenario settings: `start.pos` (always applied through `LeaveAreaLUA`, since `MoveToArea` keeps the old area's coordinates and a party arriving off the new map ignores a later `JumpToPoint`), `pre_globals`, and a `baf` key that compiles test BAF into override BCS first ([BAF compiler](/pipeline/baf-compiler.md)).
- **`talk` sets LastTalkedToBy to Player1** (corrected 2026-12-01, task harness-talk-lasttalkedtoby, scenario `talk_lasttalkedtoby`): the NPC runs `StartDialogNoSet(Player1)`, but `BeginDialog` swaps speaker and target when the target is the protagonist, and `InitDialog` sets each side's `LastTalker` to the other, so in the NPC's dialog `LastTalkedToBy` is Player1, as after a click. The 2026-11-26 note that it stays unset ("vixen!" for a male Player1) was the harness's page label, not the engine. To check it in a scenario, use a `py` step with raw `GemRB.EvaluateString('InParty(LastTalkedToBy(LastTalkedToBy(Player1)))')`: `LastTalkedToBy("DS264")` does not resolve from the area context, and `expect` goes through `Eval`, which rewrites a bare `LastTalkedToBy` to Player1 (but leaves `LastTalkedToBy(<object>)`). A click on a hostile creature attacks instead of talking.
- **A dialog action that moves its owner stalls the rest** (2026-12-01, Notaku G1570001): `ActionOverride("DS264",MoveToPoint(..))` run by DS264's own dialog queues a walk on him, and while a dialog freezes scripts (`Map::UpdateScripts` returns early on `DF_FREEZE_SCRIPTS`) nobody walks, so every later transition's actions, the `DT<dialog>` trace with them, wait until the dialog ends: the harness reports "trace var mismatch" on each later page. Fixed by [dialog-self-move-stalls-actions](/tasks/dialog-self-move-stalls-actions.md) (2026-12-02): a GOXY in a dialog now sets WK<oid> and the walker's own script walks after the talk ([Translator internals](/translation/translator-internals.md)). A transition that only GOTOs (no actions) leaves no `DT<dialog>` trace, so it can't be asserted with `expect`.
- **Position checks** (learned 2026-11-26, `door_blocks`): `expect`/`until` strings go through GemRB's text parser, which drops object rectangles, so `Exists([PC][l.t.r.b])` there is true anywhere. Put the rectangle test in a compiled probe BAF that sets globals (`tests/baf/doorpos.baf`) and install it in an *area* script slot: `{"do": "ChangeAIScript(\"DPOS\",1)", "who": 0}` (`who` 0 = the area when nothing is hovered). Not on Player1: a block firing in an actor's own script clears its action queue (it cut the `MoveToPoint` under test), and an actor's `[PC]` match skips the actor itself. Wait for walks with `until` on the probe global rather than a fixed `time`. GemRB doesn't move a PC at all toward an unreachable point. Clicks on unexplored (black) map are ignored: run `{"do": "Explore()", "who": 0}` first when the target may be in fog (`door_stuck`).
- **Speaker LOCALS in page predictions** (2026-12-03, `mind_field_read`): the harness predicts a dialog's page with `GemRB.EvaluateString`, which runs in the area's context, so a `Global("X","LOCALS",n)` state trigger reads the *area's* LOCALS, while the engine reads the speaker's: a different page is a "trace var mismatch" and fails the run. Workaround: set the same value on both (`ActionOverride("DS73",SetGlobal("X","LOCALS",n))` and `SetGlobal("X","LOCALS",n)`, both `who` 0). Real fix: [harness-speaker-locals](/tasks/harness-speaker-locals.md).
- **Frozen D1RG1F** (2026-12-03, `mind_field_read`): with `"pos": [5250, 2600]` and `GF138: 1` in `globals`, no action ran at all in D1RG1F (not even `SetGlobal` from the area or Player1), and dialog actions only ran at the next talk; without both it works. Not narrowed down: [d1rg1f-frozen-start](/tasks/d1rg1f-frozen-start.md).
- `click` step: centres the view, posts mouse messages (`center_on_cursor`, `post_click`: 0.3 s hover, then press and hold 0.1 s), accepts a creature script name; see [Click interaction model](/decisions/click-interaction-model.md).
- **Aimed creature clicks** (learned 2026-11-28, [harness-click-actor](/tasks/harness-click-actor.md)): the window centre is not always on a creature after `MoveViewObject` (after a dialog `EndDialog` pans the view back). DSHarness now stores the creature's Pos (`SaveObjectLocation("GLOBALDSHCLK","",name)`: that action merges no strings, the first one names the variable), asks the driver to rest the mouse on the centre (`hover`), reads the area point under it with `GetAreaInfo()` (`PositionX/Y` = the game mouse point) once it holds still for a tick, and sends the click as an offset from the centre (`dx`, `dy`, scaled by client width / game width). No GUIScript API gives an actor's position or the viewport. On the hidden desktop SDL resets its mouse to the real cursor (screen 0,0) on `WM_MOUSELEAVE` and button events use that position, not lParam: a posted click lands wherever the cursor is. So `center_on_cursor(h, x, y)` moves the window until the *target* point sits on the cursor. `"center": false` clicks the creature where it is on screen (`prisoner_free` clicks freed 319 that way right after the free).

## Parallel runs (`--all`, task parallel-scenario-runs, 2026-11-27)
- Shared state a run must not share: the run folder (scenario.json, events.jsonl, run.log, shots; DSHarness.py finds it through `$DS_HARNESS_DIR`, default `build/harness/current`), `CachePath` (GemRB clears it at start-up), `SavePath`, and the hidden desktop (`dsharness<n>`). `--all` gives each slot its own; a single run keeps the old paths.
- Shared on purpose: the game folder. `GemRB.log` is written to GamePath by every instance (Logging.cpp, `fopen "wb"`), so it is garbled in a batch; reports read each run's own `run.log` (GemRB's stdout), and the batch archives the old GemRB.log once. Test BAFs (`baf` key) are compiled for all scenarios before the batch (distinct resrefs).
- **No sound** (harness-no-sound, 2026-11-27): every run starts `gemrb.exe -q -c <cfg>` (manpage: disables audio completely, music too; the null "nosound" driver). run.log does not name the audio driver that started, so there is no log line to check. No DSHarness step waits on sound, so timing is unchanged (42/42). Normal play (`darksun-ds1.cfg` without `-q`) keeps sound.
- **Handle-inheritance race**: `HiddenProcess` makes its log handle inheritable for `CreateProcessW(bInheritHandles=TRUE)`; with several threads, another run's GemRB inherited it and kept that slot's `run.log` locked (rmtree failed on the next run there). Process creation is now serialized (`_SPAWN` lock).
- **Page race** (fixed in DSHarness `_Tick`): after a consumed choice that leads on, the dialog window can take more than one 250 ms tick to reappear under load; the next `say` then failed with "not in a known dialog state". The harness now waits up to 3 s for the window (`page_wait`).
- **Dialog-model drift** (fixed 2026-11-27, [harness-dialog-drift](/tasks/harness-dialog-drift.md): dialog `RandomNum` is pinned in traced builds, see [Dialog path tracing](/testing/dialog-path-tracing.md#pinned-randomness-2026-11-27-harness-dialog-drift)). Following the engine's page instead is not possible from GUIScript: there is no call for the dialog handler's state, `TextArea.QueryText()` returns the selected option (empty, "No selection found!") on every dialog page, setting an option's value fires the choice, the RNG cannot be seeded, and the `DT` trace action only runs at the next choice. Before the fix: the harness evaluates root/next-state triggers itself, and G00503A3's greeting roots use `RandomNum`, so the engine and the harness roll separately and can pick different states (found in [freed-prisoner-talk-delay](/tasks/freed-prisoner-talk-delay.md)); timing-dependent variables add to it under load (prisoner_free root s8 instead of s6; usewith_creature trace values 9002/133004/116001 vs 8002/129004/117003 in a passing run), so later choices land on the wrong page. This is the old occasional prisoner_free/usewith_creature flake (sequential runs too); seen once per full run at -j4 and -j6. The rerun catches it.
- When the driver cannot find the game window for a `click`/`key`/`shot` it now records a `note` ("driver: no game window for ...") instead of skipping silently.

## Scenarios

`prisoner_free` ([Prisoner freeing](/gameplay/prisoner-freeing.md)), `baf_roundtrip`, `area_init`, `move_trigger`, `arena_opening` ([Arena opening](/gameplay/arena-opening.md)), `door_blocks`, `set_door`, `door_stuck`, `cell_door`, `creature_items`, `esc_menu`, `yes_no_exit` ([Area conversion](/conversion/area-conversion.md), ARE doors), `click_look`, `click_use_creature`, `hostile_turn` ([Allegiance and hostility](/gameplay/allegiance-hostility.md)). Dialog paths are attributed through [Dialog path tracing](/testing/dialog-path-tracing.md).

## Window handling (hidden by rule)

Screen size: `build_game.write_cfgs` writes `Width=1280`, `Height=720` (windowed, task default-720p) into both the play cfg and the harness cfg. A run can use another size with `harness.py --res WxH` or a scenario's `cfg` key (`widescreen` scenario); the hidden desktop is 1920x1080, so larger windows don't fit. 16:9 needs a widened dialog panel per width ([Dialog continue window](/engine/dialog-continue-window.md)).

The user requires that runs never show a window or take focus. Today `harness.py` launches GemRB on a private Windows desktop that is never displayed; screenshots use PrintWindow (PIL is no longer needed). `--foreground` is the opt-out.

Visible runs are for the user only (task [harness-window-flash](/tasks/harness-window-flash.md), 2026-12-02). The user saw test runs open windows and flash the screen going fullscreen (report 2026-12-01). `tools/visible_watch.py <seconds>` (polls the visible desktop every 10 ms for gemrb.exe windows, any new visible window, foreground and display-mode changes; run it in the background during a suspect run) found nothing leaking from `harness.py fullscreen_toggle`, `widescreen` or the default (hidden) `gemrb_fullscreen_probe.py`. The flashes came from runs on the visible desktop: `gemrb_fullscreen_probe.py --fg`, which the upstream-fullscreen-window-size session ran on 2026-12-01 (real fullscreen toggles), plus `harness.py --foreground/--keep-open` and `run_capture.ps1`, which are visible by design. All three now refuse to start when `CLAUDECODE=1` unless `DSPORT_VISIBLE=1` is set (`harness.visible_allowed`). Set it only when the user asks for a visible run.

Manual mode (task [harness-manual-mode](/tasks/harness-manual-mode.md), 2026-12-02): `harness.py <scenario> --manual` (visible, so user-only like `--foreground`) writes `"manual": true` into the run's `scenario.json`. DSHarness applies the scenario's `start` as usual and emits `ready`, then a `manual` event, and from there runs no steps and no timeout; it keeps recording hp and deaths, and a harness error emits `done` without quitting the game. The host waits with no time limit until the process exits, then builds the report from the events so far (PASS needs a `ready` event and no fail/error, not `steps done`; end reads `manual, closed by the user`) and archives it. Use it to drop the user at a scenario's start instead of GemRB console tricks.

Recording manual play (task [harness-record-play](/tasks/harness-record-play.md), 2026-12-02): a manual run, or a scripted one with `--record` / `"record": true`, leaves a play transcript in the report. Variables come from the log, not polling: the run's cfg gets `DebugMode=4` ([DebugMode flags](/testing/debugmode-flags.md)), so GemRB logs every variable write and read, and `harness.py play_log` reads `run.log` afterwards. That costs nothing per tick and sees every global and area variable, where polling would need a name list (GemRB's Python API cannot list globals) and loses writes that land in one tick. In log order the report shows: `dialog X opened`, each page passed (from the `DT<dialog>` trace writes, as in [Dialog path tracing](/testing/dialog-path-tracing.md): page text, the state's replies from the source with `>` on the one taken; triggers are not evaluated, so a reply hidden in the game still shows), `var NAME old->new` (old from the last logged write or read, `?` if none), `travel -> AREA [x.y]: names` (GemRB's `MoveBetweenAreas` lines), then one summary line of LOCALS writes (GemRB does not log their owner). Actors and areas come from the engine: `DSHarness.TrackPlay` checks `Exists("DS<oid>")` for 48 of the build's ~360 creature names per tick (a full sweep about every 2 s; the Python API lists no area actors) and emits `actor DSnnn created|removed` and `area X`. DSHarness also logs `[DSHarness]: ev <n>` per event, so play_log puts the events among the log lines. Limits: a transition is logged when its actions run (with the next choice, or at the end), so a page can show slightly after an event from the same moment; the speaker comes from `dialog_open` (below); an actor that appears within the first sweep of a newly entered area is taken as present from the start.

Recorded run to scenario (task [harness-play-to-scenario](/tasks/harness-play-to-scenario.md), 2026-12-02): `tools/play2scenario.py <run folder | .zip> [name]` writes a draft `tests/scenarios/<name>.json` (default `<scenario>_play`; `--stdout`, `--force`) from a recorded run (manual or `--record`). It keeps the run's `start`; each dialog becomes a `talk` (speaker from the talk event, else from a `dialog_open` event, else the area's ARE/CRE actor with that dialog) or a `dialog` step, then a `say` per reply taken (its text when that names one reply, else the transition index) and a `continue` per reply-less page after the last reply; an actor created mid-run becomes an `until Exists()` where it appeared. Expects: the final logged value of every variable the taken transitions set (SetGlobal/IncrementGlobal; LOCALS skipped), and the actors created or removed for good. What it cannot decide (a guessed speaker, a script-started dialog, travel) goes to the draft's `draft` list. A draft joins `--all` as soon as it is in `tests/scenarios/`: trim and run it first.

Dialog speaker in recorded play (task [harness-record-manual-clicks](/tasks/harness-record-manual-clicks.md), 2026-12-03): GemRB's Python API does not name a dialog's target, but `DialogHandler::InitDialog` sets the speaker's `LastTalker` to the target, and `BeginDialog` makes the party member the speaker. So when the dialog window opens (`DSHarness.InDialog`), `TrackDialogOpen` finds the speaker as the `PlayerN` with `IsGabber(PlayerN)`, then the target as the known DS<oid> name X with `Name("X",LastTalkedToBy(PlayerN))`, and emits `dialog_open who=X pc=N` (`who` null when no PC speaks or the target has no DS name). Checked forms (2026-12-03, in a dialog with DS318): `LastTalkedToBy("DS318")` resolves to nothing in the area context (so `IsGabber(LastTalkedToBy("DS318"))` is false), while `LastTalkedToBy(Player1)` works. play2scenario uses a `dialog_open` only when no scripted `talk`/`click` came before it, and writes `talk X`, plus `"dlg"` when X's ARE/CRE entry does not name the opened dialog (an actor made in play, e.g. the freed prisoner DS319 with G0051982). It still cannot tell a player's talk from a script's `StartDialog`, nor a click from a talk (a `draft` note says so). A dialog with a container, door or region leaves the PC's `LastTalker` at the previous actor (`DialogHandler::InitDialog` sets it only for an actor target), so `dialog_open` also carries `same` (who equals this PC's partner at its previous `dialog_open`); play2scenario drops a `same` partner whose dialog is not the one that ran, notes it, and falls back to the area's speakers or a `dialog` step (task harness-dialog-open-non-actor, 2026-12-03). No script trigger names the dialog's live target here: `NullDialog` is not in DS's trigger.ids, and `InteractingWith` needs an actor Sender while `EvaluateString` runs on the area.

Fullscreen (`GemRB.SetFullScreen(1)` in a `py` step, 2026-11-28, scenario `fullscreen_toggle`) works on the hidden desktop: screenshots come out at the monitor's size (5120x1440 here). Don't `click` while fullscreen: the driver moves the window so its client centre sits on the hidden desktop's cursor, a fullscreen window can't be moved there, the click misses, and later windowed clicks missed too in that run. Each fullscreen->windowed round trip shrinks the window by the frame size (16x14 px) and the picture scales down with it; clicks still hit. A `shot` as the last step can be lost (the run ends before the driver takes it): add a `wait` after it.

Menu steps (task chargen-ui-press-coverage, 2026-12-01): `press` uses a temporary F12 window hotkey on the button, not a posted mouse click, so the press goes through GemRB's key dispatch and the button's own OnPress binding. The driver writes `driver.ack` (events handled so far) and posts an F11 sentinel after F12, so menu steps wait for the driver and for GemRB instead of fixed delays (a screenshot can keep the driver a second behind). Two traps found on the way:
- `GemRB.SetTimer(f, ms, n)` fires `n + 1` times. `MenuTick` re-armed itself with `n = 1`, so the ticks doubled every 250 ms and GemRB stalled about 8 s into the menus (one frame every 1-15 s, posted input handled seconds late). It looked like lost mouse clicks. Use one repeating timer; re-arming from inside a timer callback adds to `Interface::timers` while GemRB iterates it.
- Python handlers with a default argument (`def RerollAbilities(rng=None)`) get the button as that argument when bound with `OnPress(f)`; bind `lambda: f()`.

Mouse presses (task chargen-press-mouse-click, 2026-12-02): with the MenuTick fix, posted mouse clicks in the menus work, so `press` now defaults to a real click at the control's centre (`win.GetFrame()` + `ctrl.GetFrame()`, sent as the driver `click` with `then: "f11"`); the F12 hotkey path stays as `"mouse": false`. `chargen_clicks` passed 5 runs in a row by mouse and the whole suite passed (90/90, `-j4`); with the portrait window's Done button moved outside its window in `tools/chargenui.py` the step fails ("button frame ... lies outside its window"). Two things to know:
- A click takes the key focus to the clicked control, unlike the F12 path (which focused the window, leaving its TextEdit focused): a `type` must follow a press on the TextEdit, or the text is lost.
- Like the other driver clicks, this works with the shipped SDL2.dll only; the trailing `WM_MOUSELEAVE` garbage position decides whether button-up lands ([harness-mouseleave-garbage](/tasks/harness-mouseleave-garbage.md)).

## History

- 2026-11-24 (earlier): the game window was moved off-screen and focus returned to the previous window. Replaced the same day by the private desktop, because SDL shows a blank white window for about 200 ms at launch, before any poll or WinEvent hook can move it, so the off-screen approach still flashed (the user reported the white window appearing and vanishing).
