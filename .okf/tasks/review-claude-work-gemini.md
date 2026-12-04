---
type: task
title: 'Code and test audit of Claude/Opus work (Gemini/Antigravity only)'
description: 'Gemini/Antigravity only — do not take in Claude Code/Opus. Audit code, commits, and harness scenarios written by Claude/Opus for bugs, sloppy or lazy implementations, and weak or misleading tests.'
status: draft
task_state: done
priority: 4
size: M
depends_on: []
touches: [.okf/tasks/review-claude-work-gemini.md, .okf/tasks/buildstamp-ds2-and-gui-baseline.md, .okf/tasks/store-ui-service-bugs.md, .okf/tasks/store-identify-drinks-press-coverage.md, .okf/tasks/ds2-request-codes-real-scenario.md, .okf/tasks/ds2-death-handler-edge-cases.md]
tags: [review, audit, quality, gemini-only]
generated:
  by: antigravity/gemini
  at: 2026-11-30T00:59:00Z
---

# Code and test audit of Claude/Opus work (Gemini/Antigravity only)

> **Agent/harness restriction:** Only **Gemini / Antigravity** should take on this task. Do **not** claim or work this task in Claude Code / Opus.

## Needs the user (2026-12-01)
Parked as `needs-user` by the user's request: `session.py start` cannot tell harnesses apart yet and kept handing this task to Claude Code sessions (twice on 2026-12-01). Question: when should this run? The user sets it back to `open` (or starts it in Antigravity with `session.py start --task review-claude-work-gemini`) once [session-start-agent-filter](/tasks/session-start-agent-filter.md) is done or a Gemini session is ready to take it.

## Goal
Result (2026-12-03): done. Audited recent Claude/Opus work across `tools/translate/`, `tools/`, `gemrb/GUIScripts/darksun/`, and `tests/scenarios/`: `scoped-baseline` (`a2395ad`), `ds2-request-codes` (`8600896`, `2cd0cf8`), `ds2-unplaced-use-triggers` (`192652c`), `ds2-death-handler-give` (`05fc39e`), `ds1-exits-follow-calls` (`b6e7da3`), `ds2-region-reachability` (`a337c39`, `d47c197`), `difficulty-monster-tohit-build` (`230d35d`), `store-service-screens` (`84ccbcb`, `4299636`, `3ffdaf5`), `item-identification` (`c040194`, `aeb1c42`), `tavern-drinks-rumors` (`846bc37`, `705ea6f`), `record-dialog-starts-parallel-flake` (`18eaf42`), `bout-pacing-celgor-dies` (`8123ad6`), `spell-line-end-double-hit` (`5b1d565`), `ds2-intro-bit-flags` (`ff689e6`), `ds2-d2rg01-exit-encounter` (`f3e89e3`), `ds2-teleport-regions` (`d43be79`), `ds2-search-leftovers` (`7c09823`), `ds2-temple-statues` (`c051afc`, `bcd9cfa`), `handler-local-resets-rest` (`6878d5b`), `dialog-random-negation-prune` (`474e049`), `token-review-2026-12-03` (`71feca1`), and `sprite3d-equipment-overlays` (`8c0e50f`). Filed 5 tasks:
- [buildstamp-ds2-and-gui-baseline](/tasks/buildstamp-ds2-and-gui-baseline.md) (P3). `buildstamp.build_modules()` misses `tools/build_ds2.py` (so `session.py start` says `BUILD not needed` and `buildstamp.py --ds2` misses edits), and `mainbuild.baseline_current()` ignores `gemrb/GUIScripts/` changes before Stage B swaps.
- [store-ui-service-bugs](/tasks/store-ui-service-bugs.md) (P4). In `DSStore.py`: `RedrawDrinks` disables free (`price == 0`) drinks, backpack `ItemInfo` leaves the Identify button (control 8) active in a display-only popup, re-clicking the active Drinks tab clears rumours, and `Unselect` uses `SHOP_SELL | SHOP_SELECT` on slots marked with `SHOP_ID | SHOP_SELECT`.
- [store-identify-drinks-press-coverage](/tasks/store-identify-drinks-press-coverage.md) (P4). `item_identify.json` and `tavern_drinks.json` call `GUISTORE` helpers directly with zero `press` steps and lack negative/edge checks (insufficient gold, drunk cap, 0-strength water, unselection).
- [ds2-request-codes-real-scenario](/tasks/ds2-request-codes-real-scenario.md) (P4). `ds2_request_codes.json` runs raw `do` actions (and `MoveViewPoint` to the start coordinates) and checks a self-set global instead of exercising translated DS2 REQUEST 37/38/44/49 handlers.
- [ds2-death-handler-edge-cases](/tasks/ds2-death-handler-edge-cases.md) (P5). `bafbuild.death_compared` does not count `COMPARE`/`CMPEND` in `depth` before breaking on `EXIT_GPL`, and global `DH...` / `DSFIGHT` latches can misfire on prior deaths or cross-region combat.

Checked and fine: `ds_facing_ie` orientation math, `spell_area_line_cone.json`'s `no_log` scoping, `harness.parse_combat`'s one-damage-per-hit split, `DSHarness.PollOrders` frame-based `ORDER_KEEP`, `core.py`'s `RandomNum` / all-bits / `SEARCH` count translations, `bafbuild.shared_resets` / `usewith_first`, `exits.py`, `difficulty.py`, `pydef.py` / `token_report.py`, and the `store_services`, `ds2_west_gate`, `ds2_tapestry`, `ds2_intr_first_visit`, `ds2_exit_d2rg01`, and `ds2_death_give` scenarios.

Independently review work produced by the Claude Code / Opus sessions across `tools/`, `gemrb/`, `tests/scenarios/`, and `.okf/` to catch bugs, sloppy or lazy code, non-native workarounds, and weak or misleading tests.

## Context
Two different agent/model setups (Claude Code / Opus and Antigravity / Gemini) are developing `dsport` in parallel. This task is the Gemini-side peer review; the counterpart is [review-gemini-work-claude](/tasks/review-gemini-work-claude.md).

## Approach
1. Identify commits and tasks authored by Claude/Opus via `git log` and `.okf/tasks/*.md` (`generated.by`, commit history, recent merged branches). Focus especially on recent high-impact changes in `tools/translate/`, `tools/`, `gemrb/GUIScripts/darksun/`, and `tests/scenarios/`.
2. Audit for:
   - **Bugs & edge cases**: silent failures, wrong coordinates/units, race conditions, broken multi-instance/copy handling, regressions hidden behind broad guards or TODOs.
   - **Sloppy or lazy code**: unnecessary hacks where GemRB has a native feature ([Working rules](/project/working-rules.md)), copy-pasted logic, brittle magic numbers, dead code, or silent error swallowing.
   - **Bad or weak tests**: scenarios that pass by accident (e.g. weak `expect`s, missing negative checks, overly loose assertions, setup that doesn't actually exercise the changed code path, or flaky timing hidden by huge sleeps).
3. File discrete, atomic follow-up tasks in `.okf/tasks/` (with honest `priority`, `depends_on`, and `touches`) for every concrete issue found, referencing exact file paths, line ranges, and commit hashes. Do not bundle unrelated code fixes into this audit commit.

## Done when
- A thorough pass over Claude/Opus's recent work is complete.
- Every concrete bug, code-quality issue, or weak test found is filed as an actionable task in `.okf/tasks/` (and the board regenerated), with a concise audit summary recorded under Result here.

## Depends on
- None
