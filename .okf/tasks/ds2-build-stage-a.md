---
type: task
title: 'DS2 build: a Stage A and translator run that produce a playable DS2 game'
description: 'Give tools/build_game.py a DS2 mode: extract DS2_DATA, run the translator over the DS2 GPL scripts and areas, and write a DS2 game folder GemRB can start. First session: split it into tasks, then do the first one.'
status: draft
task_state: done
priority: 3
size: L
depends_on: [/tasks/ds2-build-translator.md, /tasks/ds2-first-scenario.md]
touches: [tools/build_game.py, tools/build_ds2.py, tools/paths.py]
tags: [ds2]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-03T00:00:00Z
---

# DS2 build: a Stage A and translator run that produce a playable DS2 game

**Opened (user, 2026-12-03):** agents start DS2 now, in parallel with DS1 ([Phase 5](/tasks/phase-5-ds2.md), [Port decisions](/decisions/port-decisions.md) "Order").

## Goal
`tools/build_game.py` (or a DS2 sibling) builds a DS2 game folder from the user's DS2 install that GemRB starts into the first area.

**Result (agent, 2026-12-03):** done. On main after ds2-build-translator, `build_ds2.py ab` died in Stage A: the shared `build_game.translate_game` called `ab.pc_figures()` on DS2's OBJEX (KeyError, DS2's OJFF 300-313 are no figures). `translate_game` now takes `pc_game` (default the game itself; DS2 passes `Game(DS1_DATA)`), and build_ds2 no longer writes the figures a second time. A full worktree `build_ds2.py ab` then builds (start D2RG32, 435 actor types, 362 actors, 14 exits, 1317 dialogs) and `harness.py --all --ds2` passes 3/3 (ds2_new_game, ds2_door, ds2_walk). DS1's call is unchanged (`pc_game=None`).

## First session: split it
Too big for one task. Read how the DS1 build works ([Repository layout and commands](/reference/repository-layout.md), [Plaintext sources pipeline](/pipeline/plaintext-sources-pipeline.md), `tools/build_game.py`), then file concrete tasks with honest `depends_on` and `touches`, for example: DS2 Stage A extraction into its own build folder; region/area conversion for DS2; the translator over the DS2 GPL ([DS2 GPL disassembly](/tasks/ds2-gpl-disassembly.md) is done); a DS2 GameType and `Start.py` that start a new game in the first region; a first DS2 scenario that walks the party there. Keep DS1 builds unchanged (the DS1 game must not ship DS2 data it does not use, see [ds2-music-area-wiring](/tasks/ds2-music-area-wiring.md)). Then do the first piece in the same session if it fits, and leave this task as the parent until the pieces are done.
- Where DS2 needs something the DS1 pipeline does badly or not at all, prefer fixing it for both games and file a DS1 task when it changes DS1 behaviour: lessons from DS2 are meant to improve DS1.

## Split (2026-12-03, first session)
- Done here: `tools/build_ds2.py` (DS2 Stage A, areas only) converts all 19 DS2 regions (`D2RG01`, `D2RG32`-`D2RG45`; `D2RGFF` skipped as in DS1) with the unchanged `rgn2area.convert(tag='D2')` into `work/ds2/src/areas` (paths.DS2_SRCDIR) and writes `game.yaml` (start `D2RG01` at its entry, a placeholder). DS1 build untouched; paths.py gained `DS2_RECORDS`, `DS2_SRCDIR`.
- Pieces, in order: [ds2-build-actors-items](/tasks/ds2-build-actors-items.md) (DS2 has no `IT1R` in GPLDATA, so actors and items fail today) -> [ds2-build-translator](/tasks/ds2-build-translator.md); [ds2-build-stage-b](/tasks/ds2-build-stage-b.md) -> [ds2-start-new-game](/tasks/ds2-start-new-game.md) -> [ds2-first-scenario](/tasks/ds2-first-scenario.md). Stage B does not wait on the actors: an areas-only game can start.
- This task stays the parent: when its depends_on are done, check "Done when" and close it.

## Context
- On 2026-12-03 `tools/build_game.py` builds DS1 only; DS2_DATA is read just for the extra portraits and the load screens (`loadui.main(DS2_DATA, ...)`).
- Waiting on it: [ds2-build-intr-speech](/tasks/ds2-build-intr-speech.md) (the INTR lines need a DS2 Stage A to install into), [ds2-music-area-wiring](/tasks/ds2-music-area-wiring.md).
- Other open DS2 tasks that need no build: [ds2-intro-bit-flags](/tasks/ds2-intro-bit-flags.md), [ds2-region01-dialog-cost](/tasks/ds2-region01-dialog-cost.md), [ds2-area-transition-cinematics](/tasks/ds2-area-transition-cinematics.md).

## Done when
A DS2 build starts a new game in GemRB and a scenario walks the party in the first region.
