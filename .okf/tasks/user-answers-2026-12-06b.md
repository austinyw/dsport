---
type: task
title: 'User answers 2026-12-06 (b): default party pick, Wall of Fog, drop the BG:EE reverb PR, area-spell AI, upstream scope'
description: 'Record the user''s answers to the decisions left after the triage, and the new rule that upstream work is limited to what the port needs or what is critical.'
status: draft
task_state: done
priority: 3
size: XS
depends_on: []
touches: [.okf/tasks/, .okf/reference/gemrb-upstream-mrs.md, .okf/reference/gemrb-upstream-checklist.md]
tags: [process]
verify_none: 'board and docs only: no build input, scenario or run tool'
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-06T23:30:00Z
---

# User answers 2026-12-06 (b)

## Answers (user, 2026-12-06)
1. [ds1-default-party-new-game-pick](/tasks/ds1-default-party-new-game-pick.md): **a**, open the picker on party 6; list order and numbers stay. Task `open`.
2. [ds2-wall-of-fog](/tasks/ds2-wall-of-fog.md): **a**, approximate (invisible inside the wall), no engine change. Task `open`.
3. BG:EE reverb table: "drop the PR, i think. I only want to fix things related to this port, not random other things I find, unless they're critical." [upstream-mapreverb-bgee-table](/tasks/upstream-mapreverb-bgee-table.md), its `-submit` and [upstream-mapreverb-bgee-totsc-rows](/tasks/upstream-mapreverb-bgee-totsc-rows.md) `rejected`. The scope rule is in [GemRB upstream MR conventions](/reference/gemrb-upstream-mrs.md) "Who does what" and in the [upstream checklist](/reference/gemrb-upstream-checklist.md).
4. [creature-spell-area-score](/tasks/creature-spell-area-score.md): yes (minimum GemRB = first release with #2616) and yes (presence rule, not HP score). Task `open`, blocked until [ship-merged-upstream-fixes-1206](/tasks/ship-merged-upstream-fixes-1206.md) is done.
5. [ds1-thrikreen-pc-natural-attacks](/tasks/ds1-thrikreen-pc-natural-attacks.md): the per-race fist replacement is agreed.

## Not changed
Other live upstream tasks were not re-judged against the new scope here; the user is asked which of them to drop.
