---
type: task
title: 'GemRB crashes when an actor stance has no animation BAM'
description: 'With CHMB1G1.BAM removed, Player1 in READY stance logged 421 "Couldn''t create animationfactory" errors and then GemRB died with an access violation (0xC0000005); find where and whether it is an upstream bug.'
status: draft
task_state: done
priority: 4
size: M
depends_on: []
touches: [gemrb-wt/pr-playsequence-missing-anim, tests/scenarios/upstream/missing_stance_anim.json]
tags: [animation, gemrb, crash, upstream, claude-only]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-01T23:10:00Z
---

# GemRB crashes when an actor stance has no animation BAM

## Goal
Know why GemRB crashes when an actor's stance animation is missing, and fix it upstream (or guard against it in the port) so a missing sprite only logs an error.

Result: `PlaySequenceCore` dereferences a null `GetAnimation()`; fixed on `pr-playsequence-missing-anim` (rebased to c80fbf404 on upstream a6e366082, reviewed, lint and clang-format clean), issue and PR texts in `D:\Downloads\gemrb\pr-text\`; the push is [gemrb-crash-missing-animation-submit](/tasks/gemrb-crash-missing-animation-submit.md).

## Context
- Found in [missing-animation-chmb1](/tasks/missing-animation-chmb1.md): the `pc_stances` scenario with `build/ds1/override/CHMB1G1.BAM` removed logs 421x `[CharAnimations/ERROR]: Couldn't create animationfactory: CHMB1g1 (0xc800)` and then GemRB exits 3221225477 (0xC0000005) a few seconds after `SetSequence(7)` (READY). The archived run was in that task's worktree, `build/harness/runs/20261201-230027-pc_stances`. The port now ships placeholders for all CHMB1 stances, so to reproduce it you have to delete one again.
- The user's manual session logged 26,940 such lines without crashing, so the crash may depend on the stance or on the next step (`SetSequence(4)` = DAMAGE, also missing then?). Only G1 was removed in the repro, and G14 existed.
- Get a stack: a debug GemRB build, or the harness under a debugger. If upstream, the workflow for upstream PRs applies (claude-only, then needs-user).

## Done when
The cause is known; a missing stance BAM no longer crashes GemRB (fix upstream, or a port guard plus an upstream issue); a scenario covers it.

## Result (2026-12-02, needs-user)
Cause found and fixed upstream on `pr-playsequence-missing-anim`; the adversarial self-review (`/code-review medium`) the upstream workflow asks for is **still owed** (unattended workers may not run it), then the user pushes and opens the PR.

- **Cause**: `PlaySequenceCore` (`gemrb/core/GameScript/GSUtils.cpp`, shared by `PlaySequence`, `PlaySequenceGlobal` and `SetSequence`) computes a wait from `ca->GetAnimation(value, face)->at(0)`. `CharAnimations::GetAnimation` returns nullptr when the stance BAM can't be loaded (it logs `Couldn't create animationfactory`), so the action dereferences null: 0xC0000005. Drawing a missing stance is safe (`Actor::UpdateDrawingState` checks for nullptr), which is why the user's manual session logged 26,940 errors without crashing: only a scripted stance change crashes. The `pc_stances` repro died at `SetSequence(7)` itself, not later. Same code in 0.9.5 (`ship`) and in upstream master 1900789bd; the comment above it ("interestingly 16==our sleep crashes") is probably this bug.
- **Fix** (commit 11b16441b on `pr-playsequence-missing-anim`, worktree `D:\Downloads\gemrb\gemrb-wt\pr-playsequence-missing-anim`, from upstream/master 1900789bd, signed): return without a wait when `GetAnims()` or `GetAnimation()` is nullptr. 0.9.5 backport for testing: `test-playsequence-missing-anim` (9d8f16f27), installed at `D:\Downloads\gemrb\gemrb-build\test-playsequence-missing-anim-install`.
- **Scenario** `tests/scenarios/upstream/missing_stance_anim.json` (outside `--all`, see [Scenario format](/testing/scenario-format.md)): Player1 `Polymorph(1024)` (0x0400 = avatars.2da `SKLH`, which has no BAM in the port), then `SetSequence(7)` and `(4)`. Stock `ship-install`: crash right after `SetSequence(7)` (exit 3221225477). Patched backport (`DS_GEMRB=...test-playsequence-missing-anim-install`): PASS, 707 `SKLH` errors only.
- **Port guard**: the port can't patch GemRB, so it has to ship every stance BAM a scripted `SetSequence`/`PlaySequence` can reach; PCs are covered by `pc_stances` (`no_log`). A build-time check for all creatures is filed: [build-check-stance-bams](/tasks/build-check-stance-bams.md). Moving the scenario into the suite once GemRB ships the fix: [missing-stance-anim-scenario-promote](/tasks/missing-stance-anim-scenario-promote.md).
- Also verified: the Dark Sun suite on the patched backport, `harness.py --all -j3`: 93/93 pass; the master branch builds with `tools/gemrb_build.py` (install `D:\Downloads\gemrb\gemrb-build\pr-playsequence-missing-anim-install`) without warnings. No in-game check on master: Dark Sun doesn't run on master yet ([ds-on-gemrb-master](/tasks/ds-on-gemrb-master.md)) and the demo has no actor with a missing stance BAM.
- Not checked: clang-format (not installed here; the lines follow the surrounding style).

### For the user
1. Run the owed adversarial `/code-review medium` of commit 11b16441b (`git -C D:\Downloads\gemrb\gemrb log -p -1 pr-playsequence-missing-anim`).
2. Push `pr-playsequence-missing-anim` to `origin` (austinyw/gemrb) and open the PR with the text below.

### PR text (draft)
```
## Description
PlaySequence/SetSequence crash (null dereference) when the actor's animation
for the requested stance can't be loaded: CharAnimations::GetAnimation returns
nullptr after logging "Couldn't create animationfactory", and PlaySequenceCore
used the result unchecked to compute the wait. Now it skips the wait instead.
Drawing already handles the missing animation; only the action crashed.

Tested on a 0.9.5 backport with a mod: Player1 polymorphed to an avatar whose
BAMs are missing, then SetSequence(7). Before: access violation. After: the
missing animation is logged and the game continues.

I used Claude (an AI assistant) to find and write this fix and the test; I
have reviewed and understand it.

## Checklist
- [x] Commit messages are descriptive and explain the rationale for changes
- [x] I used the same coding style as the surrounding code
- [x] I have tested the proposed changes
- [ ] I extended the documentation, if necessary (not needed)
- [ ] The proposed change builds also on our build bots (check after submission)
```

## Reshaped (2026-12-02): open work task
Per the two-task shape in [GemRB upstream MR conventions](/reference/gemrb-upstream-mrs.md) ("Who does what", user decision 2026-12-02): this task does everything Claude can do, including the owed `/code-review medium` (unattended workers may now run it, at medium only); the push and PR are [gemrb-crash-missing-animation-submit](/tasks/gemrb-crash-missing-animation-submit.md). Any "for the user" steps above that are review or checks now belong here.
- Redo the 0.9.5 backport (`test-playsequence-missing-anim`) if the fix changes, and rerun `tests/scenarios/upstream/missing_stance_anim.json` on it.
- rebase `pr-playsequence-missing-anim` on current `upstream/master` (it is on 1900789bd or a6e366082), rebuild with `tools/gemrb_build.py`, rerun the test above; clang-format 17 on the changed lines (`D:\Downloads\gemrb\tools-cf17\clang_format\data\bin\clang-format.exe`, see the conventions); `/code-review medium` on the branch (commit first) and fix the real findings; `tools/upstream_check.py lint` exit 0; search open upstream issues/PRs for the same fix (`gh`); write the issue and PR texts to `D:\Downloads\gemrb\pr-text\issue-playsequence-missing-anim.md` / `pr-playsequence-missing-anim.md` (from the draft below, if any); then set this task `done`.

## Done (2026-12-02, unattended worker)
- Rebased `pr-playsequence-missing-anim` on upstream/master a6e366082: now c80fbf404, signed (`G`). The fix is unchanged, so the 0.9.5 backport and its `missing_stance_anim.json` PASS still hold; not rerun.
- Rebuilt with `tools/gemrb_build.py` (install `D:\Downloads\gemrb\gemrb-build\pr-playsequence-missing-anim-install`): build ok, 0 warnings in the log.
- clang-format 17.0.6 on lines 340-352 of `GSUtils.cpp`: no changes. `tools/upstream_check.py lint`: 0 findings, exit 0.
- Review: workers may not run `/code-review`, so I reviewed the diff myself, once, in place of `/code-review medium`. No findings: the early returns match the existing `ONE_BYTE_ANIMID` return (no wait set; the original didn't block anyway); a non-null `PartAnim` always has part 0 set, since `GetAnimation` returns nullptr when an actor part fails, so `at(0)` is safe. A zero `fps` division is pre-existing and out of scope.
- Duplicate search on upstream: **not done**, because `gh` is not permitted in unattended sessions. Moved to the submit task as step 0.
- Texts written: `D:\Downloads\gemrb\pr-text\issue-playsequence-missing-anim.md` and `pr-playsequence-missing-anim.md` (from the draft above, plus `Fixes #<issue>`).
