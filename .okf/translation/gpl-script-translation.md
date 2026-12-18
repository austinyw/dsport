---
type: architecture
title: "GPL script translation"
description: "Translating Dark Sun GPL/MAS scripts into GemRB BCS (via BAF) and DLG (via .d) with symbolic execution."
status: draft
tags: [translator, gpl, baf, dlg]
generated:
  by: okf-backfill/0.12.0
  at: 2026-11-24T08:00:00Z
sources:
  - id: session-a8a6b7a9-76f6-4076-859e-9e21fd04e81d.jsonl-1733
    resource: session:a8a6b7a9-76f6-4076-859e-9e21fd04e81d.jsonl:1733
    last_modified: 2026-11-23T17:28:52Z
  - id: git-36a672af2973a26915368f1971f0ea82423d4fef
    resource: git:36a672af2973a26915368f1971f0ea82423d4fef
    last_modified: 2026-11-23T18:35:45Z
  - id: git-5d916e75809e63a942dc104bab36cdd7ab36e68f
    resource: git:5d916e75809e63a942dc104bab36cdd7ab36e68f
    last_modified: 2026-11-23T18:56:35Z
  - id: git-b6762d7d33b3896a37cdd6eb36f423920079d7d5
    resource: git:b6762d7d33b3896a37cdd6eb36f423920079d7d5
    last_modified: 2026-11-23T22:21:00Z
  - id: git-69ba504570c6882d7ad8024e4d8d74edde134435
    resource: git:69ba504570c6882d7ad8024e4d8d74edde134435
    last_modified: 2026-11-23T22:28:18Z
  - id: git-3f87f93a6ec0df06bc6b53aee94492e68d0b2a44
    resource: git:3f87f93a6ec0df06bc6b53aee94492e68d0b2a44
    last_modified: 2026-11-23T22:28:49Z
  - id: git-b8b91448ae8f336a1bcd543a6db8b7be14ce0e6b
    resource: git:b8b91448ae8f336a1bcd543a6db8b7be14ce0e6b
    last_modified: 2026-11-23T22:34:42Z
  - id: git-063e0df07b1d35ca783acaad92e75817828b5b41
    resource: git:063e0df07b1d35ca783acaad92e75817828b5b41
    last_modified: 2026-11-24T02:39:17Z
  - id: git-453df361bf72e2af82b4735cab6907e156275675
    resource: git:453df361bf72e2af82b4735cab6907e156275675
    last_modified: 2026-11-24T02:39:37Z
  - id: session-24741933-6db6-4803-9c9f-581007d2c142.jsonl-1985
    resource: session:24741933-6db6-4803-9c9f-581007d2c142.jsonl:1985
    last_modified: 2026-11-24T02:45:46Z
  - id: git-b2d90a8571082e81dd9874820cad78d59b14f9af
    resource: git:b2d90a8571082e81dd9874820cad78d59b14f9af
    last_modified: 2026-11-24T04:08:20Z
  - id: git-841ddc15a907cf6cb32c00f4fc173ba775c5c456
    resource: git:841ddc15a907cf6cb32c00f4fc173ba775c5c456
    last_modified: 2026-11-24T04:15:17Z
  - id: git-7db525ea6010c1b3bdfe8126aded98f52b4ab5ad
    resource: git:7db525ea6010c1b3bdfe8126aded98f52b4ab5ad
    last_modified: 2026-11-24T04:21:13Z
---

# GPL script translation

**GemRB side:** bundle `D:/Downloads/gemrb/gemrb/.okf/subsystems/gamescript.md`; doc `D:/Downloads/gemrb/gemrb-wt/ship/gemrb/docs/en/Engine/Triggers.txt`; source `D:/Downloads/gemrb/gemrb-wt/ship/gemrb/core/GameScript/` ([map](/engine/index.md#gemrb-side-map)).

## Decision

On 2026-11-23 the user chose to translate the Dark Sun scripts into GemRB-native BCS scripts and DLG dialogs (the alternative, option 1, is not described) because the result can be extended by hand for small changes later.

## Mechanics (`tools/gpl.py`, `gplir.py`, `vendor/`, `tools/translate/`)

- GPL is disassembled into a structured IR (vendored MIT parsers, `LICENSE.yuan-ti`); handlers and MAS inits are symbolically executed (`core.py`, `dlgbuild.py`, `bafbuild.py`, `actions.py`, `driver.py`).
- SEARCH needs the per-field type table (an expression follows a criterion only for some field types). DS1: GPLX 1 [0x3DE:0x441] in GPLDATA, expression for types 10 12 13 14. DS2 has no GPLX: its table is `FNFO` 2 in OBJEX.GFF (98 bytes, loaded to DS:60ED by DSUN.EXE file 0x72F02), and its SEARCH (file 0xCD88) reads an expression for raw types 0-5 and 9. `gpl.field_types` maps DS2's table onto DS1's codes, so both decoders run unchanged. Without it 91 DS2 chunks misdecode at the first SEARCH. DS2's opcode dispatcher (command table at DS:030A, file 0x4D30A) and expression evaluator (file 0xF738) accept the same bytes as DS1's.
- DS2 GPL 37 (the village peacekeeper's talk) at 0xD37 has `77 B3 …` (marker B3 where an object reference needs B1). DS2's evaluator rejects it as well, so the original game aborted the talk there, before its last two writes. We fix it: `gpl.PATCHES` holds byte fixes (applied only when the expected bytes match) and `gpl.chunk()` applies them; every decoder reads chunk bytes through it (`gpl.disasm`, `gplir.Chunk`, `translate/core.py` scans, `driver.py`). Report: DS2 350/350, DS1 250/250.
- DS2 object field 25 is a per-object bitfield (63 scripts; DS1 never uses it). On a talked-to NPC (`obj_special(0x27)`), bits 0 and 1 are that NPC's copy of the shared topic flags gflag[31] and gflag[93] (used by about 20 NPC scripts): a talk loads them (bit set: flag = 1, GPL 35 0x175, GPL 37 0xA44) and saves them at the end (GPL 35 0x13FD: clear, then OR `gflag[31] + 2*gflag[93]`). GPL 37's fixed tail clears the bits and sets them to 3 (as its bytes say, not GPL 35's save), so a later talk with the peacekeeper turns both flags on.
- Single-constant gstrs are inlined (`scan_constants`); END/CLOSE gstrs are window control, not text.
- **RAND and GET_STATUS conditions** (`core.rand_cmp_formula`, `status_cmp_formula`, `rand_global_set`; gap-cond-get-status, 2026-12-12). GPL `RAND(m)` is 0..m. `RAND(m) [+/- k] op c` → `RandomNumLT(m+1, c+1)` for `<` and `RandomNumGT(m+1, c+1)` for `>` (GemRB: `roll % n < k - 1` / `> k - 1`), or a constant where every roll agrees. A bare `IF(RAND(m))` → `RandomNumGT(m+1,1)`. `RAND(m) < gnum[77]` (the encounter chance each MAS sets) branches on every value of the global (`VAR_VALUES`); its only site, GPL 98's encounter, is not walked any more (`core.CALL_ENTRY`, translator-internals "Calls walked from a later entry"). `v = RAND(m) [+ c]` too wide to fork → `SetGlobalRandom(v, c, c+m)`, and later tests on v test the roll itself (env `_randx<key>`, `core._subst_rand`), not the global: the test is often a trigger of the block or reply whose own actions run the SetGlobalRandom, so the global still held the old value (S0564604 `GlobalGT(v,1)` beside `DO SetGlobalRandom(v,..)`). One script pass reads one roll, so the tests agree with each other; the global serves v's other uses. Dialog `RandomNumLT/GT` are pinned like `RandomNum` in traced builds (`dsrc.pin_random`: pinned roll = DSRAND - 1; `DSHarness.Eval` reads them as `GlobalLT/GT("DSRAND")`). GET_STATUS(obj): every DS1 test is `> 2` (the text says the NPC was killed) or `< 3`/`< 2` (it still acts), so the port reads alive as 0 and dead as 3: `> 2` → `Dead("DS<id>")`, `< 3` → `!Dead`. `v = GET_STATUS(..)` then `v > 2` works like RANGE (`CALL_VARS`). Not covered: `RAND(9 < 3)` (GPL 84@0x19a9, a constant argument), `v = v +/- RAND`, a negative base.
- Merged paths and dialog roots use conjunctive normal form; engine values with no static meaning (OPAQUE) make the condition untranslatable instead of being compared against a stale value.
- A region's MAS init becomes a guarded area script ([Area conversion](/conversion/area-conversion.md)); long handlers are cut into units ([Script resumable handlers](/translation/script-resumable-handlers.md)); trigger registrations become dispatch blocks ([Object triggers](/translation/object-triggers.md)); position tests become rectangles ([Party position checks](/translation/party-position-checks.md)).
- Dialogs: [Dialog translation](/translation/dialog-translation.md).

## Action mapping

- CLONE and TRANSFORM (REQUEST 9) become CreateCreature actions with DestroySelf ordered last (`order_actions`), because an actor's queue stops at DestroySelf; GETXY records the object cell.
- SET_ALLEGIANCE (REQUEST 18), HUNT, GOXY: [Allegiance and hostility](/gameplay/allegiance-hostility.md), [Movement run mode](/gameplay/movement-run-mode.md).
- TELEPORT into storage: [Storage region teleports](/translation/storage-region-teleports.md).
- **Items** (`actions.ITEM_OPS`, `core.search_formula`; item ids are the records with an ITM, `core.ITEMS`, [Item conversion](/conversion/item-conversion.md)):
  - GIVE(n, item, to, 9999) → `GiveItemCreate("DI…",to,0,0,0)` n times; from the party → the receiver runs `TakePartyItemNum`; from an object → `DestroyItem` by the giver + `GiveItemCreate` (creatures carry no items yet, so this is a move once they do and a create until then).
  - TAKE(n, item, party, 9999) → `DestroyPartyItem("DI…",0)` n times (32767 → `,1` = all); to an object → it runs `TakePartyItemNum`/`TakePartyItemAll`; from an object → `DestroyItem` (+ `GiveItemCreate` to the receiver).
  - DROP(32767, 32767, who) → `DropInventory()` (32766 → Player1-6); a single-item DROP stays TODO.
  - SEARCH(party or gname[5], words 77-80, field 72 = id) → `PartyHasItem("DI…")`; another object → `HasItem("DI…",obj)`; SEARCH(32766, words 0-0, id) → `InParty("DS<id>")`. Compared with 0/1 or > 0. DS2's ready list (range 16-17) → `HasItemEquiped`; an item's total quantity (`[72 == id, 82 total]`) compared with a number → `NumItems[Party][GT|LT]`; a bare SEARCH statement (result unused) → nothing ([DS2 field map](/reference/ds2-field-map.md)). Other criteria and totals assigned to variables stay TODO.
  - `ACCUM <= … GIVE(…) …` runs the GIVE (`actions.accum_effects`) and replaces the call by its count: GiveItemCreate never fails (GemRB drops what does not fit), so the `GIVE()==0` inventory-full branches (CLONE of the item at the PC's cell) fold away. This also removed 32 item objects that were being built as creatures.
  - `DestroyPartyItem` is extra action 402 in our `action.ids` (`gen_ids.py`); GemRB's `DestroyPartyItemNum` is not registered, hence the repetition.
  - TODOs (DS1): GIVE 311 → 176, TAKE 86 → 57, SEARCH 239 → 197, DROP 17 → 9. Left: `v = SEARCH(…)` assignments (~170, [task](/tasks/rand-assignments.md)), GIVE into area objects such as chests (no ARE containers yet, ~70), TAKE from `gname[8]` ([task](/tasks/other-object-register.md)), computed items (NUMTONAME), multi-criterion SEARCH, GIVE/TAKE as assigned values.
- Untranslated paths are written to `todo/` (`todo_rgnXX.txt`, one line per statement: `<where>: GPL <file>@<addr> <statement>  -- <reason>[; <effect>]`). The completion measure is **distinct sites** (`<file>@<addr>`), counted by `tools/todo_summary.py [ds1|ds2] [--main]` (reason groups with numbers and parenthesised detail normalised; `registered always` lines are notes, not gaps). The task board shows main's totals with the change since the previous Stage A commit; history in `work/todo-history.csv` (todo-burndown-metric, 2026-12-04: DS1 1,440 sites at adf7398 from the region files alone; counting `todo_script_dialogs.txt` too (dialogs started by scripts, from c97c65b 2026-11-23), as the counter does since todo-burndown-metric-historical: **1,910**, 470 of them only in script dialogs, 585 conditions assumed true, 394 bodies skipped; a DS2 worktree build, region files only: 3,581). The `// TODO` comments in the generated `.baf`/`.d` are the same sites (947 of 948), plus (until ds1-translator-gaps, 2026-12-04) 23 area-script blocks left out as "condition too big for CNF". The big DS1 groups each have a `gap-*` task; the rest is triaged by [ds1-translator-gaps](/tasks/ds1-translator-gaps.md).
  - **History** (`tools/todo_history.py`, todo-burndown-metric-historical, 2026-12-04): Stage A of 34 main commits from 2026-11-23 on (up to four per day, sampled) rebuilt in a scratch checkout and counted with today's counter; `tools/todo_history.py --table` prints the table from `work/todo-history.csv`. DS1, last sampled point of each day:

    | Day | Sites | Commit |
    |---|---|---|
    | 2026-11-23 | 3,297 | c69c49a |
    | 2026-11-24 | 3,325 | f6ef14b |
    | 2026-11-26 | 3,508 | 2a4ce05 |
    | 2026-11-27 | 2,596 | c7b76aa |
    | 2026-11-28 | 2,261 | 4bff7c5 |
    | 2026-11-29 | 2,234 | cfe27cb |
    | 2026-12-01 | 2,050 | d98884d |
    | 2026-12-02 | 1,987 | 0836ec2 |
    | 2026-12-03 | 1,927 | 14ea64a |
    | 2026-12-04 | 1,910 | adf7398 |

    A step between two sampled points can span several commits; it is named by its later point. Largest drops: -678 to 5e6453e (11-27, installer-stage-split), -195 to dffc225 (ds1-party-chargen), -190 to 4f7ddc2 (continue-button-label), -139 to 08df513 (ds-rule-tables), -120 to ca71bce (item-script-actions). The three real rises are recounts, not regressions: the translator started reading code it had skipped, so the gaps in that code became countable. +655 from 9a2dc21 (11-23 20:07, 2,642, before script-started dialogs) to c69c49a, past c97c65b (11-23 21:39, script-started dialogs, `todo_script_dialogs.txt`). +322 to 2a4ce05 (dialog-code-to-bcs). +148 to f6ef14b (usewith-dialogue-replies). The rest are +11 or less. DS2: 6,267 (233e2d9) → 6,053 (8c71b5c) → 4,986 (14ea64a, 12-03). DS2 rows are `failed` at fb61ef3 (its Stage A only extracted; the translator came later) and from c6d9737 on (Stage A dies on KeyError `IT1R`, fixed on ds2-main-build-baseline's branch).
  - **DS1 triage** ([ds1-translator-gaps](/tasks/ds1-translator-gaps.md), main 4e6ae3d, 1,910 sites; group: sites -> task). Covered: comparison 433 (lflag OR chains 168 + gflag chains 42 -> [gap-cond-lflag-or-chain](/tasks/gap-cond-lflag-or-chain.md); engine registers gname[1]/[2]/[4]/[10]/[6] ~140 -> [gap-cond-event-registers](/tasks/gap-cond-event-registers.md); GET_LOS 21 -> [gap-cond-get-los](/tasks/gap-cond-get-los.md); GET_STATUS 22 and RAND 15 (+ RAND command 7) -> [gap-cond-get-status](/tasks/gap-cond-get-status.md); the rest under 10 each); assignment 313 and lflag engine-computed 22 (SEARCH results, GPL 212/213) -> [gap-assign-search-and-copies](/tasks/gap-assign-search-and-copies.md); lnum engine 140 -> [gap-cond-engine-lnum](/tasks/gap-cond-engine-lnum.md); gnum engine 44 + global arithmetic 28 -> [gap-cond-engine-gnum](/tasks/gap-cond-engine-gnum.md); GET_LOS 69 -> gap-cond-get-los; FIGHT no speaker 58 + speaker only 42 -> [gap-fight-speaker-only](/tasks/gap-fight-speaker-only.md); BITSNOOP 53 -> [gap-cond-bitsnoop](/tasks/gap-cond-bitsnoop.md); CLONE computed cell 51 + computed object 12 + TRAP/PLACE_OBJECT 5 -> [gap-clone-computed-cell](/tasks/gap-clone-computed-cell.md); RANGE 50 -> the range-* tasks; object identity 44 -> [gap-cond-object-identity](/tasks/gap-cond-object-identity.md); talk trigger unplaced 41 -> [gap-talk-trigger-unplaced](/tasks/gap-talk-trigger-unplaced.md); GIVE computed item 39 + computed receiver 31 -> [gap-give-computed](/tasks/gap-give-computed.md); field of register 39 -> [gap-cond-register-is-object](/tasks/gap-cond-register-is-object.md); field comparison 33 -> [gap-cond-pc-fields](/tasks/gap-cond-pc-fields.md); CREATE_*_TRIGGER computed 47 -> [gap-trigger-computed-handler](/tasks/gap-trigger-computed-handler.md); TELEPORT to storage 28 -> [gap-teleport-storage-return](/tasks/gap-teleport-storage-return.md); triggers on an area object 28 -> [gap-area-object-triggers](/tasks/gap-area-object-triggers.md); CLEAR_LOS 26 -> [gap-clear-los-computed](/tasks/gap-clear-los-computed.md); GOXY 23 + SET_ALLEGIANCE/HUNT/TRANSFORM/... on a computed object 32 -> [gap-computed-object-actions](/tasks/gap-computed-object-actions.md); PRINT_NUMBER 23 -> [gap-print-number](/tasks/gap-print-number.md); PHYS_DAMAGE 21 + DAMAGE 16 -> [gap-damage](/tasks/gap-damage.md); TOGGLE_STATE 15 -> [gap-toggle-state-rest](/tasks/gap-toggle-state-rest.md); money 11 + xp 3 -> [gap-money-computed](/tasks/gap-money-computed.md); SETRECORD 10 -> [gap-setrecord-rest](/tasks/gap-setrecord-rest.md). Left without a task (under 10 sites each, about 90 in all): SEARCH criteria 9, ASK_YES_NO 9, DROP 7, STRING_COMPARE 7, READORDERS 6, TAKE forms 16, and one-to-three-site reasons. The 470 script-dialog-only sites have no group of their own: they fall in the same groups (comparison 96, assignment 56, FIGHT 31, CLONE 30, ...). The 23 CNF blocks were merged paths (`merge_paths` ORs the conditions of paths with the same actions) whose OR grew past `MAX_CLAUSES`; `blocks_baf` now falls back to one block per path (they are mutually exclusive): 19 of them come back as 58 blocks in 6 area scripts (D1RG29 32 blocks, D1RG0A 15, D1RG1D 10, D1RG2A 8, D1RG1A 7, D1RG0305 6). The other 4 (D1RG29, DS232, DS235, DS25) only reset handler locals: they stay out, since a reset-only block has no Continue(), matches every idle tick and starves the blocks below it (the first try split D1RG29's TN2264 idle paths and the well dialog of `area_object_sight` never opened).
- Older recorded TODO reductions (line counts): USE 103 to 17, LOOK 42 to 3, HUNT 2056 to 262, SET_ALLEGIANCE 1070 to 88, GOXY 582 to 54, TELEPORT 531 to 47.
