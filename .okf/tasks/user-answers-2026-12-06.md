---
type: task
title: 'User triage 2026-12-06: promote 43 proposed tasks, reject 4'
description: 'Record the user''s answer on the 47 proposed follow-ups: all promoted except upstream-library-mode-hooks, the two Win32 VFS nits and the duplicate ship-next-trigger-object.'
status: draft
task_state: done
priority: 3
size: XS
depends_on: []
touches: [.okf/tasks/]
tags: [process]
verify_none: 'board only: task states and links, no build input, scenario or run tool'
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-06T23:00:00Z
---

# User triage 2026-12-06: promote 43 proposed tasks, reject 4

## Answer (user, 2026-12-06)
"yes to all except" `upstream-library-mode-hooks`, `upstream-win32-dir-findclose-invalid`, `upstream-win32-opendir-utf8-length`, `ship-next-trigger-object`.

## Result
- `okf_tasks.py --promote` on the other 43 (proposed -> open), `--reject` on the four.
- Two promoted tasks need an answer before work can start, so they are `needs-user`: [ds1-default-party-new-game-pick](/tasks/ds1-default-party-new-game-pick.md) (where DS1's default party goes in the picker) and [ds2-wall-of-fog](/tasks/ds2-wall-of-fog.md) (engine feature or approximation).
- [upstream-mapreverb-bgee-totsc-rows](/tasks/upstream-mapreverb-bgee-totsc-rows.md) now `depends_on` [upstream-mapreverb-bgee-table](/tasks/upstream-mapreverb-bgee-table.md), whose option 1/2/3 choice is still the user's; it is only needed for option 2.
- `ship-next-trigger-object` was a duplicate of [ship-merged-upstream-fixes-1206](/tasks/ship-merged-upstream-fixes-1206.md): [creature-spell-area-score](/tasks/creature-spell-area-score.md) now depends on that task, and its open question 1 says so.
- `ds1-thrikreen-pc-natural-attacks` and `ds2-fire-shield-return` stay `open`: each task names a default (a per-race fist replacement item; opcode 232 with a damage spell, DS1's halving kept), which the worker applies unless the user says otherwise.
