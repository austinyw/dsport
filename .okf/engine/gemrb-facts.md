---
type: reference
title: "GemRB facts (0.9.5 source)"
description: "One entry per GemRB behaviour read in the 0.9.5 source (ship worktree): question, answer, file:line, date, whether master agrees. Search by action, trigger or function name."
status: draft
tags: [gemrb, engine, facts, gamescript, guiscript]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-04T12:00:00Z
sources:
  - id: ship-source
    resource: D:/Downloads/gemrb/gemrb-wt/ship/gemrb
    title: "GemRB 0.9.5 source, ship worktree at b774c087d"
  - id: master-source
    resource: D:/Downloads/gemrb/gemrb/gemrb
    title: "GemRB master clone at 5cc50149b (for the 'master' column)"
---

# GemRB facts (0.9.5 source)

**GemRB side:** every entry cites the 0.9.5 source; paths are relative to `D:/Downloads/gemrb/gemrb-wt/ship/gemrb/` (ship at `b774c087d`). "master" = also true on the GemRB clone's master (`D:/Downloads/gemrb/gemrb/gemrb/`, `5cc50149b`): yes (line there) / no / unchecked. The GemRB bundle describes master and stays map-level; this page holds the answers ([side map](/engine/index.md#gemrb-side-map)).

**Adding an entry** (AGENTS.md session loop step 2): a GemRB behaviour you had to read C++ for goes here, under its subsystem, as `**Name / question**: answer. file:line (date, task). master: yes/no/unchecked.` Re-check the line in the ship worktree; a claim whose line you cannot find goes under "Unverified". Keep the action, trigger or function name in the entry so Grep (and `tools/kb.py` once [kb-lookup-tool](/tasks/kb-lookup-tool.md) lands) finds it. Wider explanations stay in [GemRB practicalities](/engine/gemrb-practicalities.md) and [GemRB script execution](/engine/gemrb-script-execution.md).

All entries below were checked on 2026-12-04 (gemrb-facts-for-ship) unless dated otherwise; the task in brackets is where the fact was first found.

## Script passes and the action queue
- **`IF_NOINT` / does a new block start while an action is queued?** No, for a Scriptable with `IF_NOINT` (areas and other non-actors get it in the constructor) the script pass returns while `CurrentAction || GetNextAction()`. `core/Scriptable/Scriptable.cpp:72`, `:276`. master: yes (`:57`, `:290`).
- **Instant actions (`instant.ids`) / is SetGlobal queued?** Action flags come from `dlginst.ids`/`scrinst.ids` when present, else `instant.ids`; only listed actions run at once. The port's `gemrb/override/instant.ids` lists `SetGlobal` but not `IncrementGlobal`, so copies of one CRE script read the same counter (pitfalls). `core/GameScript/GameScript.cpp:1807-1810`; queue/run split `:2219`. master: yes (`:1795`).
- **`gemact.ids` / can our action ids clash with GemRB's?** Yes: `InitializeIEScript` loads `gemact.ids`/`gemtrig.ids` and adds or replaces entries in action/trigger tables by id (392-399), so dsport actions use 400+. `core/GameScript/GameScript.cpp:1765`, `:1790`. master: yes (`:1775`).
- **Trigger id too high in trigger.ids?** Logged "Trigger … is too high, ignoring" at init, but the entry stays in `triggersTable`, so text triggers (`GenerateTrigger`) still find it ([upstream-text-trigger-id-bounds](/tasks/upstream-text-trigger-id-bounds.md)). `core/GameScript/GameScript.cpp:1410`, `:1616`. master: yes (`:1395`).
- **`CacheScript` / why is the first area entry slow?** BCS is parsed straight from the stream with `ReadLine`, and `DataStream::ReadLine` reads one byte per `Read()` call ([bcs-upstream-patch](/tasks/bcs-upstream-patch.md)). `core/GameScript/GameScript.cpp:1831`, `:1846`; `core/Streams/DataStream.cpp:138`. master: yes (`DataStream.cpp:122`).
- **`ClearActions` action / does it stop a walk?** Yes: the action calls `tar->Stop(3)`, and `Movable::Stop` also `ClearPath(true)`. The internal `Scriptable::ClearActions` (used by ActionOverride and a new response) does not touch the path, which is why `SpellRES` after an override can stall: issue `StopMoving()` first (pitfalls). `core/GameScript/Actions.cpp:3651`; `core/Scriptable/Movable.cpp:476-479`; `core/Scriptable/Scriptable.cpp:427`. master: yes (`Actions.cpp:3653`).
- **`SpellRES` / `SpellCore` while the caster moves?** It frees the spell and returns (retries next tick) while `InMove()`: a leftover path keeps it waiting. `core/GameScript/GSUtils.cpp:2354`. master: yes (`:2336`).
- **`RandomNum` / does each evaluation re-roll?** No. `RandomNum(N,k)` tests `k-1 == RandomNumValue % N`, and `RandomNumValue` is rolled once per script pass (`GameScript::Update`) and in `GetRumour`; dialogs see whatever the last pass rolled. So `RandomNum(3,1..3)` in one pass are mutually exclusive. `core/GameScript/Triggers.cpp:2604-2609`; roll `core/GameScript/GameScript.cpp:1889`, `core/Interface.cpp:3554`. master: yes (`Triggers.cpp:2611`, roll `GameScript.cpp:1874`). Corrects the older "re-rolls on each evaluation" line in [GemRB reference](/reference/gemrb-reference.md).
- **RNG seed?** `RNG::RNG()` seeds from `time(NULL)`: parallel runs started in the same second roll the same dice ([harness-rng-seed](/tasks/harness-rng-seed.md)). `core/RNG.cpp:36`. master: yes (`:20`).
- **`MAX_MAPS_LOADED`?** 1; master areas stay loaded anyway, so `OnCreation` is no party-entered signal. `core/Game.cpp:83`, unload test `:777`. master: yes (`:67`).
- **Dialog open / do area actors keep walking?** No: with `DF_FREEZE_SCRIPTS` (a DLG without bits 0-2 in its flags) `Map::UpdateScripts` returns before actors step, so a dialog action that moves an actor waits for the dialog end ([dialog-self-move-stalls-actions](/tasks/dialog-self-move-stalls-actions.md)). `core/Map.cpp:720`. master: yes (`:472`).

## Triggers
- **`HaveSpellRES` / why always false?** `HaveSpell` and `HaveSpellRES` share one function; with int parameter 0 (every RES call) it returns false while `LastMarkedSpell == 0`: put `ForceMarkedSpell` first ([upstream-havespellres-marked](/tasks/upstream-havespellres-marked.md)). `core/GameScript/Triggers.cpp:1296`; table `GameScript.cpp:219-221`. master: yes (`Triggers.cpp:1281`).
- **`Spellbook::HaveSpell(resref)` / memorized or known?** Memorized and not depleted (`ms->Flags` set). `core/Spellbook.cpp:325-344`. master: unchecked.
- **`HasInnateAbility` / whose spells?** The table binds it to `HaveSpell`, so the object parameter is ignored and the script's own actor is checked; `GameScript::HasInnateAbility` is never called ([upstream-hasinnateability-unused](/tasks/upstream-hasinnateability-unused.md)). `core/GameScript/GameScript.cpp:203`; unused `Triggers.cpp:1275`. master: yes (`:187`).
- **`NextTriggerObject` / does it change the Sender?** No: `ReadCondition` drops it and puts its object into the next trigger's `objectParameter` ([upstream-next-trigger-object](/tasks/upstream-next-trigger-object.md)). In text triggers (dialog, `EvaluateString`) it has no function and is false. `core/GameScript/ParseBCS.cpp:175`; `GameScript.cpp:321`. master: yes (`ParseBCS.cpp:158`).
- **Text trigger without `(`?** `GenerateTrigger` computes `find_first_of('(') + 1 - start`; `"foo"` matches the last trigger.ids entry, `"!foo"` passes SIZE_MAX and fast-fails on MSVC ([upstream-text-trigger-negate-no-paren](/tasks/upstream-text-trigger-negate-no-paren.md)). `core/GameScript/ParseText.cpp:499`. master: yes (`:475`).

## Dialogs
- **Root state choice (`FindFirstState`)?** First root (in trigger order, `Order[]`) whose condition is true. `core/Dialog.cpp:59-67`. master: yes (`:24`).
- **Text-less continue / which transition wins?** Transitions are scanned from the highest index down ("descending, a la IE"), so the highest true continue wins. `core/DialogHandler.cpp:213-214`. master: yes (`:198`).
- **Transition actions / when do they run?** On choosing, the queue runs (`ProcessActions`), then `SetInterrupt(FALSE)` and, outside IWD/IWD2 and without `IE_DLG_IMMEDIATE`, `BreakInstants()` are queued before the actions, so they run on the next cycle. `core/DialogHandler.cpp:285-300`. master: yes (`:285` BreakInstants).
- **`InitDialog` / is LastTalker set for a door or container dialog?** No, only when the target is an actor; a non-actor dialog leaves the PC's previous partner in `LastTalkedToBy` ([harness-dialog-open-non-actor](/tasks/harness-dialog-open-non-actor.md)). `core/DialogHandler.cpp:92-96`. master: yes (`:77`).
- **Dialog end hook?** `EndDialog` calls `GUIWORLD.DialogEnded` by name, so GUIScripts can wrap it. `core/DialogHandler.cpp:183`. master: yes (`:168`).

## Party, travel, areas
- **`Game::GetPC(slot, onlyAlive)` / dead PC ahead of a living one?** Dead PCs decrement `slot` too, so `GetPC(i, true)` over `GetPartySize(true)` returns the wrong PC or `nullptr` (crash in `PartyHasItem`; [ship-getpc-onlyalive](/tasks/ship-getpc-onlyalive.md)). `core/Game.cpp:251-262`. master: yes (`:229`).
- **Whole party dead / when does the death screen open, and what still runs?** `Actor::Die` only sets `IF_JUSTDIED`; `STATE_DEAD` comes later in `CheckOnDeath`, after the death animation. `Game::UpdateScripts` runs `EveryoneDead()`: protagonist mode 1 (BG, Dark Sun) on Player1's `IF_JUSTDIED` or a dead state; mode 2 (IWD) only once every PC has a `STATE_NOSAVE` bit; mode 0 (PST) never. It then calls `GUIWORLD.DeathWindow`, which only `SetTimedEvent(DeathWindowEnd, 10)`. The game pauses and opens its modal 10 ticks later, and GameControl hotkeys keep working until then. In mode 2, `GetPC(0, true)` is `nullptr` there: quicksave (`CanSave`) and `RestParty(15)` (`CanPartyRest`, `assert(leader)`) crash (repro: [upstream-all-pcs-dead-null](/tasks/upstream-all-pcs-dead-null.md)). `core/Game.cpp:1565`, `:1669`, `:1787`; `core/SaveGameIterator.cpp:552`; `core/Scriptable/Actor.cpp:5739`; `GUIScripts/GUIWORLD.py:130`. master: yes (`Game.cpp:1657`, `SaveGameIterator.cpp:537`).
- **`InfoPoint::CheckTravel` / why does an exit click do nothing?** A party travel region needs `EveryoneNearPoint` for movable members (else `CT_GO_CLOSER`, no message); a selected actor needs every selected one near. `core/Scriptable/InfoPoint.cpp:72-96`. master: yes (`:75`).
- **Load screen on area change?** `Map::MoveToNewArea` loads the destination with `loadscreen = false` after the first area ("add a GUIEnhancement bit … if anyone ever complains"), as does `MoveBetweenAreasCore` ([area-change-load-screen](/tasks/area-change-load-screen.md)). `core/Map.cpp:515`; `core/GameScript/GSUtils.cpp:1409`. master: yes (`Map.cpp:265`).
- **`GemRB.MoveToArea` / does it reposition the party?** No: it removes each actor from its map and `AddActor`s it to the new one with its old `Pos`. `plugins/GUIScript/GUIScript.cpp:8082`. master: yes (`:8069`).
- **`Selectable::IsOver` / what does a click hit?** The selection circle around `Pos` (±16×±12 for circle size < 2), not the sprite. `core/Scriptable/Selectable.cpp:83-90`. master: yes (`:69`).
- **`Actor::RefreshPCStats` / thief-skill bonus for non-thieves?** Every actor gets the `GetSkillBonus` (dex and race tables) on its thief skills, with 0 thief levels too ([skill-checks](/decisions/skill-checks.md)). `core/Scriptable/Actor.cpp:3077-3084`. master: yes (`:3135`).

## Rest and journal
- **`Game::RestParty` / how long?** Always 8 hours of `Time.hour_size` (rest-until-healed loops in 8-hour steps). `core/Game.cpp:1933`, `:1962-1963`. master: yes (`:1949`).
- **`RestParty` with a dream / missing `drmtxt2.2da`?** `GetResourceStream("drmtxt2")->Size()` with no null check crashes; the port ships an empty one ([drmtxt2-upstream-mr](/tasks/drmtxt2-upstream-mr.md)). `core/Game.cpp:1990`. master: yes (`:1977`).
- **`AddJournalEntry` / which string does it fetch?** `HCStrings::JournalChange` through `strings->GetStringBlock` on every add, so that strref must be valid (the port sets row 28 of `strings.2da` to 0). `core/Game.cpp:1081`, `:1103`. master: yes (`:1092`).
- **`TLKImporter::GetStringBlock` / strref -1 or past the end?** No bounds check: it seeks to `18 + strref*0x1A` and fails with "Invalid seek position". `plugins/TLKImporter/TLKImporter.cpp:421`. master: yes (`:439`).

## GUI and GUIScript API
- **Esc / `Window::OnKeyPress`?** Unmodified Esc that no subview took closes the focused window (`Close()`); for GAMEWIN the next mouse event hits `assert(target == nullptr || target->IsVisible())` ([Esc guard](/engine/esc-guard.md)). `core/GUI/Window.cpp:695-697`, assert `:565`. master: yes (`:679`, `:549`).
- **Window content size (`ContentView::ResizeToSubviews`)?** The content view is the union of the subviews' frames (hidden ones too); `SizeChanged` scrolls it by the shrink. `core/GUI/ScrollView.cpp:30-41`, `:54`. master: yes (`:39`).
- **`GemRB.SetTimer(cb, ms, repeats)` / how often?** Default `repeats = -1` = forever; `0` fires once; `N > 0` fires N+1 times. `plugins/GUIScript/GUIScript.cpp:12356`; `core/Timer.h:71-77`. master: yes (`Timer.h:55`).
- **`GemRB.SetFullScreen(-1)` / toggle?** No: the int goes to `SetFullscreenMode(bool)`, so -1 = on. `plugins/GUIScript/GUIScript.cpp:11512-11516`; `core/Video/Video.h:141`. master: yes (`Video.h:125`).
- **`GemRB.GetAreaInfo()` PositionX/Y?** The mouse position, not the view. `plugins/GUIScript/GUIScript.cpp:12698`. master: yes (`:12707`).
- **Area zoom range?** `SetScalePercent` clamps to 25..160 % in 5 % steps (the reference said 155); no zoom while the `Zoom Lock` var is 1. `core/GUI/GameControl.cpp:2913-2921`, `:2467`. master: yes (`:2905`).
- **`FixEngineRoom` / a stock Python bridge?** It runs `Maze.CustomizeArea` in GUIScript, the only action that calls Python. `core/GameScript/Actions.cpp:5884-5891`. master: yes (`:5906`).
- **Game feature flags (`HasFeature`)?** `game_flags` maps each `GFFlags` to a `gemrb.ini` `[resources]` key read with `GetKeyAsBool(..., false)`: absent = off. `core/Interface.cpp:1411`, `:1593`. master: unchecked.
- **Gear overlay colours (weapon/offhand/helmet part palettes)?** `SetupColors` passes the `PaletteType` value (`PAL_WEAPON` 5, `PAL_OFFHAND` 6, `PAL_HELMET` 7) to `SetupPaperdollColours`, which shifts each colour stat by `8 * type` clamped to 31: gear parts read only bit 31 (gradient 0 or 1), not byte 1/2/3 that opcode 7 writes ([upstream-gear-palette-shift](/tasks/upstream-gear-palette-shift.md), 2026-12-04). `core/CharAnimations.cpp:567`, `:2953`; enum `core/CharAnimations.h`. master: yes (`:551`, `:2932`).
- **Spell casting sound name (`CHA_sm00`)?** The SPL casting graphics word indexes `cgtable.2da` (SOUND column, read signed; `*` gives 0, `-1` or a missing row gives no sound). With `CastingSounds` it plays `CHA_<g><t><nn>`: g = `s` for a cast of 3 or fewer ticks or a caster that is not male or female (when `EnhancedCastingSounds` is also on), else `m`/`f`; t = `p` priest, `m` wizard. Without either flag it plays `CAS_P<t><n><g>`. dsport ships a cgtable with SOUND -1 ([cha-sm00-sound-warning](/tasks/cha-sm00-sound-warning.md)). `plugins/SPLImporter/SPLImporter.cpp:35-77`; `core/Spell.cpp:104-147`. master: unchecked.

## Startup and files
- **"Unable to create cache directory"?** `Interface` throws it when `MakeDirectories(CachePath)` fails; `MakeDirectory` accepts only success or `EEXIST`, and a drive root like `C:` gives `EACCES` ([upstream-makedirectories-drive-root](/tasks/upstream-makedirectories-drive-root.md)). `core/Interface.cpp:323`; `core/System/VFS.cpp:465`, `:479`. master: yes (`Interface.cpp:306`).
- **First GUIScript?** The engine calls `SetNextScript("Start")`. `core/Interface.cpp:419`. master: unchecked.

## Bundle pages on 0.9.5
The GemRB bundle (`D:/Downloads/gemrb/gemrb/.okf/`) was written on master. Pages the port leans on, compared with the 0.9.5 source on 2026-12-04 (status per row in the [side map](/engine/index.md#gemrb-side-map)):
- `subsystems/gamescript.md`: **differs** in one detail. It gives action functions as `void fn(Scriptable*, Holder<Action>)`; 0.9.5 has `void fn(Scriptable*, Action*)` (`core/GameScript/Actions.cpp:3639`; master `Holder<Action>` at `:3641`). The file table, binding by name, `gemact.ids`/`gemtrig.ids` and the `dlginst`/`scrinst`/`instant.ids` flags hold (`GameScript.cpp:1765`, `:1807-1813`).
- `subsystems/guiscript.md`: holds. `SetNextScript("Start")` (`core/Interface.cpp:419`), `GWindow`/`GControl` (`GUIScripts/GUIClasses.py:200`, `:258`), `GameCheck.IsBG1`/`IsBG2OrEE`/`IsIWD2`/`IsPST` (`GUIScripts/GameCheck.py:29-53`), `LoadWindow(7, "START")` in `bg2/Start.py:94`. Its "~line 13195" footnote is master's; 0.9.5 `GUIScript.cpp` has 13,580 lines.
- `data/ie-file-formats.md`: holds. Every plugin it names exists in 0.9.5 `plugins/`.
- `data/gemrb-ini-feature-flags.md`: holds. `game_flags` and `GetKeyAsBool(..., false)` at `core/Interface.cpp:1411`, `:1593`; every key it names is in the 0.9.5 core; `GemRB.SetFeature` exists (`GUIScript.cpp:12759`).

No page is wrong enough for 0.9.5 to need a correction or a `ship` regeneration; mark new differences here.

## Unverified
Claims seen in dsport docs whose source line was not found this pass; check before relying on them:
- `OnCreation` fires once per Scriptable construction ([GemRB practicalities](/engine/gemrb-practicalities.md)).
- A `*` in a 2DA whose default is `0` reads back as `0` with `GTV_STR` (pitfalls).
- Posted `WM_KEYDOWN` needs the scancode in lParam bits 16-23 or SDL drops it (SDL, not GemRB).
- The CRE override script is at 0x248 and the death variable at 0x280 ([GemRB reference](/reference/gemrb-reference.md)); `CREImporter.cpp` reads them by sequence, not by offset.
- **Can a text-script parser fix return nullptr on a truncated string?** Not safely: the engine compiles param-less strings itself (`GenerateAction("MoveToPoint()")` per RandomWalkContinuous step in `core/GameScript/Actions.cpp`, `UseContainer()`, `Attack()`, ...) and several callers dereference the result unchecked. Stop at the NUL instead (`if (*src) src++`) ([upstream-text-action-param-overrun](/tasks/upstream-text-action-param-overrun.md), master cd2140f1a).
---
type: reference
title: "GemRB facts (0.9.5 source)"
description: "One entry per GemRB behaviour read in the 0.9.5 source (ship worktree): question, answer, file:line, date, whether master agrees. Search by action, trigger or function name."
status: draft
tags: [gemrb, engine, facts, gamescript, guiscript]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-04T12:00:00Z
sources:
  - id: ship-source
    resource: D:/Downloads/gemrb/gemrb-wt/ship/gemrb
    title: "GemRB 0.9.5 source, ship worktree at b774c087d"
  - id: master-source
    resource: D:/Downloads/gemrb/gemrb/gemrb
    title: "GemRB master clone at 5cc50149b (for the 'master' column)"
---

# GemRB facts (0.9.5 source)

**GemRB side:** every entry cites the 0.9.5 source; paths are relative to `D:/Downloads/gemrb/gemrb-wt/ship/gemrb/` (ship at `b774c087d`). "master" = also true on the GemRB clone's master (`D:/Downloads/gemrb/gemrb/gemrb/`, `5cc50149b`): yes (line there) / no / unchecked. The GemRB bundle describes master and stays map-level; this page holds the answers ([side map](/engine/index.md#gemrb-side-map)).

**Adding an entry** (AGENTS.md session loop step 2): a GemRB behaviour you had to read C++ for goes here, under its subsystem, as `**Name / question**: answer. file:line (date, task). master: yes/no/unchecked.` Re-check the line in the ship worktree; a claim whose line you cannot find goes under "Unverified". Keep the action, trigger or function name in the entry so Grep (and `tools/kb.py` once [kb-lookup-tool](/tasks/kb-lookup-tool.md) lands) finds it. Wider explanations stay in [GemRB practicalities](/engine/gemrb-practicalities.md) and [GemRB script execution](/engine/gemrb-script-execution.md).

All entries below were checked on 2026-12-04 (gemrb-facts-for-ship) unless dated otherwise; the task in brackets is where the fact was first found.

## Script passes and the action queue
- **`IF_NOINT` / does a new block start while an action is queued?** No, for a Scriptable with `IF_NOINT` (areas and other non-actors get it in the constructor) the script pass returns while `CurrentAction || GetNextAction()`. `core/Scriptable/Scriptable.cpp:72`, `:276`. master: yes (`:57`, `:290`).
- **Instant actions (`instant.ids`) / is SetGlobal queued?** Action flags come from `dlginst.ids`/`scrinst.ids` when present, else `instant.ids`; only listed actions run at once. The port's `gemrb/override/instant.ids` lists `SetGlobal` but not `IncrementGlobal`, so copies of one CRE script read the same counter (pitfalls). `core/GameScript/GameScript.cpp:1807-1810`; queue/run split `:2219`. master: yes (`:1795`).
- **`gemact.ids` / can our action ids clash with GemRB's?** Yes: `InitializeIEScript` loads `gemact.ids`/`gemtrig.ids` and adds or replaces entries in action/trigger tables by id (392-399), so dsport actions use 400+. `core/GameScript/GameScript.cpp:1765`, `:1790`. master: yes (`:1775`).
- **Trigger id too high in trigger.ids?** Logged "Trigger … is too high, ignoring" at init, but the entry stays in `triggersTable`, so text triggers (`GenerateTrigger`) still find it ([upstream-text-trigger-id-bounds](/tasks/upstream-text-trigger-id-bounds.md)). `core/GameScript/GameScript.cpp:1410`, `:1616`. master: yes (`:1395`).
- **`CacheScript` / why is the first area entry slow?** BCS is parsed straight from the stream with `ReadLine`, and `DataStream::ReadLine` reads one byte per `Read()` call ([bcs-upstream-patch](/tasks/bcs-upstream-patch.md)). `core/GameScript/GameScript.cpp:1831`, `:1846`; `core/Streams/DataStream.cpp:138`. master: yes (`DataStream.cpp:122`).
- **`ClearActions` action / does it stop a walk?** Yes: the action calls `tar->Stop(3)`, and `Movable::Stop` also `ClearPath(true)`. The internal `Scriptable::ClearActions` (used by ActionOverride and a new response) does not touch the path, which is why `SpellRES` after an override can stall: issue `StopMoving()` first (pitfalls). `core/GameScript/Actions.cpp:3651`; `core/Scriptable/Movable.cpp:476-479`; `core/Scriptable/Scriptable.cpp:427`. master: yes (`Actions.cpp:3653`).
- **`SpellRES` / `SpellCore` while the caster moves?** It frees the spell and returns (retries next tick) while `InMove()`: a leftover path keeps it waiting. `core/GameScript/GSUtils.cpp:2354`. master: yes (`:2336`).
- **`RandomNum` / does each evaluation re-roll?** No. `RandomNum(N,k)` tests `k-1 == RandomNumValue % N`, and `RandomNumValue` is rolled once per script pass (`GameScript::Update`) and in `GetRumour`; dialogs see whatever the last pass rolled. So `RandomNum(3,1..3)` in one pass are mutually exclusive. `core/GameScript/Triggers.cpp:2604-2609`; roll `core/GameScript/GameScript.cpp:1889`, `core/Interface.cpp:3554`. master: yes (`Triggers.cpp:2611`, roll `GameScript.cpp:1874`). Corrects the older "re-rolls on each evaluation" line in [GemRB reference](/reference/gemrb-reference.md).
- **RNG seed?** `RNG::RNG()` seeds from `time(NULL)`: parallel runs started in the same second roll the same dice ([harness-rng-seed](/tasks/harness-rng-seed.md)). `core/RNG.cpp:36`. master: yes (`:20`).
- **`MAX_MAPS_LOADED`?** 1; master areas stay loaded anyway, so `OnCreation` is no party-entered signal. `core/Game.cpp:83`, unload test `:777`. master: yes (`:67`).
- **Dialog open / do area actors keep walking?** No: with `DF_FREEZE_SCRIPTS` (a DLG without bits 0-2 in its flags) `Map::UpdateScripts` returns before actors step, so a dialog action that moves an actor waits for the dialog end ([dialog-self-move-stalls-actions](/tasks/dialog-self-move-stalls-actions.md)). `core/Map.cpp:720`. master: yes (`:472`).

## Triggers
- **`HaveSpellRES` / why always false?** `HaveSpell` and `HaveSpellRES` share one function; with int parameter 0 (every RES call) it returns false while `LastMarkedSpell == 0`: put `ForceMarkedSpell` first ([upstream-havespellres-marked](/tasks/upstream-havespellres-marked.md)). `core/GameScript/Triggers.cpp:1296`; table `GameScript.cpp:219-221`. master: yes (`Triggers.cpp:1281`).
- **`Spellbook::HaveSpell(resref)` / memorized or known?** Memorized and not depleted (`ms->Flags` set). `core/Spellbook.cpp:325-344`. master: unchecked.
- **`HasInnateAbility` / whose spells?** The table binds it to `HaveSpell`, so the object parameter is ignored and the script's own actor is checked; `GameScript::HasInnateAbility` is never called ([upstream-hasinnateability-unused](/tasks/upstream-hasinnateability-unused.md)). `core/GameScript/GameScript.cpp:203`; unused `Triggers.cpp:1275`. master: yes (`:187`).
- **`NextTriggerObject` / does it change the Sender?** No: `ReadCondition` drops it and puts its object into the next trigger's `objectParameter` ([upstream-next-trigger-object](/tasks/upstream-next-trigger-object.md)). In text triggers (dialog, `EvaluateString`) it has no function and is false. `core/GameScript/ParseBCS.cpp:175`; `GameScript.cpp:321`. master: yes (`ParseBCS.cpp:158`).
- **Text trigger without `(`?** `GenerateTrigger` computes `find_first_of('(') + 1 - start`; `"foo"` matches the last trigger.ids entry, `"!foo"` passes SIZE_MAX and fast-fails on MSVC ([upstream-text-trigger-negate-no-paren](/tasks/upstream-text-trigger-negate-no-paren.md)). `core/GameScript/ParseText.cpp:499`. master: yes (`:475`).

## Dialogs
- **Root state choice (`FindFirstState`)?** First root (in trigger order, `Order[]`) whose condition is true. `core/Dialog.cpp:59-67`. master: yes (`:24`).
- **Text-less continue / which transition wins?** Transitions are scanned from the highest index down ("descending, a la IE"), so the highest true continue wins. `core/DialogHandler.cpp:213-214`. master: yes (`:198`).
- **Transition actions / when do they run?** On choosing, the queue runs (`ProcessActions`), then `SetInterrupt(FALSE)` and, outside IWD/IWD2 and without `IE_DLG_IMMEDIATE`, `BreakInstants()` are queued before the actions, so they run on the next cycle. `core/DialogHandler.cpp:285-300`. master: yes (`:285` BreakInstants).
- **`InitDialog` / is LastTalker set for a door or container dialog?** No, only when the target is an actor; a non-actor dialog leaves the PC's previous partner in `LastTalkedToBy` ([harness-dialog-open-non-actor](/tasks/harness-dialog-open-non-actor.md)). `core/DialogHandler.cpp:92-96`. master: yes (`:77`).
- **Dialog end hook?** `EndDialog` calls `GUIWORLD.DialogEnded` by name, so GUIScripts can wrap it. `core/DialogHandler.cpp:183`. master: yes (`:168`).

## Party, travel, areas
- **`Game::GetPC(slot, onlyAlive)` / dead PC ahead of a living one?** Dead PCs decrement `slot` too, so `GetPC(i, true)` over `GetPartySize(true)` returns the wrong PC or `nullptr` (crash in `PartyHasItem`; [ship-getpc-onlyalive](/tasks/ship-getpc-onlyalive.md)). `core/Game.cpp:251-262`. master: yes (`:229`).
- **Whole party dead / when does the death screen open, and what still runs?** `Actor::Die` only sets `IF_JUSTDIED`; `STATE_DEAD` comes later in `CheckOnDeath`, after the death animation. `Game::UpdateScripts` runs `EveryoneDead()`: protagonist mode 1 (BG, Dark Sun) on Player1's `IF_JUSTDIED` or a dead state; mode 2 (IWD) only once every PC has a `STATE_NOSAVE` bit; mode 0 (PST) never. It then calls `GUIWORLD.DeathWindow`, which only `SetTimedEvent(DeathWindowEnd, 10)`. The game pauses and opens its modal 10 ticks later, and GameControl hotkeys keep working until then. In mode 2, `GetPC(0, true)` is `nullptr` there: quicksave (`CanSave`) and `RestParty(15)` (`CanPartyRest`, `assert(leader)`) crash (repro: [upstream-all-pcs-dead-null](/tasks/upstream-all-pcs-dead-null.md)). `core/Game.cpp:1565`, `:1669`, `:1787`; `core/SaveGameIterator.cpp:552`; `core/Scriptable/Actor.cpp:5739`; `GUIScripts/GUIWORLD.py:130`. master: yes (`Game.cpp:1657`, `SaveGameIterator.cpp:537`).
- **`InfoPoint::CheckTravel` / why does an exit click do nothing?** A party travel region needs `EveryoneNearPoint` for movable members (else `CT_GO_CLOSER`, no message); a selected actor needs every selected one near. `core/Scriptable/InfoPoint.cpp:72-96`. master: yes (`:75`).
- **Load screen on area change?** `Map::MoveToNewArea` loads the destination with `loadscreen = false` after the first area ("add a GUIEnhancement bit … if anyone ever complains"), as does `MoveBetweenAreasCore` ([area-change-load-screen](/tasks/area-change-load-screen.md)). `core/Map.cpp:515`; `core/GameScript/GSUtils.cpp:1409`. master: yes (`Map.cpp:265`).
- **`GemRB.MoveToArea` / does it reposition the party?** No: it removes each actor from its map and `AddActor`s it to the new one with its old `Pos`. `plugins/GUIScript/GUIScript.cpp:8082`. master: yes (`:8069`).
- **`Selectable::IsOver` / what does a click hit?** The selection circle around `Pos` (±16×±12 for circle size < 2), not the sprite. `core/Scriptable/Selectable.cpp:83-90`. master: yes (`:69`).
- **`Actor::RefreshPCStats` / thief-skill bonus for non-thieves?** Every actor gets the `GetSkillBonus` (dex and race tables) on its thief skills, with 0 thief levels too ([skill-checks](/decisions/skill-checks.md)). `core/Scriptable/Actor.cpp:3077-3084`. master: yes (`:3135`).

## Rest and journal
- **`Game::RestParty` / how long?** Always 8 hours of `Time.hour_size` (rest-until-healed loops in 8-hour steps). `core/Game.cpp:1933`, `:1962-1963`. master: yes (`:1949`).
- **`RestParty` with a dream / missing `drmtxt2.2da`?** `GetResourceStream("drmtxt2")->Size()` with no null check crashes; the port ships an empty one ([drmtxt2-upstream-mr](/tasks/drmtxt2-upstream-mr.md)). `core/Game.cpp:1990`. master: yes (`:1977`).
- **`AddJournalEntry` / which string does it fetch?** `HCStrings::JournalChange` through `strings->GetStringBlock` on every add, so that strref must be valid (the port sets row 28 of `strings.2da` to 0). `core/Game.cpp:1081`, `:1103`. master: yes (`:1092`).
- **`TLKImporter::GetStringBlock` / strref -1 or past the end?** No bounds check: it seeks to `18 + strref*0x1A` and fails with "Invalid seek position". `plugins/TLKImporter/TLKImporter.cpp:421`. master: yes (`:439`).

## GUI and GUIScript API
- **Esc / `Window::OnKeyPress`?** Unmodified Esc that no subview took closes the focused window (`Close()`); for GAMEWIN the next mouse event hits `assert(target == nullptr || target->IsVisible())` ([Esc guard](/engine/esc-guard.md)). `core/GUI/Window.cpp:695-697`, assert `:565`. master: yes (`:679`, `:549`).
- **Window content size (`ContentView::ResizeToSubviews`)?** The content view is the union of the subviews' frames (hidden ones too); `SizeChanged` scrolls it by the shrink. `core/GUI/ScrollView.cpp:30-41`, `:54`. master: yes (`:39`).
- **`GemRB.SetTimer(cb, ms, repeats)` / how often?** Default `repeats = -1` = forever; `0` fires once; `N > 0` fires N+1 times. `plugins/GUIScript/GUIScript.cpp:12356`; `core/Timer.h:71-77`. master: yes (`Timer.h:55`).
- **`GemRB.SetFullScreen(-1)` / toggle?** No: the int goes to `SetFullscreenMode(bool)`, so -1 = on. `plugins/GUIScript/GUIScript.cpp:11512-11516`; `core/Video/Video.h:141`. master: yes (`Video.h:125`).
- **`GemRB.GetAreaInfo()` PositionX/Y?** The mouse position, not the view. `plugins/GUIScript/GUIScript.cpp:12698`. master: yes (`:12707`).
- **Area zoom range?** `SetScalePercent` clamps to 25..160 % in 5 % steps (the reference said 155); no zoom while the `Zoom Lock` var is 1. `core/GUI/GameControl.cpp:2913-2921`, `:2467`. master: yes (`:2905`).
- **`FixEngineRoom` / a stock Python bridge?** It runs `Maze.CustomizeArea` in GUIScript, the only action that calls Python. `core/GameScript/Actions.cpp:5884-5891`. master: yes (`:5906`).
- **Game feature flags (`HasFeature`)?** `game_flags` maps each `GFFlags` to a `gemrb.ini` `[resources]` key read with `GetKeyAsBool(..., false)`: absent = off. `core/Interface.cpp:1411`, `:1593`. master: unchecked.
- **Spell casting sound name (`CHA_sm00`)?** The SPL casting graphics word indexes `cgtable.2da` (SOUND column, read signed; `*` gives 0, `-1` or a missing row gives no sound). With `CastingSounds` it plays `CHA_<g><t><nn>`: g = `s` for a cast of 3 or fewer ticks or a caster that is not male or female (when `EnhancedCastingSounds` is also on), else `m`/`f`; t = `p` priest, `m` wizard. Without either flag it plays `CAS_P<t><n><g>`. dsport ships a cgtable with SOUND -1 ([cha-sm00-sound-warning](/tasks/cha-sm00-sound-warning.md)). `plugins/SPLImporter/SPLImporter.cpp:35-77`; `core/Spell.cpp:104-147`. master: unchecked.

## Startup and files
- **"Unable to create cache directory"?** `Interface` throws it when `MakeDirectories(CachePath)` fails; `MakeDirectory` accepts only success or `EEXIST`, and a drive root like `C:` gives `EACCES` ([upstream-makedirectories-drive-root](/tasks/upstream-makedirectories-drive-root.md)). `core/Interface.cpp:323`; `core/System/VFS.cpp:465`, `:479`. master: yes (`Interface.cpp:306`).
- **First GUIScript?** The engine calls `SetNextScript("Start")`. `core/Interface.cpp:419`. master: unchecked.

## Bundle pages on 0.9.5
The GemRB bundle (`D:/Downloads/gemrb/gemrb/.okf/`) was written on master. Pages the port leans on, compared with the 0.9.5 source on 2026-12-04 (status per row in the [side map](/engine/index.md#gemrb-side-map)):
- `subsystems/gamescript.md`: **differs** in one detail. It gives action functions as `void fn(Scriptable*, Holder<Action>)`; 0.9.5 has `void fn(Scriptable*, Action*)` (`core/GameScript/Actions.cpp:3639`; master `Holder<Action>` at `:3641`). The file table, binding by name, `gemact.ids`/`gemtrig.ids` and the `dlginst`/`scrinst`/`instant.ids` flags hold (`GameScript.cpp:1765`, `:1807-1813`).
- `subsystems/guiscript.md`: holds. `SetNextScript("Start")` (`core/Interface.cpp:419`), `GWindow`/`GControl` (`GUIScripts/GUIClasses.py:200`, `:258`), `GameCheck.IsBG1`/`IsBG2OrEE`/`IsIWD2`/`IsPST` (`GUIScripts/GameCheck.py:29-53`), `LoadWindow(7, "START")` in `bg2/Start.py:94`. Its "~line 13195" footnote is master's; 0.9.5 `GUIScript.cpp` has 13,580 lines.
- `data/ie-file-formats.md`: holds. Every plugin it names exists in 0.9.5 `plugins/`.
- `data/gemrb-ini-feature-flags.md`: holds. `game_flags` and `GetKeyAsBool(..., false)` at `core/Interface.cpp:1411`, `:1593`; every key it names is in the 0.9.5 core; `GemRB.SetFeature` exists (`GUIScript.cpp:12759`).

No page is wrong enough for 0.9.5 to need a correction or a `ship` regeneration; mark new differences here.

## Unverified
Claims seen in dsport docs whose source line was not found this pass; check before relying on them:
- `OnCreation` fires once per Scriptable construction ([GemRB practicalities](/engine/gemrb-practicalities.md)).
- A `*` in a 2DA whose default is `0` reads back as `0` with `GTV_STR` (pitfalls).
- Posted `WM_KEYDOWN` needs the scancode in lParam bits 16-23 or SDL drops it (SDL, not GemRB).
- The CRE override script is at 0x248 and the death variable at 0x280 ([GemRB reference](/reference/gemrb-reference.md)); `CREImporter.cpp` reads them by sequence, not by offset.
- **Can a text-script parser fix return nullptr on a truncated string?** Not safely: the engine compiles param-less strings itself (`GenerateAction("MoveToPoint()")` per RandomWalkContinuous step in `core/GameScript/Actions.cpp`, `UseContainer()`, `Attack()`, ...) and several callers dereference the result unchecked. Stop at the NUL instead (`if (*src) src++`) ([upstream-text-action-param-overrun](/tasks/upstream-text-action-param-overrun.md), master cd2140f1a).
- **SpellRES of a resref with no SPL?** `GetSpellDistance` (`core/GameScript/GSUtils.cpp:2041`) logs "Spell couldn't be found" and returns distance 0, so SpellCore's range check then wants the caster at the target; whether the action is released or keeps walking is not checked ([ds2-dscombat](/tasks/ds2-dscombat.md)).
