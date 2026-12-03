---
type: task
title: 'Upstream PR: ReadTrigger reads triggerflags before the MAX_TRIGGERS check'
description: 'ParseBCS.cpp ReadTrigger indexes triggerflags[tR->triggerID] (TF_HAS_OBJECT) before checking triggerID >= MAX_TRIGGERS, so a corrupt or modded BCS trigger ID past 300 reads past the array.'
status: draft
task_state: open
priority: 4
size: XS
depends_on: []
touches: [gemrb-wt/pr-bcs-trigger-id-bounds]
tags: [gemrb, upstream, scripts, claude-only]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-03T14:00:00Z
---

# Upstream PR: ReadTrigger bounds check order

## Goal
`ReadTrigger` (`gemrb/core/GameScript/ParseBCS.cpp`, around line 127-136 on upstream/master) never indexes `triggerflags` with an ID of `MAX_TRIGGERS` or more.

## Context
Found by `/code-review medium` on [upstream-next-trigger-object-ids](/tasks/upstream-next-trigger-object-ids.md) (2026-12-03), pre-existing: after `tR->triggerID &= 0x3fff`, line ~131 does `triggerflags[tR->triggerID] & TF_HAS_OBJECT` and only line ~136 rejects `triggerID >= MAX_TRIGGERS` (300). A BCS with trigger `16000` reads `triggerflags[16000]` (UB). Fix: move the bounds check above the flags read. Check `ParseText.cpp` (~line 488) does the same safely. Same upstream workflow as other PR tasks (own `pr-<slug>` worktree on `upstream/master`, a BCS with a bad ID to show no crash/ASan if possible, `/code-review medium`, lint, issue + PR texts, plus a `-submit` task). Small enough to fold into another GameScript PR if one is open.
