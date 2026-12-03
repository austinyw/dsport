---
type: task
title: 'Dark Sun crashes on a GemRB master build'
description: 'On a build of upstream master (1900789bd) the port crashes with an access violation right after "[Actor]: Examining classes.2da" in SetupGame; it runs on 0.9.5. Find the cause, so the port survives the next GemRB release and upstream fixes can be tested in-game.'
status: draft
task_state: done
priority: 5
size: M
depends_on: [/tasks/gemrb-source-build.md]
touches: [gemrb/override, gemrb/GUIScripts, tools/build_game.py]
tags: [gemrb, upstream, compatibility]
generated:
  by: claude-code/claude-fable-5-2
  at: 2026-12-01T22:10:00Z
---

# Dark Sun crashes on a GemRB master build

## Goal
We know why the port does not start on GemRB master and what it takes to run on it (a fix on our side, or an upstream bug report).

**Result (2026-12-02):** two table-layout changes on master (`clastext.2da`, `slottype.2da` `SAVEORDER`), both fixed on our side and harmless on 0.9.5; 86 scenarios pass on master, the rest filed as three tasks.

## Context
- Seen 2026-12-01 ([upstream-fullscreen-window-size](/tasks/upstream-fullscreen-window-size.md)): scenario `fullscreen_toggle` with `DS_GEMRB=D:\Downloads\gemrb\gemrb-build\pr-upstream-fullscreen-window-size-install` (master 1900789bd plus a 15-line SDLVideo change) and the cfgs written for that install ends after 2 s with exit code 3221225477 (0xC0000005). The last log lines: `Loading Script SetupGame`, `Found 'protagon.cre'`, `Found 'clskills.2da'`, `Couldn't find 'damage.2da'`, `'overlay.2da'`, `'qslots.2da'`, `Found 'xpcap.2da'`, `Found 'classes.2da'`, `[Actor]: Examining classes.2da`. Earlier in the log master also misses `months.2da`, `restmov.2da`, `npclevel.2da`.
- The same game build runs on 0.9.5 (`ship-install`, `test-fullscreen-window-size-install`).
- No crash dump was written for the run on the harness's hidden desktop. Run it with `--foreground` and read the dump as in [Building GemRB from source](/reference/gemrb-source-build.md) ("Reading a crash dump"): the master installs have `.pdb` files.
- Likely area: `Actor.cpp`'s class table setup (`InitActorTables`) reads more columns or tables on master than our `classes.2da` and friends provide.
- Setting `DS_GEMRB` for the harness alone is not enough: the cfgs in `build/` keep the old `GemRBPath`/`PluginsPath` (run `build_game.write_cfgs()` with it set, see the same reference).
- Until this is done, upstream PRs are checked in-game with GemRB's demo game ([GemRB upstream MR conventions](/reference/gemrb-upstream-mrs.md)).

## Done when
The cause is written into [GemRB reference](/reference/gemrb-reference.md), and either a scenario passes on a master build or the remaining work is filed as tasks.

## Findings (2026-12-02)
- **Cause**: master's badf5175b (2026-03-31) moved class names and IDs from `classes.2da` into a new `clastext.2da`; `InitActorTables` loads it with `silent=true` and calls `clasText->QueryFieldUnsigned(classname, "CLASSID")` on the null table. Stack (`cdbX64 -g` on `gemrb.exe`, since no dump is written): `TableMgr::QueryFieldUnsigned` <- `InitActorTables` <- `Actor::Actor` <- `CREImporter::GetActor` <- `GameData::LoadCreature` <- `GemRB_CreatePlayer`. f87a91874 then makes item usability look `itemuse.2da`'s CLASS `MCOL` up in `clastext`.
- **Fix on our side**: `tools/rules.py` writes `CLASTEXT.2DA` (rows = `classes.2da`; `LOWER MIXED DESCSTR KITID UNUSED CLASSID`, `CLASSID` at column 5 like `classes.2da`'s `ID` so the one `itemuse.2da` serves both versions). 0.9.5 ignores it. `rule_tables` asserts the layout.
- With a scratch `clastext.2da` (`GemRBOverridePath`) master runs past `SetupGame` into the first dialog. Details in [GemRB reference](/reference/gemrb-reference.md), "Running on GemRB master".- **Second break, saving**: every scenario that saves asserted in `CREImporter.cpp:2774` (0xC0000409): master's `PutInventory` orders CRE slot words by `slottype.2da`'s new `SAVEORDER` column. `gemrb/override/slottype.2da` now has it (row − 1, the 0.9.5 order).
- **Result** on a worktree build against master (`build_game.py ab` with `DS_GEMRB` = the master install): 86 scenarios pass; `rule_tables` passes all 7 expects and its new `clastext` asserts. Remaining failures filed: [master-guiscripts-api-drift](/tasks/master-guiscripts-api-drift.md) (`_IsDualClassedDS` signature, `GUICommon.SetEncumbranceLabels`, chargen timeouts), [master-save-load-crash](/tasks/master-save-load-crash.md) (`save_fixture`/`load_game` 0xC0000005), [master-dialog-start](/tasks/master-dialog-start.md) (talk clicks, `prisoner_free`, arena).
- Pitfall: the first attempt ran Stage B on main's Stage A output (no `clastext.2da`), so master's empty demo `clastext.2da` was used: no crash, but no class registered and most scenarios crashed later.- **0.9.5 unchanged**: the same worktree built for `ship-install`: full suite 105 pass, only `pickup_pile` failed, and it fails about one run in three with or without these changes ([pickup-pile-flaky](/tasks/pickup-pile-flaky.md)).
