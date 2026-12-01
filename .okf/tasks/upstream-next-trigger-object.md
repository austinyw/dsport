---
type: task
title: 'Upstream PR: NextTriggerObject should set the Sender of the next trigger'
description: 'GemRB''s ReadCondition replaces the next trigger''s object parameter with NextTriggerObject''s object instead of evaluating the next trigger as that object (IESDP), so NextTriggerObject(X) Range(Player1,r) becomes Range(X,r) from the owner and LOCALS checks ignore it.'
status: draft
task_state: open
priority: 5
size: M
depends_on: [/tasks/gemrb-source-build.md]
touches: [gemrb-wt/pr-next-trigger-object]
tags: [gemrb, upstream, scripts, claude-only]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-01T12:00:00Z
---

# Upstream PR: NextTriggerObject should set the Sender of the next trigger

**Upstream workflow (user decision, 2026-12-01):** do the change, test it, and commit it on `pr-<slug>` ready to push to `origin` (`austinyw/gemrb`), with the adversarial self-review in [GemRB upstream MR conventions](/reference/gemrb-upstream-mrs.md) ("Perfect commits"). Then set `needs-user`: the user pushes and opens the PR.

## Goal
`NextTriggerObject(O)` makes the next trigger evaluate with O as its Sender, as IESDP documents (and the EEs/TobEx do), so `NextTriggerObject(X) Range(Player1,10)` means "Player1 is within 10 of X" and `NextTriggerObject(Player2) Global("V","LOCALS",1)` reads Player2's local.

## Context
- Found by [range-party-distance](/tasks/range-party-distance.md) (2026-12-01). `core/GameScript/ParseBCS.cpp` `GameScript::ReadCondition` (0.9.5 line 175; upstream master line 158): the NextTriggerObject trigger is dropped and its object replaces the next trigger's `objectParameter`, so the Sender never changes. The code comment there quotes IESDP's meaning, which the code does not implement.
- A fix keeps the object on the next trigger in a separate field (e.g. a `Holder<Object> sender`), and `Condition::Evaluate` / `Trigger::Evaluate` resolve it (`GetScriptableFromObject` from the owner) and evaluate with it, false when it is not found (IESDP). Check `Eval()` skipping (IESDP: NextTriggerObject ignores Eval when finding the next trigger) and the dialog/`EvaluateString` paths (`GenerateTrigger` does not handle NextTriggerObject at all).
- First search upstream issues/PRs for NextTriggerObject, and check which shipped EE/IWD scripts use it (behaviour change for them).
- dsport would use it only if the user picks route B in range-party-distance.

## Done when
The commit is ready on `pr-next-trigger-object` after the self-review, with a test script showing `NextTriggerObject(X) Range(...)` measured from X.
