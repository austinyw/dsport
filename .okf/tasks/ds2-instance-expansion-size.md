---
type: task
title: 'DS2 build: 967,169 name-wide action lines'
description: 'instances.expand_sources adds 967,169 lines to the DS2 sources (DS465.baf alone 8.5 MB) for 51 multiply placed objects; find a smaller form.'
status: draft
task_state: done
priority: 5
size: S
depends_on: [/tasks/ds2-build-translator.md]
touches: [tools/translate/instances.py]
tags: [ds2, build]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-03T00:00:00Z
---

# DS2 name-wide action expansion size

**Opened (agent, 2026-12-03):** from [ds2-build-translator](/tasks/ds2-build-translator.md). `instances.expand_sources` repeats actions on `DS<oid>` for each other placement: DS1 adds 146,451 lines for 80 objects, DS2 967,169 for 51 (the `DS465/DS467/DS433.baf` creature scripts are ~8.5 MB each; `work/ds2/src` baf 108 MB, dlg 337 MB). Stage A takes ~45 min, Stage B compiles it all.

## Do
- Find which objects and actions blow up (likely the DS2 global scripts' blocks copied per instance) and whether GemRB's name-wide forms or a per-instance script can replace the copies.
- DS1 output may change only in size, not behaviour: all scenarios pass.

## Result (agent, 2026-12-03)
**Where it blows up (DS2 Stage A before the change, 967,169 lines):** creature scripts 860,761, dialogs 106,408. `DS433/DS434/DS465/DS467.baf` add 94,560 each (object 467 has 10 placements in one area, 433/434 4 each): the same FIGHT handler repeated over ~1,666 blocks. By action: `ChangeEnemyAlly(..,255)` 613,577, `ActionOverride(..,Attack(Player1))` 313,338, `ActionOverride(..,DestroySelf())` 22,931, `ChangeEnemyAlly(..,4)` 11,980. DS1 (146,451): dialogs 139,731 (e.g. `S148B324.d`, 2,884 DO blocks), mostly `ChangeEnemyAlly` 57,163 and `Attack` 50,304.

**What cannot replace the copies:**
- GemRB has no action that reaches every actor of a script name: by-name objects resolve to one actor of the sender's area (`Matching.cpp` GetActorFromObject), and no action iterates matching actors (an engine change would need the user, working-rules "Never edit GemRB").
- A per-placement script (as `bafbuild.allegiance_blocks`, `AL<oid>`, extended to every multiply placed object; tried): GemRB hibernates actors out of sight with no actions (`Map.cpp`, `HibernateIfAble`), so far placements never run it. `hostile_turn` failed twice (`NumCreature([ENEMY],18)`), reverted.

**Done:** `instances.expand_text` drops a `ChangeEnemyAlly` that repeats the last one on its object in the same action list with only comments, `SetGlobal` and `ChangeEnemyAlly` on other objects between (all instant; none changes that object's EA), with its copies: the translator unrolls DS loops that set the same allegiance again. Exact; DS1 has no such repeats, so its output is unchanged. DS2 Stage A now adds 639,932 lines (was 967,169; ~69,000 original lines dropped too), `DS465.baf` 5.8 MB (was 8.5), `work/ds2/src` baf 97 MB. DS1 still adds 146,451 and has no repeated `ChangeEnemyAlly` to drop, so its sources are main's; `harness.py --all` with the per-placement trial passed 123/124 (only `hostile_turn`), and `hostile_turn` passes on the final build. Also fixed: DS2 Stage A died in `translate_game` (`ab.pc_figures()` read DS2's OJFF 300-313, `KeyError: 0`); it now skips that for DS2, which `build_ds2.extract` already writes from DS1's figures.

**Left:** the Attack copies, [instance-hunt-copies](/tasks/instance-hunt-copies.md).
