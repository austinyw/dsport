---
type: task
title: 'Upstream PR: NextTriggerObject in text-compiled triggers (dialogs, EvaluateString)'
description: 'GemRB handles NextTriggerObject only in ReadCondition (compiled BCS); triggers compiled from text (DLG state triggers, GemRB.EvaluateString) look it up as a trigger with no function, which logs "Unhandled trigger" and is false, so a dialog condition using it always fails.'
status: draft
task_state: open
priority: 3
size: S
depends_on: [/tasks/upstream-next-trigger-object.md]
touches: [gemrb-wt/pr-next-trigger-object-text]
tags: [gemrb, upstream, scripts, claude-only]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-01T12:00:00Z
---

# Upstream PR: NextTriggerObject in text-compiled triggers

**Upstream workflow (user decision, 2026-12-01):** do the change, test it, and commit it on `pr-<slug>` ready to push to `origin` (`austinyw/gemrb`), with the adversarial self-review in [GemRB upstream MR conventions](/reference/gemrb-upstream-mrs.md) ("Perfect commits"). Then set `needs-user`.

## Goal
`NextTriggerObject(O)` in a dialog state/transition trigger or in `EvaluateString` sets the Sender of the next trigger, as it does in BCS after [upstream-next-trigger-object](/tasks/upstream-next-trigger-object.md).

**Result (2026-12-03):** done. `pr-next-trigger-object-text` is one signed commit `4db9627b3` on `pr-next-trigger-object` 662f59446, demo-tested, clang-format and lint clean, `/code-review medium` run (one real finding fixed); issue and PR texts in `D:\Downloads\gemrb\pr-text\`. Push and PR: [upstream-next-trigger-object-text-submit](/tasks/upstream-next-trigger-object-text-submit.md).

## Context
- Found while doing upstream-next-trigger-object (2026-12-01). That fix adds `Trigger::senderObject`, set in `ParseBCS.cpp` `ReadCondition`. Text triggers go through `ParseText.cpp` (`GenerateTrigger`, and whatever builds a `Condition` from a trigger string for dialogs); `GameScript.cpp` lists `{ "nexttriggerobject", NULL, 0 }, // handled inline`, so there it reaches `Trigger::Evaluate` with no function and evaluates false.
- Start only after upstream-next-trigger-object is pushed (stack it on `pr-next-trigger-object` or wait for the merge). Check whether any shipped EE dialog uses NextTriggerObject before claiming it matters; if none does, say so in the PR or drop the task.

## Done when
A commit on `pr-next-trigger-object-text` with a demo-game test (see `tools/gemrb_next_trigger_object_test.py`) showing a text-compiled `NextTriggerObject(X) <trigger>` evaluated with X as the Sender.

## Reshaped (2026-12-02): open work task
Per the two-task shape in [GemRB upstream MR conventions](/reference/gemrb-upstream-mrs.md) ("Who does what", user decision 2026-12-02): this task does everything Claude can do, including the owed `/code-review medium` (unattended workers may now run it, at medium only); the push and PR are [upstream-next-trigger-object-text-submit](/tasks/upstream-next-trigger-object-text-submit.md). Any "for the user" steps above that are review or checks now belong here.
- No work done yet: do the whole task (Done when above), stacked on `pr-next-trigger-object`; first check whether any shipped EE dialog uses NextTriggerObject and drop the task if none does.
- build `pr-next-trigger-object-text` from current `upstream/master` with `tools/gemrb_build.py`, run the test; clang-format 17 on the changed lines (`D:\Downloads\gemrb\tools-cf17\clang_format\data\bin\clang-format.exe`, see the conventions); `/code-review medium` on the branch (commit first) and fix the real findings; `tools/upstream_check.py lint` exit 0; search open upstream issues/PRs for the same fix (`gh`); write the issue and PR texts to `D:\Downloads\gemrb\pr-text\issue-next-trigger-object-text.md` / `pr-next-trigger-object-text.md` (from the draft below, if any); then set this task `done`.

## Progress (2026-12-03)
- **Does it matter:** no EE data on this PC, but WeiDU compiles `TriggerOverride(O,T)` in .d files to `NextTriggerObject(O) T` in DLG triggers, and modders use it there (G3 forum thread "another issue with NextTriggerObject"); so dialog support is worth having.
- **Branch** `pr-next-trigger-object-text` (`D:\Downloads\gemrb\gemrb-wt\pr-next-trigger-object-text`), stacked on `pr-next-trigger-object` 662f59446 (its ids commit, from [upstream-next-trigger-object-ids](/tasks/upstream-next-trigger-object-ids.md)): signed `070b97a84 GameScript: handle NextTriggerObject in dialog conditions too`. The NextTriggerObject handling moves from `ReadCondition` into `Condition::AddTrigger(trigger, pendingObject)`, used by `ReadCondition` and `DLGImporter::GetCondition`. `EvaluateString` takes a single trigger, so NextTriggerObject has nothing to apply to there; left alone.
- **Needs the ids commit:** text compilation looks NextTriggerObject up by name and gets 0x4100 (gemtrig.ids), while the old `NextTriggerObjectID` held 0x40e0, so before 662f59446 the dialog path stayed unhandled even with this change.
- **Test** `tools/gemrb_next_trigger_object_text_test.py <install> <name>` (output `build/ntotexttest/<name>/run.log`): writes `ntodlg.dlg` with three state triggers and starts it from `ar0100.bcs` (`StartDialogOverride("NTODLG",Player1)`, area as owner). Parent build (`pr-next-trigger-object-install`): `Unhandled trigger code: 0x100 nexttriggerobject`, Range runs with Sender AR0100, "Could not find a proper state". With the fix: control `Range(Player1,1)` Sender AR0100 (false), the NoSuchObj state is false without running True(), `NextTriggerObject(Player1) Range(Player1,1)` runs with Sender PROTAGON and the dialog opens (DIALGWIN loaded).
- clang-format 17 on the changed lines: clean.
- **Review** (`/code-review medium`, 2026-12-03): fixed: a dialog trigger that fails to compile now clears a pending NextTriggerObject (it moved on to the next trigger). Not fixed, filed as [upstream-next-trigger-object-trailing](/tasks/upstream-next-trigger-object-trailing.md): a condition ending in NextTriggerObject drops it silently, and the "handled inline"/"handled when reading the condition" comments could name `Condition::AddTrigger`. `EvaluateString` with a lone NextTriggerObject stays unhandled (one trigger, nothing to apply to; said in the PR text).
- **Not done:** upstream issues/PRs not searched (`gh` was not permitted in this unattended session); the submit task should check before opening.

Reopened (user, 2026-12-05): not pushed until the bug and the fix are verified for real, per "Everything verified for real" in [GemRB upstream MR conventions](/reference/gemrb-upstream-mrs.md). Check the evidence above against it: reproduce on a stock setup through the shipped code path with the real trigger, show the fix on that same path (before and after), record both here, rebase onto current upstream/master and rerun `tools/upstream_check.py lint`. If it cannot be verified, set `needs-user` asking for what is missing, or close it.

Note (2026-12-05): its base PR #2616 is in review round 1 ([upstream-next-trigger-object-review](/tasks/upstream-next-trigger-object-review.md)); rebase onto that result before re-verifying.
