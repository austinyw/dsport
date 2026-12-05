---
type: task
title: 'Upstream #2608 review: log and return nullptr for a too high trigger ID, as lynx asks'
description: 'lynx (2026-12-04) disagrees with keeping a trigger whose ID is 300 or more: error out early with a message and keep returning nullptr. That used to crash further on (null response set), which #2620 now handles; rework #2608 on top of it and answer both questions.'
status: draft
task_state: done
priority: 2
size: S
depends_on: []
touches: [.okf/reference/gemrb-reference.md]
tags: [gemrb, upstream, claude-only]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-05T01:30:00Z
---

# Upstream #2608 review round 1

PR https://github.com/gemrb/gemrb/pull/2608 (issue #2607), branch `pr-bcs-trigger-id-bounds` (`D:\Downloads\gemrb\gemrb-wt\pr-bcs-trigger-id-bounds`), work task [upstream-bcs-trigger-id-bounds](/tasks/upstream-bcs-trigger-id-bounds.md). Conventions: [GemRB upstream MR conventions](/reference/gemrb-upstream-mrs.md) (review rounds, perfect commits, PR texts ask no questions, SonarCloud, stale base).

## The review (lynx, 2026-12-04 09:06, unanswered as of 2026-12-05 01:30)
> Is the other nullptr return not problematic in the same way?
>
> But I disagree that keeping the trigger is a good choice, so that question is moot. We should error out early and not maintain bad state (wait for EvaluateTrigger). It's better to add a message here and keep returning null, the script will be broken either way.

## Context
- The PR keeps a trigger with ID >= `MAX_TRIGGERS` (300) and lets `Trigger::Evaluate` report it, because the planned fix (bounds check above the `triggerflags` read, then `return nullptr`) still crashed: `ReadCondition` ended the condition early, `ReadResponseSet` then saw `CO`/`TR` instead of `RS`, returned nullptr, and `GameScript` dereferenced the null response set.
- That crash is what [upstream-bcs-null-response-set](/tasks/upstream-bcs-null-response-set.md) fixes: PR https://github.com/gemrb/gemrb/pull/2620 (open, gate passed), `CacheScript` stops at a block without a condition or response set and logs it. So lynx's version is safe **with #2620**, and stops the script there, which matches "the script will be broken either way".
- "The other nullptr return": `ReadTrigger` already returns nullptr when the `TR` line is missing; it ends the condition the same way, so it hit the same crash before #2620. Check, and say so in the reply.

## Approach
1. Rework the commit on current upstream/master (rebase first: `upstream_check.py lint` flags a stale base): bounds check before the `triggerflags` read, an error message naming the script/ID, `return nullptr`. Keep it one commit (amend); the commit message and PR text describe the new behaviour.
2. State the dependency: either stack the branch on `pr-bcs-null-response-set` and say "depends on #2620" in the PR text, or (if lynx merges #2620 first) rebase onto master. Without #2620 this version crashes; test both ways with `tools/gemrb_bcs_trigger_id_test.py` (STL hardening build, see the work task): without #2620 crash, with it the error logs and the game runs on.
3. `/code-review medium` on the branch, clang-format 17, lint exit 0.
4. Draft the reply to lynx in `D:\Downloads\gemrb\pr-text\reply-bcs-trigger-id-bounds-1.md`: agree, what changed, the answer to "the other nullptr return" (yes, same crash, fixed by #2620), no questions. Update the PR description text too.
5. Then a short `-submit` step for the user: force-push (lease on `3ac1e77d3`), post the reply, edit the PR description; afterwards `upstream_check.py sonar 2608`.

## Progress (2026-12-05)
- **Branch** `pr-bcs-trigger-id-bounds` reset to upstream/master `722720dd5` (not stacked: the PR text says "Depends on #2620", so the PR shows one commit) with one signed commit `de9bf475f` "ReadTrigger: reject a too high trigger ID before reading its flags": the `triggerflags` lookup moved below the existing `>= MAX_TRIGGERS` check, which now logs `Log(ERROR, "GameScript", "Invalid script trigger ID {}!", ...)` before `return nullptr`; the whole record (object line, closing `TR`) is still read first. clang-format 17 clean, `upstream_check.py lint` 0 findings.
- **Review** (`/code-review medium`): first version (`c74b68b5c`) returned right after masking, leaving the stream mid-record; reordered as above (same test results). Not changed, pre-existing: `GameScript::Update` / `EvaluateAllBlocks(false)` dereference a null response set (#2620 stops such blocks from being cached, so they never get there); one bad trigger drops the rest of the script (lynx: "the script will be broken either way").
- **Tests** (`tools/gemrb_bcs_trigger_id_test.py`, install built with `CL=/D_MSVC_STL_HARDENING=1`, set from **PowerShell**: Git Bash rewrites `/D...` into a path and the build fails with C1083 "Cannot open source file: 'C:/Program'"):
  - alone: logs "Invalid script trigger ID 16000!", then 0xc0000005 (null response set).
  - with #2620 cherry-picked on a detached HEAD (then dropped): alive after 15 s, both errors logged once at load, the control block's DayNight fired.
  - The `pr-bcs-trigger-id-bounds-install` build now holds the with-#2620 test build.
- **Texts** in `D:\Downloads\gemrb\pr-text\`: `pr-bcs-trigger-id-bounds-2.body.md` (new description, new title = commit subject), `reply-bcs-trigger-id-bounds-1.md` (agrees; answers "the other nullptr return": yes, same crash, #2620 handles it). No questions. Script `submit-2608-round1.ps1`.
- Push and reply: [upstream-bcs-trigger-id-bounds-review-submit](/tasks/upstream-bcs-trigger-id-bounds-review-submit.md).

## Done when
The reworked signed commit is ready on `pr-bcs-trigger-id-bounds`, tested with and without #2620, the reply and new PR text are drafted, and the push/reply is filed as a needs-user `-submit` task.
