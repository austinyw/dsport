---
type: task
title: 'Confirm the first overlapping claim pair merged after one gate each'
description: 'Once two tasks are claimed sharing a file (claims-allow-overlap), check from claims.log and the gate logs that both were claimed together and both merged after one gate each; file what broke if not.'
status: draft
task_state: proposed
parent: claim-conflict-metrics
priority: 3
size: XS
depends_on: []
touches: []
tags: [workflow, automation]
verify_none: Log check; proof is the claims.log and gate log lines quoted in the Result.
---

# Confirm the first overlapping claim pair merged after one gate each

**Filed by [claim-conflict-metrics](/tasks/claim-conflict-metrics.md) (2026-12-18)**, its step 3: no real overlapping pair existed yet. Since claims-allow-overlap merged (2026-12-18 01:43) every claim was a `RESUME` of an older claim or a fresh claim sharing nothing (`CLAIMED build-worker-memory-profile` 03:28, `CLAIMED claim-conflict-metrics` 04:22; no `SHARED` in any 2026-12-18 start output). The likely first pair, stage-b-no-pool-slot (open) with ds1-intro-playback (holds `tools/build_game.py`, gating at 04:17), had not formed.

## Do
1. `tools/conflict_report.py` shows a `shared` count: find the first `SHARED` line in `<main>/work/worker-logs/claims.log` (slug, holder, paths).
2. Both tasks merged after one gate each: in summary.log one `GATE-PASSED` per task before its `VERIFIED ... merged`; in the later one's gate log `GATE <slug>: main merged into the branch` (and a `GATE-MERGED` line in claims.log). A `GATE-CONFLICT` or `FINISH-REFUSED ... REFUSED conflict` for the pair is what broke: file it.

## Done when
The Result quotes the pair's lines, or names what broke and links the task filed for it.
