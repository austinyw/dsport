---
type: task
title: 'instances.py atoms: a write that shuts its source block lands a pass late when the atom is queued, so the block fires twice'
description: 'An instances.py atom whose instant actions sit behind a non-instant one (ActionOverride, DestroySelf, CreateCreature) is queued, so on the pass after its source block the blocks below still see the old values. 37 DS1 and 135 DS2 source blocks read such a variable in their own guard (resume var, trigger var, GF flag), have no inline or instant write that shuts the guard, and repeat CreateCreature/IncrementGlobal/PlaySound.'
status: draft
task_state: done
parent: baf-continue-atoms-instant-writes
priority: 2
size: M
depends_on: []
touches: [tools/translate/instances.py]
tags: [translator, instances]
verify: [atom_guard_write_once]
---

# instances.py atoms whose writes are queued

## Context
Found by baf-continue-atoms-instant-writes (2026-12-12; main's Stage A, fork f9c8a327). An atom's source block
(`SetGlobal("IX..",mask)`, no `Continue()`: `safe` in `instances._factor_baf` excludes it) ends the pass; the
atom blocks run at the top of the next pass. Their instant actions (`gemrb/override/instant.ids`) run at once only
while the queue is empty (`Scriptable::AddAction`, gemrb-facts "Does an instant action in a Continue() block
change what the next block tests?"). After the first non-instant action of that pass (an earlier atom's
`ActionOverride(..,DestroySelf())`, `ActionOverride(..,Attack(..))`, `CreateCreature`) every later write is queued
and lands at the end of the pass. With the actions inline the source block's writes were visible on that pass.
So a source block whose own guard is shut only by a deferred, queued write matches again on the next pass and
repeats its inline actions.

Examples (BAF of main's Stage A):
- D1RG1A01 block 39 (`Global("PD1RG1A01","GLOBAL",2)` + GF flags): IncrementGlobal("GN072",4),
  CreateCreature("D1C00211"), mask 58. Atom bit 8 holds `SetGlobal("PD1RG1A01","GLOBAL",0)` (the resume reset,
  deferrable since `_is_deferrable` only exempts PA/PW/IX/AS), bit 2 holds `ActionOverride("DS206",DestroySelf())`
  and comes first, so the reset is queued: next pass PD1RG1A01 is still 2 -> second GN072 += 4 and a second DS211.
- D2RG4308 (USEWITH handler of info point 2505, item DI02994): the trigger clear `SetGlobal("UW2505","GLOBAL",0)`
  is atom bit 8, behind bit 1's `ActionOverride("DS556",Attack(Player1))`. The next pass the whole unit 0 runs
  again: block 8 (PlaySound, Unlock/OpenDoor, DestroyPartyItem("DI02994",1): a second item if the party has one),
  and a spawn path (6 x CreateCreature("D1C00556")) when its RandomNum rolls again.
- DS122 block 21 (TL122 handler): GF344 and the ChangeEnemyAlly("DS122",255) that shut it are in atom bit 2,
  behind bit 1's DestroySelf -> a second set of 4 CreateCreature.
Per script: D2RG3D00 28, D2RG34 18, D2RG4303 17, D2RG4308 16, D1RG1A01 16, D2RG4300 15, D2RG3E 14, D2RG3D 14,
DS190 10, D1RG1D 10, D1RG1A 6, D1RG29 5, DS122 2, D2RG33 1.

Not proven in game yet: the gemrb-live session could not run D1RG1A01 (region script did not tick with
PD1RG1A01 = 2 set by hand; check how proximity region scripts are run) and D2RG43 starts an arrival dialog.

## Approach
1. Prove one case with a harness scenario (D1RG1A01: count DS211 / GN072 after the path; or D2RG4308 with two
   DI02994: count the items left).
2. Fix in `instances.py`: do not defer, for a block, an action that writes a variable (or an object's allegiance)
   its own condition reads (at least: resume `P..` variables, trigger `T<k>/U<k>` variables, and GF/GN flags
   read by the guard); or put such writes first in the atom block so they stay instant. Keeping them inline is
   the simple, safe choice; measure the BCS growth.
3. Rerun the check below: 0 flagged.

The check (worktree root, `python check.py ds1 ds2`): flags a source block whose condition reads a variable only
a queued atom write changes (no inline write, no instant atom write of a read variable), without an event
trigger or `ActionListEmpty()`, and with a non-idempotent inline action.
```python
import glob, re, sys
INST = re.compile(r'(SetGlobal|SetGlobalTimer|SetGlobalRandom|ChangeEnemyAlly|ChangeSpecifics|MoveViewPoint|MoveViewObject|DayNight|Weather|SetInterrupt|StartCutScene|StartCutSceneMode|EndCutSceneMode|CutSceneId|IncrementChapter|TriggerActivation|AmbientActivate|StartTimer|Continue)\(')
W = re.compile(r'(?:SetGlobal\w*|IncrementGlobal|ChangeEnemyAlly|ChangeSpecifics)\("([^"]+)"')
R = re.compile(r'(?:\w*Global\w*|BitCheck\w*|Allegiance|Specifics|General)\("([^"]+)"')
for game in sys.argv[1:]:
    n = flagged = 0
    for p in sorted(glob.glob(f'work/{game}/src/baf/*.baf')):
        bl = [(m[1], [a.strip() for a in m[2].splitlines() if a.strip() and not a.strip().startswith('//')])
              for m in re.finditer(r'^IF\r?\n(.*?)^THEN\r?\n\s*RESPONSE #\d+\r?\n(.*?)^END', open(p).read(), re.M | re.S)]
        atoms = []
        for i, (c, a) in enumerate(bl):
            m = re.fullmatch(r'\s*BitCheck\("(IX\w*)","(\w+)",(\d+)\)\s*', c)
            if m: atoms.append((m[1], int(m[3]), a))
        if not atoms: continue
        for i, (c, a) in enumerate(bl):
            for x in a:
                m = re.match(r'SetGlobal\("(IX\w*)","\w+",(\d+)\)', x)
                if not m: continue
                n += 1
                queued, inst, busy = set(), set(), False
                for var, bit, aa in atoms:
                    if var != m[1] or not int(m[2]) & bit: continue
                    for y in aa:
                        if y == 'Continue()': continue
                        w = W.match(y)
                        if INST.match(y) and not busy:
                            if w: inst.add(re.sub(r'_\d+$', '', w[1]))
                        else:
                            busy = True
                            if w: queued.add(re.sub(r'_\d+$', '', w[1]))
                reads = set(R.findall(c))
                inline = {w[1] for y in a if (w := W.match(y))}
                bad = (queued - inst - inline) & reads
                event = re.search(r"\b(AttackedBy|Died|Heard|Clicked|Entered|Opened|Closed|HitBy|Unlocked|TookDamage|SpellCast\w*|Trigger|WalkedToTrigger)\(", c)
                nonidem = [y for y in a if re.match(r"(CreateCreature|IncrementGlobal|AddGlobals|GlobalSubGlobal|PlaySound|CreateVisualEffect|ActionOverride\(\"[^\"]+\",(?!Attack|DestroySelf)|MoveViewObject)", y)]
                if nonidem and not event and bad and not (inline & reads) and not (inst & reads) and "ActionListEmpty()" not in c:
                    flagged += 1
                    print(p.split(chr(92))[-1], i, sorted(bad), nonidem[:3])
    print(game, 'atom source blocks', n, 'flagged', flagged)
```

## Done when
- A scenario fails before the fix and passes after; the check flags 0 blocks; the suite passes.

## Result
- Result: `instances.py` keeps inline a SetGlobal / ChangeEnemyAlly / ChangeSpecifics / OpenDoor / CloseDoor whose target the block's own condition reads (typed reads, `_guard_reads`). Check: DS1 3220 atom source blocks, flagged 0 (main 56); DS2 5980, flagged 0 (main 135). BCS: DS1 22,637,405 vs main 22,346,346 (+1.3%); DS2 33,103,417 vs main 32,903,299 (+0.6%). Scenario `atom_guard_write_once` (D1RG1A01 resume spawns one DS211): main FAIL (two DS211), this build PASS (`harness.py --prove`). `todo_summary.py` untranslated sites (main → branch): DS1 1209 → 1209, DS2 3800 → 3800, delta 0 (instances.py only rearranges translated BAF).

## Verifier

### Verifier fail 1 (2026-12-13)

Reasons: The fix, the scenario, the check and the suites all hold up, but the task touches `tools/translate/` and its Result line leaves out the before/after `tools/todo_summary.py` site totals that AGENTS.md:13 requires for translator tasks. Add them to the Result line: DS1 1209 → 1209 and DS2 3800 → 3800, a delta of 0, as expected since `instances.py` only rearranges translated BAF and adds or removes no untranslated sites.

- check-done-when: pass - `harness.py --prove atom_guard_write_once` gave "main's game FAIL, this build PASS" (rerunning main's half shows `expect FAIL only one Visitor was spawned`, GN072=5); the task's own check, which I pulled from the task file, printed "ds1 atom source blocks 3220 flagged 0 / ds2 … 5980 flagged 0"; `--gate` gave 16/16 passed for DS1 and 13/13 for DS2 (`--ds2`), both on builds `buildstamp.py` reports fresh.
- check-scenarios: pass - `atom_guard_write_once` sets start globals and lets the translated D1RG1A01 region script fire on its own (`until` GF161=1); the single `do ActionOverride(DS211,DestroySelf())` only counts how many Visitors were spawned; the expects check things the script did (no Visitor left, PD1RG1A01 reset from the 4 the scenario set to 0).
- check-loosened: pass - `git diff main...HEAD -- tests/` only adds `tests/scenarios/atom_guard_write_once.json`; no existing expect, wait or timeout changes.
- check-todo-delta: fail - the task touches `tools/translate/instances.py`, and AGENTS.md:13 requires the before/after `todo_summary.py` totals in its result line, but the Result line has none; I measured the delta at 0 (DS1 1209 → 1209, DS2 3800 → 3800, branch vs `--main`).
- check-followups: pass - `git diff main...HEAD --name-status -- .okf/tasks` shows only the task's own file modified; no new task files.
