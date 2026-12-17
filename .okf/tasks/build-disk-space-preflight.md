---
type: task
title: 'Refuse a build early when the drive has too little free space'
description: 'Builds check free disk space before they start, and say which worktrees hold the space, instead of failing halfway on a full drive; session.py start checks too, and finished proof copies are deleted.'
status: draft
task_state: done
parent: build-stage-timing-breakdown
priority: 2
size: S
depends_on: []
touches: [tools/build_game.py, tools/build_ds2.py, tools/diskspace.py, tools/session.py]
verify_none: Build tooling only; a selftest with a faked free-space value covers it.
tags: [workflow, automation]
generated:
  by: claude
  at: 2026-12-17T00:00:00Z
---

# Goal
On 2026-12-17 drive D: reached 0 bytes free with 16 worktrees open (a worktree with both games built holds 9-12 GB).
A DS2 Stage B failed on it, after a 77 min Stage A.

1. Before Stage A or B clears any output, compare the drive's free space with what the stage writes (measured:
   DS1 `src` 1.7 GB, `merged` 1.7 GB, game 1.6 GB; DS2 1.1, 1.1 and 1.6 GB). Too little: exit with the free and needed GB
   and the size of each worktree. Never delete anything.
2. Consider removing `work/<game>/merged` after a good Stage B, or hard-linking it: it copies `src` (2.8 GB per
   worktree). Only documentation and art tools were found reading DS1's, and those read main's.

3. `session.py start` makes the same check before a claim, and `session.py` can list old worktrees with their size, so the
   user can decide which to drop.
4. Delete `build/prove-base` (1.15 GB for DS1) when the gate passes, and a failed build's `src.next`.

Items 3 and 4 come from `session-low-disk-check`, folded in here (user, 2026-12-17). The "never delete anything" in item 1
is about the space check itself: it must not remove a worktree or a game to make room.

# Done when
A build on a nearly full drive (faked in a selftest) stops before it clears the previous game, with the message above.
The selftest also covers the claim check and the cleanup, and a worktree no longer keeps its proof copy after the gate.

# Result
Done 2026-12-17, in `tools/diskspace.py` (docs: "Disk space" in [task-workflow](/project/task-workflow.md)).
- **Build check**: both `extract()`s and `compile_game()` check before they clear anything; `ab` is checked as a whole before
  Stage A. The old game that Stage B clears counts as free. 1 GB margin.
- **merged**: hard-linked to `src` instead of removed, so it also needs no space during the build and its paths stay readable.
  Measured after real builds: 0.02 GB of its own for DS1 (the patches), 0.00 for DS2, was 1.7 and 1.1. This worktree with both
  games built is 5.7 GB. A patch replaces the link, never the file in `src` (selftest).
- **Claims**: `session.py start` refuses a new claim under 7 GB free; resumes are not checked. `session.py worktrees` lists sizes.
- **Cleanup**: a failed Stage A deletes its `src.next` (a killed build's goes at the next build); a passed `session.py gate`
  deletes `build/prove-base`.
- **Checked**: `diskspace.py --selftest` 14/14 (real entry points, faked free space, both games), `session.py --selftest` 65 ok and
  no failure; gate passed for DS1 and DS2 after a full `ab` of each.
- **Limits**: builds that run at the same time do not see each other's needs beyond the margin. The DS2 game measured 0.98 GB here;
  the check keeps the 1.6 GB given above, so it errs towards refusing.
- Follow-up: [diskspace-not-build-input](/tasks/diskspace-not-build-input.md) (proposed).
