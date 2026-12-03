---
type: task
title: 'DS2 build: the translator over the DS2 GPL'
description: 'Run translate.driver and bafbuild over the DS2 GPLDATA in build_ds2.py: dialogs (.d), area and object scripts (.baf), strings.tra, exits, journal and stores into work/ds2/src.'
status: draft
task_state: done
priority: 3
size: L
depends_on: [/tasks/ds2-build-actors-items.md]
touches: [tools/build_ds2.py, tools/build_game.py, tools/translate/driver.py, tools/translate/bafbuild.py, tools/exits.py]
tags: [ds2]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-03T00:00:00Z
---

# DS2 build: the translator over the DS2 GPL

**Opened (agent, 2026-12-03):** split from [ds2-build-stage-a](/tasks/ds2-build-stage-a.md). `tools/build_ds2.py` writes the DS2 area sources into `work/ds2/src`. The translator needs the actor placements, so this waits on [ds2-build-actors-items](/tasks/ds2-build-actors-items.md).

## Do
- Follow build_game.extract from "exits" to "hidden cell doors": `driver` over `g.gpldata`, `bafbuild.translate_inits`, talk dialogs, USEWITH, name-wide actions, cell doors. Factor the shared steps out of build_game.extract rather than copying them. DS1 output must stay identical.
- The DS2 GPL disassembly is done ([ds2-gpl-disassembly](/tasks/ds2-gpl-disassembly.md)), and earlier tasks already ran the translator on DS2 scripts ([ds2-script-translation-stall](/tasks/ds2-script-translation-stall.md), [ds2-loop-dialogs-too-deep](/tasks/ds2-loop-dialogs-too-deep.md)). Read their notes first.
- File a task for each translator gap, with its GPL offset.
- Sounds: the DS2 build writes DS2's BVOC as `D2S<nnn>.WAV` (`music.sound_effects`, ds2-ui-art-rules), but `translate/actions.py` plays `D1S<nnn>`: pass the prefix with the `audio` context (DS2's sound ids from `sound_effects`' return).

## Done when
`build_ds2.py` writes DS2 dialogs and scripts that Stage B compiles without errors (baf.compile_dir raises on any bad .baf).

## Done (agent, 2026-12-03)
- `build_game.translate_game` holds the shared Stage A steps from exits to hidden cell doors; `build_game.extract` and `build_ds2.extract` both call it. Parameters for what differs: `records` (DS2_RECORDS: items and minds in `driver.Ctx`), `item_types` (`items.base_types`), `sound_prefix` (`D2S`: `driver.Ctx.sound_prefix`, used by `actions.py`'s SOUND), `pic_prefix` (`D2P` portraits for speakers and narrators), `journal_entries` (DS2: none, [ds2-journal](/tasks/ds2-journal.md)). DS2 has no music sections yet (`(sounds, {}, {})`). DS1 Stage A output is byte-identical to main's (`diff -rq` of `work/ds1/src`).
- Fixes the DS2 GPL needed: USEWITH roots whose OR of handlers is too big for one CNF get one root state per handler (`write_usewith_dialogs`); `_wrap_owner_actions` is one regex scan (it was quadratic and stalled for 20+ min on DS2's 10-17 MB dialogs; same output on all 1289 DS1 dialogs); placed effects with no OJFF are skipped and reported; `action.ids` gets `408 PlaySoundNotRanged(S:Sound*)` (the TRANSITION_LINE lines).
- Result: `build_ds2.py ab` writes 19 areas, 172 talk + 1071 script dialogs, 865 scripts, 11 stores, 146 cell doors; Stage B compiles 1317 dialogs and 865 scripts with no error. Stage A takes ~45 min.
- Gaps filed: [ds2-translator-gaps](/tasks/ds2-translator-gaps.md) (16,623 TODO lines, grouped, with GPL offsets), [ds2-request-codes](/tasks/ds2-request-codes.md), [ds2-teleport-regions](/tasks/ds2-teleport-regions.md) (14 exits only), [ds2-missing-ojff](/tasks/ds2-missing-ojff.md), [ds2-instance-expansion-size](/tasks/ds2-instance-expansion-size.md) (967,169 name-wide lines).
