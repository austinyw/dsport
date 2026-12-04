---
type: task
title: 'Worker follow-ups land as proposed, not in the ready queue'
description: '477 of 581 tasks were filed by another task, chains run 12 deep and drift off the port; make worker-filed follow-ups unclaimable until the user promotes them.'
status: draft
task_state: in-progress
priority: 2
size: S
depends_on: []
touches: [tools/okf_tasks.py, tools/session.py, tools/workers.py, AGENTS.md, .okf/project/task-workflow.md]
tags: [workflow, audit]
generated:
  by: claude-code/claude-fable-5-2
  at: 2026-12-04T05:50:00Z
---

# Worker follow-ups land as proposed, not in the ready queue

**Opened (agent, 2026-12-04):** from [audit-2026-12-04](/tasks/audit-2026-12-04.md).

## Context
- Worker spend by slug (2026-12-01..04, list prices): DS1 translator/rules/gameplay 16%, DS2 18%, upstream GemRB/SDL 11%, workflow/harness 11%, UI 10%. Example chain: area-transition-screens -> ... -> ds2-pc-death-crash -> upstream-getpc-onlyalive -> gemrb-live-tests-msvc -> upstream-live-tests-windows.
- User (2026-12-04) agreed to an inbox the user promotes from. This changes the AGENTS.md must "File follow-up tasks yourself": filing stays, claiming changes.

## Approach
- New `task_state: proposed`: listed in its own board section with the parent slug, never picked by `session.py start`. A follow-up filed in an unattended worker session is `proposed`, except a fix for a suite failure (those stay `open`, P1-P2).
- `okf_tasks.py --proposed` prints the inbox: one line per proposed task (slug, size, suggested priority, parent slug, title), grouped by tag, oldest first; `--proposed --long` adds each description. The plain `okf_tasks.py` summary line gains `proposed N`, and workers.py logs the count when it starts and stops, so the user sees it without asking.
- `okf_tasks.py --promote <slug>... [--priority N]` and `--reject <slug>...` for the user; the board prints the proposed list grouped by tag (ds1, ds2, upstream, workflow) so a batch takes a minute.
- workers.py summary line shows `proposed:` instead of `filed:`.
- Add `proposed` to `okf_tasks.STATES` (`--check` rejects any other state since progress-report) and to `tools/progress.py` `STATES` (else it counts as `other`, outside "done").

## Done when
A worker run that files a follow-up leaves it `proposed`; `session.py start --dry-run` never offers it until promoted. `okf_tasks.py --proposed` lists it with its parent, and `--promote` / `--reject` move it out of the list.
