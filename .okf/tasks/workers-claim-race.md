---
type: task
title: 'Workers: one freed task should start one session, not five'
description: 'workers.py checks for a free task with session.py start --dry-run, which reserves nothing; when one task frees up, every idle worker passes the check at once and launches a Claude session, and all but one end NO-TASK.'
status: draft
task_state: done
priority: 6
size: S
depends_on: []
touches: [tools/workers.py]
tags: [workers]
verify_none: workers.py only (no game, build or scenario input); proof is tools/workers.py --selftest
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-12T21:30:00Z
---

# Workers: one freed task should start one session

**Seen 2026-12-12 (`work/worker-logs/summary.log`):** at 19:31:22-24 the verifier sent `fire-ring-1307-sensor` back to `open`. w1, w2, w4, w5 and w9 each ran `task_free()` (`session.py start --dry-run --agent claude --worker`), each saw it free, and each launched `claude -p`. w2 claimed it (`w2-20261212-193122.jsonl`, DONE 19:34:32); w1/w4/w5/w9 logged `NO-TASK` at 19:31:31 ($0.02 and ~10 s each). By contrast an `idle:` line is the dry-run itself finding nothing: no session launched, no cost.

**Why:** small cost per race, but it grows with `-n` and with how often the verifier sends tasks back, and each NO-TASK's own summary sometimes says `outcome: failed`, which reads as a failure.

## Do
- In `workers.py`, serialize "check, then launch until the child has claimed" across workers: e.g. a lock held from `task_free()` until the child's `session.py start` returns (watch for the claim in its stream, or a 2 min cap). Or let `task_free()` return the slug the dry-run would pick and start the child with `--task <slug>` under a lock, so two workers never chase the same slug.
- Count a NO-TASK as `none` (no backoff) as now; make the summary line's `outcome` say `NO TASK`, never `failed`.

## Done when
A selftest with fake `task_free`/`run_session` shows that one free task launches one session among several waiting workers; `workers.py --selftest` passes.

## Result
Done 2026-12-12: `workers.run_when_free` holds one lock from `task_free()` (now also returning the slug from `WOULD CLAIM/RESUME`) until `claim_of(slug)` changes, the session ends, or `CLAIM_WAIT_S` (120 s). A NO-TASK summary line now says `outcome: NO TASK`. `workers.py --selftest` passes; with the lock replaced by a no-op the new check fails with 5 launches of one task (vs 1 with it).
Second part (interactive session, 2026-12-12, after w3's DONE was itself logged `NO-TASK` and so never verified or merged): `run_session` labelled a session NO-TASK when the words "NO TASK" appeared anywhere in its closing text, and w3's `why:` described the NO TASK fix. Now `is_no_task(text, fields)` decides from the summary fields only (`outcome: NO TASK`/`NO-TASK`, or `slug: none`/empty; with no summary fields, a line starting `NO TASK`). The selftest checks 7 closing texts, including w3's (the old rule calls it NO-TASK: checked, `True`); `workers.py --selftest` passes.
