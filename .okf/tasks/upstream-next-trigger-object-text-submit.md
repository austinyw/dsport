---
type: task
title: 'Push and open the PR: Upstream PR: NextTriggerObject in text-compiled triggers (dialogs, EvaluateString)'
description: 'The user pushes pr-next-trigger-object-text and opens the issue and PR prepared by upstream-next-trigger-object-text; a short session records the links.'
status: draft
task_state: done
priority: 3
size: XS
depends_on: [/tasks/upstream-next-trigger-object-text.md, /tasks/upstream-next-trigger-object-submit.md]
touches: [.okf/reference/gemrb-reference.md]
tags: [gemrb, upstream, claude-only]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-02T23:59:00Z
---

# Push and open the PR: Upstream PR: NextTriggerObject in text-compiled triggers (dialogs, EvaluateString)

Second half of the two-task shape ([GemRB upstream MR conventions](/reference/gemrb-upstream-mrs.md), "Who does what"): [upstream-next-trigger-object-text](/tasks/upstream-next-trigger-object-text.md) prepares the commit and texts.

## Result (2026-12-06)
Submitted by the user: issue https://github.com/gemrb/gemrb/issues/2642, PR https://github.com/gemrb/gemrb/pull/2643, **open** (mergeable, SonarCloud gate passed, no review yet). PR head `0152f25cf` = local `pr-next-trigger-object-text`; the issue ends with `A fix is ready: PR #2643.` Recorded in [GemRB reference](/reference/gemrb-reference.md) ([upstream-pr-sync-1206](/tasks/upstream-pr-sync-1206.md)). Review rounds, if any, are handled inline, not as tasks.

## Goal
The PR for `pr-next-trigger-object-text` is open on github.com/gemrb/gemrb, with its issue, and both links are recorded.

## Steps
0. **Stacked:** `pr-next-trigger-object-text` (`4283f9a7e`, 2026-12-05) sits on rebased copies of #2616's commits (`99b07a4b6` + `0736b27b6`) on upstream/master `e4bb74900`. After #2616 merges (with its round-1 outcome), rebase the text commit onto upstream/master, rebuild (`tools/gemrb_build.py`) and rerun `tools/gemrb_nto_bgee_test.py <install> after`: the shipped DORNJ state 10 must still open (Detect with Sender KRYLL, DN51). The pre-master rebase is kept as `pr-next-trigger-object-text-pre-master` (`1233c12ae`, on #2616 head 93a1d54c8).
1. Push `pr-next-trigger-object-text` to `origin` (austinyw/gemrb); open the issue from `D:\Downloads\gemrb\pr-text\issue-next-trigger-object-text.md`, then the PR from `pr-next-trigger-object-text.md` with `Fixes #<issue>`.
2. A short session checks both against the drafts and the pushed commits, records the links in [GemRB reference](/reference/gemrb-reference.md) and sets this task `done`.

## Status (2026-12-04)
The base PR is open: `pr-next-trigger-object` is PR https://github.com/gemrb/gemrb/pull/2616 (issue #2615). User decision: this stacked branch stays local until #2616 is merged; then rebase onto upstream/master and submit.

Reopened (user, 2026-12-05): waits for [upstream-next-trigger-object-text](/tasks/upstream-next-trigger-object-text.md) to be verified for real again before the push. Verified 2026-12-05 on BG:EE's shipped DORNJ (see that task).

Checked 2026-12-05 (unattended worker): #2616 is still open and unmerged (head `93a1d54c8`), and no PR exists for `austinyw:pr-next-trigger-object-text`. Nothing to do until #2616 merges; then step 0 (rebase, rebuild, retest DORNJ) and the user's push. Back to `needs-user`.

## Step 0 done (2026-12-06)
- #2616 merged as `58065096d`; `git range-diff` shows its two commits identical to the local copies `99b07a4b6`/`0736b27b6`, so the rebase dropped them.
- `git rebase --onto upstream/master 0736b27b6`: `pr-next-trigger-object-text` is now one commit `0152f25cf` (`%G?` = `G`) on upstream/master `7ebfa5f18`; range-diff vs `4283f9a7e`: identical. Old tip kept as `pr-next-trigger-object-text-pre-rebase`.
- `tools/gemrb_build.py` ok; `tools/gemrb_nto_bgee_test.py ...\pr-next-trigger-object-text-install after-0152f25cf`: `detect(o:object*) (Sender: KRYLL / Kryll)`, GUIW10 opens, DN51 plays (DORNJ state 10), same as the earlier after-runs.
- Before, on upstream/master `7ebfa5f18` itself (built in the `pr-next-trigger-object` worktree, now detached there): `Unhandled trigger code: 0xe0 nexttriggerobject(o:object*)`, `Could not find a proper state`; no dialog.
- `upstream_check.py lint`: 0 findings. PR text: stale "stacked on #2616" base line replaced, "Before" now names master `7ebfa5f18`.
- Ready for step 1 (the user's push).
