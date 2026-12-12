---
type: task
title: 'Check the TASK block cut own task-file reads'
description: 'After session.py start began printing the task brief, rerun token_report.py --task-files and see whether own first whole reads (22 M, 53% before) fell.'
status: draft
task_state: done
priority: 6
size: S
parent: task-file-read-share
touches: [tools/token_report.py]
verify_none: measurement only; no game file, tool or scenario changes (only task files)
tags: [process, tokens]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-11T18:00:00Z
---

# Check the TASK block cut own task-file reads

**Opened (agent, 2026-12-11):** from [task-file-read-share](/tasks/task-file-read-share.md).

## Do
- After about 100 worker runs past the task-file-read-share merge, run `tools/token_report.py --task-files --since <merge date>` and compare with the split in the parent's result (own / first / whole 22.04 M, 52.9% of 41.6 M over 717 sessions).
- If workers still read their own task file whole, look at a few logs for why (the brief cut something they needed, or the prompt line was missed) and propose a fix. The next-largest part was other tasks' files read ranged (21%, mostly Select-String searches); say whether it is worth a task.

## Done when
The before/after numbers are in the result, and a follow-up is filed if own whole reads did not fall.

## Result
**Result (agent, 2026-12-12):** own whole reads fell by about 75% per session; the remaining large ones come from resumed sessions, where `session.py start` prints no TASK brief. Follow-up proposed: [resume-task-brief](/tasks/resume-task-brief.md).

How it was measured: there were only 79 runs since the merge (69aaf06c, 2026-12-11 17:36), not about 100. They are the logs in `work/worker-logs` whose filename start time is at or after 17:37 (47 work and 32 verify). Command: `token_report.py --task-files <those 79 files>`. `--since` takes a whole day, so it would have counted runs from before the merge.

| per session (tok carried) | before (717 sessions) | after (79 sessions) |
|---|---|---|
| all task-file reads | 41.6 M / 717 = 58.0 k | 2.65 M / 79 = 33.5 k (-42%) |
| own / first / whole | 22.04 M / 717 = 30.7 k (52.9%) | 0.60 M / 79 = 7.6 k (22.5%) (-75%) |
| other / first / ranged | ~8.7 M / 717 = 12.2 k (21%) | 0.80 M / 79 = 10.1 k (30.3%) |

After, as a split: other/first/ranged 30.3% (27 calls), own/first/ranged 26.0% (33), own/first/whole 22.5% (7), other/first/whole 10.9% (8), own/re-read/whole 5.8% (7), own/re-read/ranged 4.2% (17), other/re-read/ranged 0.4% (3).

Why some workers still read their own file whole. 14 own whole reads came from 13 logs; I looked at the calls in the four largest:
- **Resumed sessions** (w4-20261211-190429: 1557 tok x 123 later calls; w6-20261211-193954: 1504 x 49; w2-20261211-191854: 1215 x 10). In all three, start printed `RESUME <slug> ...: continue from its SESSION.md` and no TASK block. `session.py resume()` (tools/session.py:914) calls `print_read_first` but not `print_task_brief`, unlike the claim path (:404). So the worker ran `Get-Content .okf/tasks/<slug>.md` at its 5th call. Together these are about 0.28 M of the 0.60 M.
- **Claimed sessions that had the brief**: these whole reads were small (the file is about 470 tok) and came from an edit step (marking the task done or needs-user, or the CRLF check). One exception: w5-20261211-220102 chained `Get-Content` of the whole task file onto a `kb.py --section` call. The script counts that call's whole output as a task-file read, so its 1925 tok overstates the read. The brief did not miss anything these sessions needed, so there is nothing to fix here.

Other tasks' files read ranged: 10.1 k per session against 12.2 k before, so it is about the same. These are mostly Select-String or `Get-Content -Skip` reads of a parent or sibling task, done for context or to edit a follow-up. That is legitimate and small per session, so it is **not worth its own task**.
