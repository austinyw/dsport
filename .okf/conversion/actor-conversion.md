---
type: architecture
title: "Actor conversion"
description: "Converting Dark Sun actors, sprites and script-created objects into BAM and CRE files."
status: draft
tags: [actors, cre, bam]
generated:
  by: okf-backfill/0.12.0
  at: 2026-11-24T08:00:00Z
sources:
  - id: git-36a672af2973a26915368f1971f0ea82423d4fef
    resource: git:36a672af2973a26915368f1971f0ea82423d4fef
    last_modified: 2026-11-23T18:35:45Z
  - id: git-b8b91448ae8f336a1bcd543a6db8b7be14ce0e6b
    resource: git:b8b91448ae8f336a1bcd543a6db8b7be14ce0e6b
    last_modified: 2026-11-23T22:34:42Z
---

# Actor conversion

- `tools/actors.py`, `sprites.py`, `scmd.py`: actor types and sprite conversion from SCMD to BAM and CRE.
- `translate.core.cre_name(oid)` gives the CRE resref of an object; creatures are scripted by an override script `DS<oid>` (CRE script field 0x248), which hosts their object triggers ([Object triggers](/translation/object-triggers.md)).
- Objects created by script (CLONE/TRANSFORM) that no region places get a CRE built in `build_game.py`, which also reports any missing OJFF ([GPL script translation](/translation/gpl-script-translation.md), [Prisoner freeing](/gameplay/prisoner-freeing.md)).
- **Inventories** (2026-11-26): `actors.carried_items` puts a creature's RDFF-carried items (`monsters.json` `carried`) that convert to ITMs (`items.converted_ids`) into its CRE backpack, unequipped: 98 creatures, 479 items. CRE slot-table word i is the slot of `slottype.2da` row i + 1 (the fist row is not saved, `CREImporter::ReadInventory`); backpack rows have SLOTTYPE -1, so words 21-36 (`actors.backpack_words`). Item entries are appended after the template's 38-word slot table (`formats.make_cre(items=, slot_words=)`), flag identified; charges = quantity for stacks, else the record's charges. Equipping (combat stats) is left to [Monsters as full CREs](/tasks/monsters-full-cre.md). Scenario `creature_items` (the Trustee 89 carries the Slavepen key).
- **Stance BAM check** (2026-12-02, task build-check-stance-bams): stock GemRB crashes when a scripted `PlaySequence`/`SetSequence`/`PlaySequenceGlobal` puts an actor into a stance whose BAM is missing (null `GetAnimation()` in `PlaySequenceCore`); drawing one only logs `Couldn't create animationfactory`. `tools/check_anims.py` (run at the end of every Stage B build, standalone `check_anims.py [game dir]`, `--selftest` for the names) maps each CRE's animation id (0x28) and each scripted `Polymorph` id through avatars.2da and derives the BAM names per stance as `CharAnimations::GetAnimResRef` does for TYPE 0 (VHR suffixes, unarmed: `g1`, `g11`-`g19`, `a1`/`a3`/`a5`, `ca`, `sa`, the bare prefix for HIDE), 3 (`G1`+`G1E`), 11 (`g1`-`g3` x parts 1-4) and 13 (the prefix). Missing BAMs are `anims: WARNING` lines; a sequence action that resolves (script owner, ActionOverride or CRE script name 0x280) to a missing stance is an `anims: ERROR` and fails the build. Targets it cannot resolve (area scripts, Player1, ...) are warned about. PCs (DPCxx, TYPE 3) have every stance.
- **Door actors**: see [Area conversion](/conversion/area-conversion.md) (invisible, non-blocking actors for script-hosting doors).
- **Combat fields** (2026-11-26): attacks per round at 0x53 from the DS natural attacks (1..5), default script 0x268 = `DSCOMBAT` for creatures ([Allegiance and hostility](/gameplay/allegiance-hostility.md)).
- **Instance names** (2026-11-26): the k-th placed copy of a multi-placed object gets ARE actor name `DS<oid>_<k>` with flag AF_NAME_OVERRIDE (8) ([Object triggers](/translation/object-triggers.md#multi-instance-objects-2026-11-26-task-name-wide-object-actions)).
- **DS stats** (2026-11-26, task [Monsters as full CREs](/tasks/monsters-full-cre.md)): `monsters.json` now has the character record's `race`, `alignment`, `classes` [(code, level)], `attacks_halves` and `saves` (+0x37-0x3B, AD&D order = CRE 0x54-0x58). `make_cre` writes saves, levels (0x234-0x236), alignment (DS 1-9 LG..CE -> alignmen.ids 0x11..0x33, `actors.ds_alignment`) and the six abilities. Attacks per round: `formats.apr_code(halves)` (even 2n -> n, odd -> 6+n = n+1/2). GemRB takes THAC0 and saves from the CRE fields for NPCs, so the empty class tables don't matter here.
- **Natural attacks**: one fist-type (itemtype 28) ITM per creature, `DN<dice><sides><bonus>` (`items.natural_weapon`), undroppable and not shown; it uses the dice of the attack used most, with the bonus set so mean damage per attack matches the DS mix; attacks per round = the sum of the natural attacks' halves. Put in weapon slot word 9 (slottype.2da row 10) and equipped (selected-weapon word 38 = 0). Only for creatures with no melee weapon (see Equipment).
- **Equipment** (2026-11-26, [task](/tasks/creature-equipment.md)): DSUN.EXE's AI re-equips at every round start (turn flag 0x40 is in the 0x3FF reset, `612E:0252`): the best melee weapon carried goes in hand (score `612E:0350`: dice x sides + 2 x damage bonus + 4 x item bonus + 10 if magic or metal + 3 x material penalty; `items.melee_score`). The build wears it in weapon word 9 instead of the natural weapon (84 of 269 creatures), and attacks per round become the character record's `attacks_halves`. Armour is never re-equipped: only worn pieces (slot < 14; one in the shipped data, Arant's Grey's Scale) count, placed by IT1R placement (`actors.PLACEMENT_SLOT`, not the DS slot number: Grey's Scale is legs but sits in slot 0); legs have no IE slot, so its AC goes into the CRE base AC and the item stays in the pack. Unworn armour and shields stay in the pack. Scenario `creature_equipment` (Arant: long sword in hand, AC 8). A single hit can't tell weapon dice from the natural ones (overlapping ranges), so the scenario checks the equipped weapon, not damage.
