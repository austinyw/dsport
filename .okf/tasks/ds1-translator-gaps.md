---
type: task
title: 'DS1 translator gaps: triage the groups no gap-* task covers'
description: 'Group the DS1 todo reasons outside the eight groups that have tasks (region tail, the 470 script-dialog-only sites, the 23 CNF dialog blocks), file one task per gap worth fixing with its site count and an example, and fix the cheap ones.'
status: draft
task_state: done
priority: 4
size: M
depends_on: []
touches: [.okf/tasks, .okf/translation/gpl-script-translation.md, tools/translate/bafbuild.py]
verify: [area_object_sight, arena_opening]
tags: [translation, ds1, todo-gap, audit]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-04T09:00:00Z
---

# DS1 translator gaps: triage the rest

**Opened (user request, 2026-12-04):** "is there an existing task to look at the // TODO comments and bunch them by group, and then make tasks for them?" There was one for DS2 ([ds2-translator-gaps](/tasks/ds2-translator-gaps.md)), none for DS1 beyond the top groups.

## Context
- The `// TODO` comments in the generated `.baf` / `.d` are the same sites as the todo reports (947 of 948 commented DS1 sites are in them), plus 23 dialog blocks with no GPL site: `// TODO path condition not expressible: condition too big for CNF; block left out`.
- Counted by `tools/todo_summary.py ds1 --main` (both report files since 2026-12-04): **1,910 sites** at adf7398, of which 470 are only in `todo_script_dialogs.txt` (dialogs started by scripts). The gap-* tasks quote region-only counts (taken before the script-dialog file was counted); their groups are larger now (e.g. comparison 433, assignment 313).
- Covered by tasks: [gap-cond-lflag-or-chain](/tasks/gap-cond-lflag-or-chain.md), [gap-assign-search-and-copies](/tasks/gap-assign-search-and-copies.md), [gap-cond-engine-lnum](/tasks/gap-cond-engine-lnum.md), [gap-cond-get-los](/tasks/gap-cond-get-los.md), [gap-cond-object-identity](/tasks/gap-cond-object-identity.md), [gap-talk-trigger-unplaced](/tasks/gap-talk-trigger-unplaced.md), [gap-fight-speaker-only](/tasks/gap-fight-speaker-only.md), RANGE: [range-creature-door](/tasks/range-creature-door.md), [range-gname6-actor-handlers](/tasks/range-gname6-actor-handlers.md), [range-copy-walk-distance](/tasks/range-copy-walk-distance.md).
- Not covered (2026-12-04): about 50 smaller region groups (e.g. FIGHT with no creature speaker 58, BITSNOOP conditions 53, CLONE at a computed cell 51, gnum engine-computed 44, GIVE of a computed item/count, TELEPORT from storage, PRINT_NUMBER / PHYS_DAMAGE / SETRECORD with no mapping, TOGGLE_STATE, GOXY / NOORDERS / SET_ALLEGIANCE / HUNT / TRANSFORM of a computed object), the script-dialog-only sites, and the 23 CNF blocks.

## Approach
1. `tools/todo_summary.py ds1 --main --top 80`: the full group list; for each group not covered above, the variants and one example site (`<where> <file>@<addr>`), as in the gap-* tasks.
2. Merge groups that one mechanism would fix (e.g. every "X of a computed object"), and check the script-dialog-only sites for groups of their own.
3. The 23 CNF blocks: find what makes those conditions too big (one or two dialogs?) and whether a different normal form or splitting the block fixes them.
4. File one `gap-*` task per mechanism worth fixing, with its site count, priority by sites removed per effort; mark groups not worth fixing (no DS1 effect, or engine-side) in the concept with the reason.
5. Fix the cheap ones in this task only if each is a few lines (record before/after counts per AGENTS.md); the rest go to their tasks.

## Result (2026-12-04)
- Every group of 10+ sites now has a task or a covered parent; the list with counts and task links is in [GPL script translation](/translation/gpl-script-translation.md), "DS1 triage". 18 new tasks: gap-cond-event-registers (~140), gap-give-computed (70), gap-clone-computed-cell (68), gap-cond-engine-gnum (72), gap-computed-object-actions (55), gap-cond-bitsnoop (53), gap-trigger-computed-handler (47), gap-cond-get-status (44), gap-cond-register-is-object (39), gap-damage (37), gap-cond-pc-fields (33), gap-teleport-storage-return (28), gap-area-object-triggers (28), gap-clear-los-computed (26), gap-print-number (23), gap-toggle-state-rest (15), gap-money-computed (14), gap-setrecord-rest (10). Notes added to the parents gap-fight-speaker-only (FIGHT with no speaker, 58), gap-cond-lflag-or-chain (gflag chains, 42) and gap-assign-search-and-copies (lflag engine values, 22).
- The 470 script-dialog-only sites have no group of their own; they sit in the same groups.
- The 23 "too big for CNF" comments were area-script blocks (not dialogs): merged paths whose OR of conditions passed `MAX_CLAUSES`. Fixed in `bafbuild.blocks_baf`: split back into one block per path. 19 come back (58 blocks in 6 area scripts); 4 reset-only ones stay out on purpose (pitfalls.md, no-op blocks starve the script). The todo site count does not change (1,910): these comments were never counted as sites. DS2 shares the code: 29 area scripts had such comments, 5 keep a reset-only one.
- Suites: DS1 `harness.py --all` 131/131; DS2 `--all --ds2` fails ds2_allegiance, ds2_death_give, ds2_intr_speech, ds2_journal_end, the same four as main's baseline (`build/baseline-ds2.txt`, 2026-12-04 14:43).

## Done when
Every group of 10+ sites has a task, a covered parent, or a recorded "not worth it"; the CNF blocks are explained; the list with counts is in `.okf/translation/gpl-script-translation.md`.
