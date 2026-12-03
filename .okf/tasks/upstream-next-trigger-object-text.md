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

## Context
- Found while doing upstream-next-trigger-object (2026-12-01). That fix adds `Trigger::senderObject`, set in `ParseBCS.cpp` `ReadCondition`. Text triggers go through `ParseText.cpp` (`GenerateTrigger`, and whatever builds a `Condition` from a trigger string for dialogs); `GameScript.cpp` lists `{ "nexttriggerobject", NULL, 0 }, // handled inline`, so there it reaches `Trigger::Evaluate` with no function and evaluates false.
- Start only after upstream-next-trigger-object is pushed (stack it on `pr-next-trigger-object` or wait for the merge). Check whether any shipped EE dialog uses NextTriggerObject before claiming it matters; if none does, say so in the PR or drop the task.

## Done when
A commit on `pr-next-trigger-object-text` with a demo-game test (see `tools/gemrb_next_trigger_object_test.py`) showing a text-compiled `NextTriggerObject(X) <trigger>` evaluated with X as the Sender.

## Reshaped (2026-12-02): open work task
Per the two-task shape in [GemRB upstream MR conventions](/reference/gemrb-upstream-mrs.md) ("Who does what", user decision 2026-12-02): this task does everything Claude can do, including the owed `/code-review medium` (unattended workers may now run it, at medium only); the push and PR are [upstream-next-trigger-object-text-submit](/tasks/upstream-next-trigger-object-text-submit.md). Any "for the user" steps above that are review or checks now belong here.
- No work done yet: do the whole task (Done when above), stacked on `pr-next-trigger-object`; first check whether any shipped EE dialog uses NextTriggerObject and drop the task if none does.
- build `pr-next-trigger-object-text` from current `upstream/master` with `tools/gemrb_build.py`, run the test; clang-format 17 on the changed lines (`D:\Downloads\gemrb\tools-cf17\clang_format\data\bin\clang-format.exe`, see the conventions); `/code-review medium` on the branch (commit first) and fix the real findings; `tools/upstream_check.py lint` exit 0; search open upstream issues/PRs for the same fix (`gh`); write the issue and PR texts to `D:\Downloads\gemrb\pr-text\issue-next-trigger-object-text.md` / `pr-next-trigger-object-text.md` (from the draft below, if any); then set this task `done`.
