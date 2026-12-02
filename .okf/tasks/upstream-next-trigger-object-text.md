---
type: task
title: 'Upstream PR: NextTriggerObject in text-compiled triggers (dialogs, EvaluateString)'
description: 'GemRB handles NextTriggerObject only in ReadCondition (compiled BCS); triggers compiled from text (DLG state triggers, GemRB.EvaluateString) look it up as a trigger with no function, which logs "Unhandled trigger" and is false, so a dialog condition using it always fails.'
status: draft
task_state: needs-user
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

## Waiting on the user (2026-12-02)
The user set every upstream MR task to needs-user: they take these up themselves. Workers leave it alone; reopen only when the user says so.
