# Testing

* [Dialog path tracing](dialog-path-tracing.md) - DT<dialog> globals and dlgtrace.py recover which dialog path was taken from the GemRB log.
* [GemRB DebugMode flags](debugmode-flags.md) - What each DebugMode bit logs, and which ones the play and test cfgs set (play: 4 in traced builds; tests: none).
* [Dialog verification tools](dialog-verification-tools.md) - dlgdiff.py semantic DLG comparison and dlint.py stale-read linter.
* [Play-test harness](play-test-harness.md) - Scenario-driven in-game test runner (host driver plus in-game DSHarness) that runs GemRB hidden and reports PASS/FAIL.
* [Scenario format](scenario-format.md) - How to run harness scenarios and the JSON format of tests/scenarios/*.json.
* [GemRB as a library](gemrb-library-mode.md) - Stepping DS1 game ticks headless through gemrb_core (UseAsLibrary=1): what it needs, what breaks (dialogs), speed.
* [Harness instance cap](harness-instance-cap.md) - Machine-wide cap on running GemRB instances (DS_GEMRB_SLOTS, default 16 since the 30 fps recalibration): cap check and calibration tables.
