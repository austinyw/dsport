---
type: task
title: 'Translated TRANSFORM creates its creature after the rest of the response'
description: 'TRANSFORM becomes ActionOverride(<who>,CreateCreatureObjectOffset(...)); when <who> is the sender, the creation goes behind the response''s other actions, so actions on the new object in the same response (ChangeEnemyAlly, ChangeSpecifics, SetDialog) find nothing.'
status: draft
task_state: open
verify: [ds2_faction_staged]
parent: ds2-faction-infighting
priority: 6
size: M
touches: [tools/translate/actions.py, tools/translate/instances.py, tests/scenarios/ds2_faction_staged.json]
verify: [ds2_faction_staged]
tags: [translator]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-04T00:00:00Z
---

# Translated TRANSFORM creates its creature after the rest of the response

**Opened (agent, 2026-12-04):** found in [ds2-faction-infighting](/tasks/ds2-faction-infighting.md).

## Found
- GPL 97's attack handler of object 280 (DS2 `DS280.baf`): `ActionOverride("DS280",CreateCreatureObjectOffset(
  "D1C00224",Myself,[0.0]))`, then `ChangeEnemyAlly("DS224",255)` and `ChangeSpecifics("DS224",8)`. Run by DS280
  itself, the ActionOverride appends the creation to DS280's own queue, behind the response's remaining actions, so
  both changes run before DS224 exists (harness run: `Specifics("DS224",8)` false until the `FS<oid>` mirror was
  added). The EA and the faction mark reach 224 only through the template mirrors `AL<oid>` / `FS<oid>`
  (`bafbuild.allegiance_blocks`); other actions on the new object (e.g. the dialog's
  `ActionOverride("DS280",SetDialog(...))`) have no such mirror.
- Comment in `actions.py` (TRANSFORM): the ActionOverride is there so `instances.py` expands it per placed instance.

## Do
- Count the DS1/DS2 responses where a TRANSFORM of the sender is followed by actions on the new object.
- Make the creation happen first (e.g. a plain `CreateCreatureObjectOffset` when `who` is `Myself`, keeping the
  per-instance expansion) or move the later actions into the new creature's script; scenario `ds2_faction_staged`
  must still pass.

## Done when
Actions after a self-TRANSFORM on the new object take effect in a harness scenario without the template mirrors.

## Result
- Result (2026-12-12): `instances.self_create_first` turns a self-TRANSFORM's `ActionOverride("DS<own>",CreateCreatureObjectOffset(...))` into the plain create when the object is placed once and the new name is not itself replaced/removed in that response, so GPL 97's `ChangeEnemyAlly/ChangeSpecifics("DS224",...)` in `DS280.baf` run after 224 exists. `ds2_faction_staged` checks the order in the action log (create by ds280 before its ChangeSpecifics). Multiply placed objects and TRANSFORMs of another object still rely on the mirrors: proposed [transform-queue-order-multi](/tasks/transform-queue-order-multi.md), [transform-other-queue-order](/tasks/transform-other-queue-order.md).

## Result
**Result (agent, 2026-12-12):** done. `instances.self_create_first` (run on each `DS<n>.baf` before the instance expansion) turns `ActionOverride("DS<n>",CreateCreatureObjectOffset(<cre>,Myself,[0.0]))` in the object's own script into the plain create when the object is placed once, the new object is not the sender's own oid, and the new name is not itself created/destroyed by an override in that response. Count (Stage A, BAF responses with a self-TRANSFORM followed by actions on the new object): DS2 34 (DS280 -> 224, DS279 -> 223, DS5505 -> 405, DS366 -> 501 rewritten; DS365 -> 366 kept, 366 is replaced in the same response; DS139 -> 139 kept, 28), DS1 2 (DS67/DS68 -> 138, multiply placed: kept, [transform-queue-order-multi](/tasks/transform-queue-order-multi.md)). Dialog DO blocks and TRANSFORMs of other objects: [transform-other-queue-order](/tasks/transform-other-queue-order.md). Evidence: `ds2_faction_staged` now runs at DebugMode 8 and checks run.log for DS280's `createcreatureobjectoffset` before its own `changespecifics`; on the build before the change the regex finds nothing (DS280 ran ChangeEnemyAlly/ChangeSpecifics at run.log lines 1369-1387, the create at 1393; 224's own mirror applied the mark, Sender ds224), after it PASS 10/10.

## Verifier

### Verifier fail 1 (2026-12-12)

Reasons: The task touches `tools/translate/instances.py` and `actions.py`, but its Result line leaves out the before/after `tools/todo_summary.py ds1` and `tools/todo_summary.py ds2` site totals that AGENTS.md requires of translator tasks; run both on main's Stage A and on this branch's, and put the totals and the delta (expected 0, since `self_create_first` only rewrites lines the translator already produced) in the Result line; nothing else needs changing.

- check-done-when: pass - On my DS2 build of this branch, `ds2_faction_staged` passed 10/10 and run.log shows DS280 creating 224 (line 1372) before its own ChangeEnemyAlly/ChangeSpecifics (lines 1378/1384), with the mirrors running only later as Sender ds224 (lines 1528/1607).
- check-scenarios: pass - The changed scenario starts the fight with Player1's attack, which fires DS280's translated AttackedBy script, and the new `log` check reads the engine's action order, not a value the scenario set.
- check-loosened: pass - `git diff main...HEAD -- tests/` only adds `"debugmode": 8` and one new `log` expect; no expect, wait or timeout was removed or loosened.
- check-todo-delta: fail - The change touches `tools/translate/`, but neither Result line gives the before/after `tools/todo_summary.py` site totals that AGENTS.md:13 requires (this branch now gives `ds2: 3984 untranslated GPL sites`).
- check-followups: pass - `transform-queue-order-multi` (multiply placed objects) and `transform-other-queue-order` (TRANSFORMs of another object or in dialogs) are both outside this task's "Done when", which covers only a self-TRANSFORM.
