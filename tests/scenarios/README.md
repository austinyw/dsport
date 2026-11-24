# Harness scenarios

Run one: `.venv/Scripts/python.exe tools/harness.py <name>` (a file here) or a path to any scenario JSON.
Options: `--raw` (also dump all events), `--log-all` (no noise filter on the GemRB log), `--keep-open`,
`--foreground`. By default the game runs on a private Windows desktop that is never shown, so no
window appears, flashes or takes the focus; screenshots still work (PrintWindow). (Moving the window
off-screen was tried first: SDL shows a white window at screen centre for ~200 ms before it can be moved.)
The report is printed and saved with events, `run.log` and screenshots in `build/harness/runs/<time>-<name>/`.
Exit status 0 = PASS (all steps ran, every `expect` held, no step failed).

The game half is `gemrb/GUIScripts/darksun/DSHarness.py` (the driver syncs GUIScripts before each run).
It needs a traced build (the default) to attribute variable changes to dialog choices.

## Format

```json
{
  "name": "prisoner_free",
  "about": "free text",
  "timeout": 60,
  "start": {
    "area": "D1RG2A",              // MoveToArea if the game starts elsewhere
    "pos": [2100, 1060],           // party JumpToPoint
    "globals": {"GF026": 0},       // SetGlobal(..., "GLOBAL", n) before the first step
    "items": ["ITEMRES"],          // CreateItem on Player1
    "actions": ["IE action"],      // anything else, run as Player1
    "pre_globals": {"DS_AREA": 1042}  // set before any game script runs (1042: skip the start area's
                                      // init and with it the arena opening)
  },
  "baf": {"DSTEST": "tests/baf/dstest.baf"},   // compiled to build/ds1/override/DSTEST.BCS first
  "watch": ["EXTRA_GLOBAL"],       // globals to diff; dialog globals are added automatically
  "auto_continue": true,           // a "say" passes reply-less pages first (default true)
  "steps": [
    {"talk": "DS318"},             // actor script name; dialog resolved from the ARE/CRE ("dlg" to override)
    {"dialog": "S002E051"},        // wait for a dialog a script starts, then follow it like a talk
    {"say": "water"},              // reply by case-insensitive substring, or a transition index
    {"continue": true},            // press continue / end
    {"move": [x, y], "time": 3000},
    {"jump": [x, y]},
    {"click": [x, y]},             // left click on that area point, e.g. an object's info point
                                   // (view centred there, posted mouse messages; see harness.post_click)
    {"do": "IE action", "who": 1, "time": 500},
    {"until": "<trigger>", "timeout": 10000},
    {"expect": "<trigger>", "label": "what it means"},
    {"shot": "name"},              // screenshot to shots/name.png
    {"wait": 1000}
  ]
}
```
(JSON has no comments; they are only here for explanation.)

## Report

For each dialog page it shows the NPC line and the options the engine offered, computed with GemRB's
own rule (transitions from last to first; a true reply-less one is continue/end and hides those
above it). Triggers are evaluated in-game with `GemRB.EvaluateString`, so they reflect real state.
`vars:` after a choice are the global changes its actions made. Dialog actions run when the next
choice is made, so they are matched through the `DT<dialog>` trace variable. Log errors are
deduplicated; known noise is filtered (see `NOISE` in `tools/harness.py`).

Not yet: creating a custom party (needs chargen), journal/quest state, combat outcomes.
