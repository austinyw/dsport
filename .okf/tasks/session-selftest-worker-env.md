---
type: task
title: 'session.py --selftest fails four overlap checks inside a worker'
description: 'With CLAUDE_HEADLESS_WORKER=1 (every workers.py session) four `overlap:` checks of session.py --selftest fail; with it unset all pass. The test should clear the variable so a worker can run it.'
status: draft
task_state: proposed
parent: claim-conflict-metrics
priority: 3
size: XS
depends_on: []
touches: [tools/session.py]
tags: [workflow, automation]
verify_none: Selftest fix; proof is session.py --selftest passing with CLAUDE_HEADLESS_WORKER=1 and without it.
---

# session.py --selftest fails four overlap checks inside a worker

**Filed by [claim-conflict-metrics](/tasks/claim-conflict-metrics.md) (2026-12-18).** In a worker session, `session.py --selftest` on main's unchanged `session.py` (commit 0a72bfff) exits 1 with: `overlap: --task claims a shared file and names it`, `overlap: the picker takes a non-sharing task of the same priority first`, `overlap: a higher priority sharing task still goes before a lower free one`, `overlap: a needs-quiet task is blocked by any shared path`. With `$env:CLAUDE_HEADLESS_WORKER=''` the same run exits 0. `conflict_checks()` runs `start(['--dry-run', ...])` without `--worker`, but `worker()` also reads the environment, so the worker preflight (`fit`) and the needs-quiet rule apply.

## Do
1. In `conflict_checks()` (and any other selftest that calls `start`), patch `CLAUDE_HEADLESS_WORKER` out of `os.environ`, or patch `fit`.
2. Run `session.py --selftest` with the variable set and unset.

## Done when
Both runs exit 0.
