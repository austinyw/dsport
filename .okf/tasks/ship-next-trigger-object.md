---
type: task
title: 'ship: cherry-pick merged upstream #2616 (NextTriggerObject sets the next trigger''s evaluator) and rebuild ship-install'
description: 'Bring GemRB #2616 (merged 2026-12-06) onto the ship branch, so DSCOMBAT can evaluate a trigger as its target (creature-spell-area-score).'
status: draft
task_state: proposed
parent: creature-spell-area-score
priority: 6
size: S
depends_on: []
touches: [gemrb-wt/ship]
tags: [gemrb, ship, claude-only]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-06T00:00:00Z
---

# ship: cherry-pick #2616 (NextTriggerObject)

**Folded into [ship-merged-upstream-fixes-1206](/tasks/ship-merged-upstream-fixes-1206.md)** (2026-12-06), which cherry-picks #2616 with the other ten merged fixes; that task sets this one `done`.

## Goal
`ship-install` evaluates the trigger after `NextTriggerObject(X)` as X, like GemRB master since #2616.

## Context
- PR https://github.com/gemrb/gemrb/pull/2616, merged 2026-12-06 ([upstream-next-trigger-object](/tasks/upstream-next-trigger-object.md); the follow-up commits for the ID lookup and the trailing-object case went in with it). `git log ship --grep NextTriggerObject` shows only `855365e40` and `aee3c0247` (2005), so the fix is not on `ship`.
- Same procedure as [ship-merged-upstream-fixes](/tasks/ship-merged-upstream-fixes.md): cherry-pick onto `gemrb-wt/ship`, run `gemrb_build.py D:\Downloads\gemrb\gemrb-wt\ship ship` with no GemRB running, then both suites.
- Needed by [creature-spell-area-score](/tasks/creature-spell-area-score.md). It also raises the port's minimum GemRB to the first release with #2616 (user question 1 there).

## Done when
`ship-install` carries #2616; a probe BAF shows `NextTriggerObject(X) Range(Y,r)` measures from X; `harness.py --all` and `--all --ds2` pass on it; the GemRB reference lists the fix.
