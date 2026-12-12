---
type: task
title: 'GemRB live-session MCP server (pilot): query and drive a loaded game headless'
description: 'An MCP server that keeps one headless logic_runner (GemRB as a library) open per game and offers load, actors, actor, globals, eval, do and tick tools, so a session can inspect a running game call by call instead of writing a scenario and relaunching. Pilot: measure harness launch cost first, then judge on real questions.'
status: draft
task_state: done
priority: 3
size: M
touches: [tools/lib_ticks/logic_runner.cpp, tools/gemrb_mcp.py, .mcp.json, .okf/testing/gemrb-library-mode.md, tools/mainbuild.py, CLAUDE.md]
verify: [baf_roundtrip, cell_door, creature_equipment, creature_items, init_arm_sets, phys_damage_kill, pickup_given, range_copy_loop, range_creature_pair, range_mirror, set_area_script]
tags: [harness, testing, performance, gemrb, mcp]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-12T13:00:00Z
---

# GemRB live-session MCP server (pilot)

## Why
User (2026-12-12): "do level 2 -- create a task here and take it on in this session. lets see if its worth it."
Level 2 (from the same conversation): an MCP server that keeps a GemRB game loaded between calls, so questions like
"what does `See(NearestEnemyOf(Myself))` return here" or "which actors are in this area and what are their HP and
scripts" take a few calls instead of a scenario file, a launch and a report. Level 1 (thin wrappers over the existing
scripts) was judged not worth it: the scripts already print compact reports, and MCP calls would bypass the
`claude_guard.py` hooks.

The base exists: `tools/lib_ticks/logic_runner.cpp` runs GemRB's core as a library on game ticks, headless, in one
process ([gemrb-library-mode](/testing/gemrb-library-mode.md)). It reads a batch file of commands; the pilot adds an
interactive mode (commands on stdin, one reply block each) and query commands, and a small stdio MCP server in Python
(no new dependency: the `mcp` package is not in the venv, and the protocol subset needed is small).

## Do
1. **Measure** the cost the live session would save: wall time of `harness.py <name>` versus the library runner's setup
   and run time for the same scenarios (`lib_ticks.py run --harness`), plus the runner's own start (`init_s`).
2. **Runner interactive mode**: `logic_runner <cfg> -` reads commands from stdin and ends each reply with `RUN ready`.
   New commands: `NEW` (a new game, no scenario), `ACTORS` (the current area's actors), `ACTOR name`, `GLOBALS [prefix]`,
   `EVAL who trigger` (a trigger in an actor's context), `AREAINFO`. Batch mode unchanged.
3. **MCP server** `tools/gemrb_mcp.py`: stdio JSON-RPC (MCP `initialize`, `tools/list`, `tools/call`), one runner per
   game (DS1, DS2), restarted after a crash. Tools: `load`, `actors`, `actor`, `globals`, `set_global`, `eval`, `do`,
   `tick`, `until`, `restart`. Registered in `.mcp.json` (project scope, the user approves it on the next start).
4. **Judge**: answer a few real questions with it (from open tasks), compare with what the harness route costs, and
   write the verdict here: keep and extend, or drop.

## Done when
- The measurement and the verdict are in this file, with numbers.
- The runner's batch mode still passes every `"runner": "lib"` scenario (gate DS1 and DS2).
- `tools/gemrb_mcp.py --selftest` drives a runner through the MCP protocol (initialize, list, load, actors, eval, tick).

## Result (2026-12-12)
**Built**: `logic_runner <cfg> -` (interactive mode, commands `NEW`, `ACTORS`, `ACTOR` with locals and inventory,
`GLOBALS`, `EVAL`, `DOAS`, `AREAINFO`; batch mode unchanged), `tools/gemrb_mcp.py` (MCP server `gemrb-live`, stdlib only,
11 tools, `--selftest` ok in 0.9 s), `.mcp.json` (project scope: Claude Code asks the user to approve it at the next
start). Documented in [gemrb-library-mode](/testing/gemrb-library-mode.md), "Live session over MCP", and a CLAUDE.md line.

**Measured** (same machine, DS1 build of this branch):

| Route | `set_area_script` | `creature_items` | `range_creature_pair` |
|---|---|---|---|
| `harness.py --windowed` (wall) | 7.0 s | 8.3 s | 11.2 s |
| library runner, setup + run | 0.18 s | 0.49 s | 0.48 s |

Through the server, a `load` takes 0.25-0.6 s (runner start 0.4-0.5 s once per session), a query a few ms, and 150 ticks
0.35 s. The saving per question is the scenario file I don't have to write, plus a 7-11 s launch per try. The model's
own turn time is unchanged; that is now most of the cost.

**Tried on real questions** (each answered in under 2 s of tool time, no scenario written):
- Smarter-enemies build (tactic 11 needs `IsWeaponRanged`): the DS1 pregen fighter Torvak wields `FIST`; a bow made by
  `CreateItem` (DI01017) lands in backpack slot 18, and `EquipItem("DI01017")` does not move it to a weapon slot, so
  `IsWeaponRanged(Myself)` stays 0. The build has to put the bow in a weapon slot itself before testing tactic 11.
- D1RG27 zombies: all 39 non-party actors start neutral (EA 128) and stay so with the party next to them for 12 s;
  `See("ds266")` is 1 for Player1. DS266's script turns hostile only on `AL266` (SET_ALLEGIANCE), which matches the
  allegiance concept (DS1 builds every CRE neutral).
- A crash path: `FillSlot(SLOT_WEAPON)` exits GemRB with `[Inventory/FATAL]: Invalid slot: -1!`; the server now returns
  the last log lines with the exit code, and the next `load` restarts the runner.

**Also fixed**: `mainbuild.game_running` now also counts a `logic_runner.exe` with a cfg under `build/`, so a swap
waits for an open live session instead of failing on its open files.

**Found, split off**: `buildstamp.RUN_TOOLS` lacks `tools/lib_ticks`, so a library-runner change passes `finish` with no
gate (the 18 `"runner": "lib"` scenarios run on it). Adding it here made finish impossible: the receipt key reads
RUN_TOOLS from the running code, so the gate (branch code) and finish (main code) disagreed. Follow-up:
[gate-lib-runner-run-tools](/tasks/gate-lib-runner-run-tools.md). This branch was gated anyway (DS1 24/24, DS2 12/12,
the lib scenarios included, as `gemrb_mcp.py` matches the existing `tools/gemrb_` prefix).

**Verdict: keep.** It is cheap to run (no window, no build of its own: it reuses `lib_ticks`), and it answers the
"what is the state / what does this trigger return" questions that otherwise cost a scenario and a 7-25 s run each
try. Limits: logic only (no dialog windows, chargen or Python rules); a dialog or GUI path still needs the harness; and
proof still needs a scenario. Possible next steps, if use shows the need: an `inventory`/`equip` tool that places items
in a slot, a `snapshot`/`restore` (save and reload), and `baf` (compile a test script into the override).
