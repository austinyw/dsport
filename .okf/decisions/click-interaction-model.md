---
type: decision
title: "Click interaction model"
description: "BG2-style click: talk, else USE, else LOOK; use-item-on via item then target; no new UI modes."
status: draft
tags: [interaction, click, decision]
generated:
  by: okf-backfill/0.12.0
  at: 2026-11-24T08:00:00Z
sources:
  - id: git-b2d90a8571082e81dd9874820cad78d59b14f9af
    resource: git:b2d90a8571082e81dd9874820cad78d59b14f9af
    last_modified: 2026-11-24T04:08:20Z
  - id: git-6afee7b2250c8266b2fab070780236fca2cd3374
    resource: git:6afee7b2250c8266b2fab070780236fca2cd3374
    last_modified: 2026-11-24T04:49:03Z
  - id: session-24741933-6db6-4803-9c9f-581007d2c142.jsonl-4933
    resource: session:24741933-6db6-4803-9c9f-581007d2c142.jsonl:4933
    last_modified: 2026-11-24T05:28:40Z
  - id: session-24741933-6db6-4803-9c9f-581007d2c142.jsonl-4954
    resource: session:24741933-6db6-4803-9c9f-581007d2c142.jsonl:4954
    last_modified: 2026-11-24T05:28:49Z
---

# Click interaction model

GemRB has a single click while DS had separate USE and LOOK commands. The user chose the "BG2-style click":

- Talk distance (learned 2026-11-28, talk-unreachable-npc; updated 2026-11-29, talk-range-far-serf): GemRB starts a click-talk once the PC is within 40 px + the clicker's `IE_DIALOGRANGE` (edge to edge; default 15) and keeps walking toward the target until then. DS talks from range (handlers refuse beyond their RANGE guard, 7 cells for the serfs standing inside D1RG26's blocked crop rows). Because `core.range_formula` now uses 4 search cells per DS cell for talker-side guards in dialogs (`Range(LastTalkedToBy, 28)` = 348 px vertical reach, matching DS's 48 px cells vertically), `Game.SetTalkRange` sets `IE_DIALOGRANGE` to `275` on every EnterGame (v1 CREs don't store the stat): 315 px edge-to-edge (~339–347 px center-to-center) reaches `DS66_10` (~294 px south) while staying inside the vertical 7-cell guard.
- Creature click order: talk handler, else USE, else LOOK. Creatures with USE/LOOK and no talk handler get those handlers as their dialog ([Creature dialogue](/gameplay/creature-dialogue.md)); the 7 creatures with a talk handler keep it.
- Non-actor objects: ARE info point; USE if set, else LOOK ([Object triggers](/translation/object-triggers.md)). Info points carry `TRAP_USEPOINT` (`0x400`, enabled by `HasNoNPCFlag = 1` in `gemrb.ini`) and a walkable `use_x`/`use_y` (`bafbuild.use_point`), so clicking from afar makes GemRB issue `TriggerWalkTo` and the handler runs only on arrival (`WalkedToTrigger` + `ObjectActionListEmpty(LastTrigger)` + `Range(LastTrigger,5)`). GPL `NEXTTO(a, b)` is satisfied (`True`) on info-point arrival (including script dialogs started by that click, e.g. organ 2022 `S049B0C1`) and translates to `RANGE(a, b) <= 1` elsewhere (2026-11-29, [nextto-adjacency](/tasks/nextto-adjacency.md); verified by `click_far_object`). Likewise `RANGE(party, clicked object) op n` in a click handler folds to a constant when the outcome is the same at 0 and 1 DS cell (`core.range_formula`, e.g. `< 10` in USEWITH handler of object 2013, GPL 47@0x0238; 2026-12-02, [range-owner-self-name](/tasks/range-owner-self-name.md)); an actor host's own `name(-oid)` is read as `Myself`.
- Use-item-on: no item cursor; USEWITH handlers are item-gated dialogue replies (built and verified 2026-11-24, [details](/translation/object-triggers.md#usewith-item-gated-replies)):
  - Creature (or actor-hosted object such as a door): while the party carries a registered item, a click/talk first opens the root `usewith<oid>`: `[Use <item>]` (one per item), `[Talk]` (pauses the root for 3 s and restarts the normal dialog), `[Leave]`.
  - Non-actor object (info point): a click with the item opens `W<oid>` as Player1: `[Use <item>]`, `[Use/Look]` (the normal USE/LOOK click handler), `[Leave]`. Without the item the click behaves as before.
  - Scenarios: `usewith_creature` (Pot of Water on prisoner 318), `usewith_object` (Slavepen key on door 2151), `usewith_infopoint` (empty pot on the well 1250).
- No new UI modes.

Verified by scenarios `click_look` and `click_use_creature` ([Play-test harness](/testing/play-test-harness.md)). Hit testing uses the feet circle ([GemRB script execution](/engine/gemrb-script-execution.md)).
