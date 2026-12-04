---
type: task
title: 'DS2 build: GemRB crashes when a party member dies'
description: 'In the DS2 game a party member''s death crashes GemRB (exit 0xC0000005) about a second later; ds2_allegiance fails on it whenever the drakes kill a PC before Player1 is hurt.'
status: draft
task_state: done
priority: 4
size: M
depends_on: []
touches: [.okf/reference/gemrb-source-build.md, .okf/reference/gemrb-reference.md]
tags: [ds2, crash]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-03T00:00:00Z
---

# DS2 build: GemRB crashes when a party member dies

## Result so far (agent, 2026-12-03): a GemRB engine bug, fix tested; needs the user
**Cause:** `Game::GetPC(slot, onlyAlive=true)` (gemrb/core/Game.cpp, same code on 0.9.5 and master) decrements `slot` for dead PCs too. Callers loop over `GetPartySize(true)` living PCs, so with a dead PC ahead of a living one they get the wrong PC or `nullptr`. Stack (cdb attached to the harness's GemRB, `ship` build with pdbs): `Inventory::HasItem` <- `HasItemCore` <- `GameScript::PartyHasItem` <- `GameScript::Update` <- `Game::UpdateScripts`. Our translated scripts use `PartyHasItem` about 14 000 times (DS2 alone), so the crash comes within a second of any death of Player1..Player5 while a later PC lives. Not DS2-specific and not the sprites: DS1 has the same exposure (its scripts poll `PartyHasItem` too; no DS1 scenario kills a PC). The same null dereference waits in resting, the can-save check, the map window, `NumItemsParty*`, `HaveSpellParty`, `NearestPC`, ... (list in [upstream-getpc-onlyalive](/tasks/upstream-getpc-onlyalive.md)), so rewriting our triggers would not be enough.

**Tested fix:** skip dead PCs before testing `slot` (`if (!IsAlive(pc)) continue; if (!slot) return pc; --slot;`), built from a copy of `ship` as `gemrb-build\test-getpc-onlyalive-install`. With it (`$env:DS_GEMRB=...; harness.py <name> --stale-ok`): `ds2_pc_death` PASS (Player2 dead, Player1 alive, GemRB still running), `ds2_allegiance` PASS 10/10 with two PC deaths (Meggyn, Terrannus), so it no longer matters who the drake hits first. On the default `ship-install` the probe still crashes (3221225477).

**Probe scenario:** not added to `tests/scenarios/` yet: it would fail every `--all --ds2` run on the default GemRB; [ship-getpc-onlyalive](/tasks/ship-getpc-onlyalive.md) adds it (text below, with the corrected expects). `Dead(Player2)` is malformed in GemRB (`Dead` takes a death variable); it uses `StateCheck(Player2,2048)` (STATE_DEAD; DS2 has no `state.ids`, so the symbol does not resolve).

### Questions for the user
1. **Put the fix on the `ship` build?** `paths.GEMRB` says ship-install is "the shipped commit plus our pending fixes", but `gemrb-wt\ship` has none yet, and rebuilding `ship-install` swaps DLLs under every running session's harness. Recommendation: yes; commit it on `gemrb-wt\ship` and rebuild `ship-install` when no workers run ([ship-getpc-onlyalive](/tasks/ship-getpc-onlyalive.md) does it; this session could not: git outside its worktree is blocked).
2. **Players on released GemRB 0.9.5** keep crashing on a party member's death until a release has the fix. A port-side workaround cannot cover the engine's own callers (rest, save check, map); keeping dead PCs last in the party would renumber Player1..6. Accept "needs a GemRB with the fix" (README / minimum version), or ask for a workaround task?

After the answers: set this task `done` (the work moves to [ship-getpc-onlyalive](/tasks/ship-getpc-onlyalive.md) and [upstream-getpc-onlyalive](/tasks/upstream-getpc-onlyalive.md)).

**Opened (agent, 2026-12-03):** found in [ds2-creature-animation](/tasks/ds2-creature-animation.md).

A probe scenario on a fresh DS2 new game (D2RG32) ran `Kill(Player2)` as Player1: the harness logged `death Terrannus`, `[Movable/WARN]: Stance overridden by death`, then GemRB exited with 3221225477 (access violation) within a second; no done event. `ds2_allegiance` fails the same way (twice in a row, 2026-12-03): the Fire Drake 547 kills Zontorra and Terrannus while its `until HPPercentLT(Player1,100)` waits, and GemRB crashes after the second death. The drake and the PCs are not animated by ds2-creature-animation's change (the drake's BMP has no walking SCMD; the PCs' DPCnn files come from `pc_figures`, unchanged), so this predates it; it may date from [ds2-party-figures](/tasks/ds2-party-figures.md) (DS2 PCs on DS2's own TYPE 21 figures) or from DS2's death handling (log: missing `death.2da`, `BLOODM.bam`).

Probe scenario (put it in `tests/scenarios/` to reuse):
```json
{"name": "ds2_pc_death", "game": "ds2", "timeout": 40, "steps": [
  {"wait": 500}, {"do": "Kill(Player2)", "who": 1}, {"wait": 4000},
  {"expect": "StateCheck(Player2,2048)", "label": "Player2 died (STATE_DEAD 0x800; DS2 has no state.ids)"},
  {"expect": "!StateCheck(Player1,2048)", "label": "Player1 alive"}, {"wait": 2000}]}
```

## User answers (2026-12-03)
1. Yes: put the GetPC fix on the ship build ([ship-getpc-onlyalive](/tasks/ship-getpc-onlyalive.md), now ready; rebuild `ship-install` when no workers run).
2. Accept as is: players on stock GemRB 0.9.5 need a GemRB with the fix; no port-side workaround.

## Do
- Find the crash: run the probe under a debugger build of GemRB, or swap Player2's animation for a DS1 DPC figure / a static one to see whether the DS2 DPC BAMs (die cycles 36+ and get-up 63+, `sprites.creature_bam`) cause it.
- Check whether a DS1 PC death crashes too (DS1 combat scenarios).
- Make `ds2_allegiance` independent of who the drake hits first.

## Done when
The probe scenario passes (Player2 dead, GemRB still running) and `harness.py --all --ds2` passes.
