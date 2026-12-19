---
type: task
title: 'Partial Stage A: build its regions as the full build does'
description: 'A partial Stage A leaves out what other regions add to its regions (exits to unbuilt regions, cell doors other regions'' scripts block), so its doors, search map and script numbers differ from the full build and scenarios that pass on main fail on it. Make a partial region match the full build''s.'
status: draft
task_state: done
parent: worktree-partial-stage-a
priority: 2
size: M
depends_on: []
touches: [tools/build_game.py, tools/build_ds2.py, tools/rgn2area.py]
tags: [build]
verify: [actor_region_palette_cycle]
---

# Partial Stage A: build its regions as the full build does

**Result** (2026-12-18): a partial Stage A now builds its regions as the full one does. Exits and entrances come from every region's GPL data in the full order. A full Stage A writes `<src>/cross_region.json` (`tools/crossregion.py`: placed actors per region, `ctx.creatures`, `click_host`, object-trigger handler registrations in order, cell doors/sights). A partial reads it from the Stage A it replaces, along with that Stage A's `strings.tra`, preloads it, skips other regions' handlers (`ctx.foreign_handlers`) and carries the file forward. `partialstage.plan`/`pick` always add the start region, so the new game starts where it does in the full build. Evidence: `build_game.py ab 27` (now `2A`+`27`) over a worktree `a --full` (whose 32 area yamls and `strings.tra` are byte-identical to main's): `D1RG27.yaml`, `D1RG2A.yaml`, their 4 pngs each and `game.yaml` are byte-identical to the full build's (before: entrance `E020_095`, `Exit0` and 11 `Obj*` regions differed, and so did 13 door `locked_str` @ids). `harness.py actor_region_palette_cycle` PASSes on it (10 s). Before, it FAILed with `start.pos [4464, 4100] ... placed Player1 at [4504, 4074]`. With only the cross-region fix and D1RG27 alone, it still failed: the new game then started in D1RG27. The scenario observes what the player sees: Player1 placed at `start.pos` in D1RG27, and the Bridge of Memory's BAM cycling. Players of a released build see no change, since this is a worktree build tool. Region scripts still differ ([partial-stage-a-scripts](/tasks/partial-stage-a-scripts.md)). A DS2 partial with no facts file (`build_ds2.py a 32`) runs and prints the `no cross_region.json` note.

**Found by** [worktree-partial-stage-a](/tasks/worktree-partial-stage-a.md) (2026-12-18), which made worktree `a|ab` builds partial by default.

## Evidence
- `build_game.py ab 27` in a worktree (serial and with a 2-worker pool: identical output) against main's full `work/ds1/src/areas/D1RG27.yaml`: the entrance `E020_095` and region `Exit0` are missing, 13 doors differ each way, 11 extra `Obj*` regions, and every script name after them is renumbered (`D1RG2710` -> `D1RG270F`). The build printed `2 cell doors in 1 areas` and `0 exits`.
- `harness.py actor_region_palette_cycle` on that build: `FAIL start.pos [4464, 4100] is not a free walkable point: the engine placed Player1 at [4504, 4074]`; main's baseline has it `PASS` (11 s).

## Why it matters
Workers now iterate on partial builds. Every fail that comes only from the partial costs a full `ab --full` (~18 min DS1 / ~39 min DS2) or a wrong debugging path. The harness `NOTE` and the pitfall tell them to rerun on a full build, but a faithful partial makes that unneeded.

## Approach (suggested)
1. Find which translate_game inputs come from all regions: `ctx.cell_doors` (BLOCK/UNBLOCK_CELL from any region's scripts), exits whose destination region is not built, script numbering per area.
2. Translate every region's scripts for the cross-region facts (or read them from the seeded full Stage A), but write only the named regions' areas; keep exits to unbuilt regions with their destination.
3. Done when the partial `D1RG27.yaml` equals main's (ignoring nothing) and `actor_region_palette_cycle` passes on a region-27 partial.

## Gate

### Gate failure 1 (2026-12-18)

Reason: `session.py gate partial-stage-a-cross-region --missing` exit 1, output in D:\Downloads\gemrb\dsport\work\worker-logs\w1-20261218-203828-gate.log, its end: GATE partial-stage-a-cross-region: main merged into the branch (board conflict: took main's copy) Traceback (most recent call last): File "D:\Downloads\gemrb\dsport\.claude\worktrees\partial-stage-a-cross-region\tools\session.py", line 1843, in <module> cmds[cmd](rest) ~~~~~~~~~^^^^^^ File "D:\Downloads\gemrb\dsport\.claude\worktrees\partial-stage-a-cross-region\tools\session.py", line 815, in gate games = gate_plan() File "D:\Downloads\gemrb\dsport\.claude\worktrees\partial-stage-a-cross-region\tools\session.py", line 776, in gate_plan return receipt.touched_games(base, rev, games, cwd=cwd or paths.CHECKOUT) ~~~~~~~~~~~~~~~~~~~~~^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^ File "D:\Downloads\gemrb\dsport\.claude\worktrees\partial-stage-a-cross-region\tools\receipt.py", line 695, in touched_games sides.append((gmods, set().union(*gmods.values()), tree_rules(tree, cwd))) ~~~~~~~~~~^^^^^^^^^^^ File "D:\Downloads\gemrb\dsport\.claude\worktrees\partial-stage-a-cross-region\tools\receipt.py", line 108, in tree_rules return buildstamp.scope_rules(None if r.returncode else r.stdout) ^^^^^^^^^^^^^^^^^^^^^^ AttributeError: module 'buildstamp' has no attribute 'scope_rules'
Fixed (2026-12-18): this was not the task's code. `session.py gate` had already imported `buildstamp` (line 804) when its main merge brought in a `receipt.py` that calls the new `buildstamp.scope_rules`. Fix: when the merge moved HEAD, `gate` runs itself again with `--no-merge`, so the merged tools run fresh. `buildstamp.scope_rules` is on the branch now (main merged in ba939878). `session.py --selftest` shows the same 4 `overlap:` failures with and without the change (already filed as [session-selftest-worker-env](/tasks/session-selftest-worker-env.md)).
