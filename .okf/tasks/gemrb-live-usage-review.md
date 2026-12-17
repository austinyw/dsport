---
type: task
title: 'Review how sessions use the gemrb-live MCP server, then extend or leave it'
description: 'After 30 worker runs, count gemrb-live calls in the session logs, list the questions they answered and where they fell short, and decide which extensions (equip into a slot, snapshot/restore, compile a test BAF) are worth building.'
status: draft
task_state: done
parent: gemrb-live-mcp
priority: 5
size: S
depends_on: [/tasks/workers-gemrb-live.md]
wait_runs: 30
wait_since: '2026-12-12 02:45:00'
touches: [.okf/testing/gemrb-library-mode.md]
verify_none: review of session logs; task files and one concept line only, no build input, test or run tool
tags: [mcp, harness, review]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-12T07:45:00Z
---

# Review how sessions use the gemrb-live MCP server, then extend or leave it

## Why
The [gemrb-live-mcp](/tasks/gemrb-live-mcp.md) verdict ("keep") rests on three questions asked during the pilot.
Its possible extensions should be built only if real use asks for them.

## Do
- Count `mcp__gemrb-live__*` tool calls in the worker logs (`work/worker-logs/`) and Claude Code session transcripts
  since the wait started; per call kind, and per task.
- List the questions answered with it, and where a session gave up on it and wrote a scenario or read C++ instead
  (and why: a missing tool, a crash, logic-only limits).
- Recommend, with those numbers: which extensions to build (each as its own task), or none.

## Done when
The counts, examples and recommendation are in this file, and any extension picked is filed as a task.

## Findings (2026-12-12, 30-run wait since 02:45)
Counted from `work/worker-logs/*.jsonl` (every run since `wait_since`) and every Claude Code transcript under
`~/.claude/projects/` (tool_use blocks named `mcp__gemrb-live__*`, deduplicated by tool_use id):
- **Runs:** 40 work runs and 26 verifier runs since 02:45. All 66 had the server's tools listed (`mcp__gemrb-live__load` in
  the init tool list).
- **Calls:** 3 in total, all from one work run, [ds-dim-spoken-choices-enable](/tasks/ds-dim-spoken-choices-enable.md)
  (`w8-20261212-055439`): `load` ×1 (`D1RG1A`, `DS_AREA=1042`, 0.57 s), `actors` ×2. There were none in verifier runs and
  none in interactive transcripts. Per kind: load 1, actors 2, everything else (`actor`, `eval`, `do`, `tick`,
  `until`, `globals`, `set_global`, `areainfo`, `restart`) 0.
- **The question it answered:** "which actor in D1RG1A owns dialog G0350001 / script D1RG1A01?". `actors` with a
  `D1RG1A01` filter returned nothing, and the full list showed that no actor runs that script (it is the area script,
  and Hesutu is not in that area). The session then started the dialog by script (`StartDialogOverride`) in its
  scenario. The answer was correct and cheap, and the run used no throwaway scenario for it.
- **Where sessions used something else.** Each one hit the logic-only limit (no Python rules), not a missing tool or a crash:
  - [ds2-weapon-to-hit-rule](/tasks/ds2-weapon-to-hit-rule.md) (`w1-20261212-042947`) wrote a throwaway
    `ds2_weapon_to_hit_probe` scenario whose `py` step printed the combat details (THAC0 bonuses per weapon), then
    deleted it. Those numbers come from GUIScript (`GetCombatDetails`), which the runner stubs.
  - [ds1-dual-class-name-order](/tasks/ds1-dual-class-name-order.md) (`w8-20261212-043453`) considered the server and
    chose not to use it, in its own words: "it only handles logic without Python rules, so that won't show me the class
    names".
  - [psionics-share-strength-drop](/tasks/psionics-share-strength-drop.md) (`w7-20261212-075611`) made 24 reads and
    greps of GemRB source, mostly `GUIScript.cpp` (which `GemRB_*` functions expose effects, `LastSpellTarget`, area
    actors), to learn what the Python psionics rules can call.
  - The other source reads (2-6 per run in 9 runs, for example `GameScript.cpp` in
    [transform-queue-order](/tasks/transform-queue-order.md)) were code lookups that a live query cannot replace.
- **The extensions the pilot named:** equip into a slot, snapshot/restore and compile a test BAF. No session asked for
  any of them, and no session hit the DS1 `FillSlot(SLOT_WEAPON)` crash.

## Recommendation
Don't build equip-into-slot, snapshot/restore or compile-a-test-BAF. Nothing in 66 runs asked for them. The one
recurring gap (3 of the 40 work runs) is Python: GUIScript values (combat details, class names) and DS rules that live
in Python. That gap is filed as [gemrb-live-python-eval](/tasks/gemrb-live-python-eval.md) (proposed, an investigation
first, because the runner stubs the script engine by design). Use is low: 1 run in 40, and most runs in the window were
art, UI or tooling tasks with no game-state question. The server costs nothing while idle, so keep it as it is.

Result: 3 gemrb-live calls in 66 runs (1 work run). No pilot extension is needed. The only demand seen is Python/GUIScript
values, filed as proposed task gemrb-live-python-eval.
