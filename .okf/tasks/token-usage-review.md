---
type: task
title: 'Review token-heavy work'
description: 'Periodically find token-heavy tasks and replace them with local tools that print compact results.'
status: draft
task_state: open
priority: 8
size: S
depends_on: []
touches: [tools/token_report.py, .okf/tasks/token-usage-review.md]
tags: [process]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-11-24T07:51:15Z
sources:
  - id: features-md
    resource: git:77ea09f:FEATURES.md
    title: 'FEATURES.md (removed; ideas moved here)'
---

# Review token-heavy work

## Goal
Recurring: list what cost most context recently (large file reads, logs, transcripts) and propose tools; tell the user if the prompting style is the cause ([idea](/ideas/token-usage-review.md)).

## How to review
`tools/token_report.py --since <last review date>` over the workers' logs (default `work/worker-logs/` of the main checkout; pass `~/.claude/projects/<folder>` for interactive sessions). It ranks kinds of tool call by "carried" tokens (result size x later model calls: every later call re-reads it), lists the costliest sessions and the heaviest single calls. Replace what tops it with a local tool that prints less, or a rule. Do a review as its own small task (`session.py start --new token-review-<date>`), so this task stays `later` (off `session.py start`'s auto-pick queue between periodic runs).

## Done when
Each review leaves a short note here (date, findings, tools added).

## Review log
- **2026-12-03** ([token-review-2026-12-03](/tasks/token-review-2026-12-03.md)). 271 worker sessions since 2026-11-30, $662 at list prices.
  - Two sessions were 16% of all spend: w2-20261201-095307 ($57, 886 calls) and w1-20261201-061343 ($47), both upstream-fullscreen-cursor on 2026-12-01, before the $10 budget cap, both ended by the 5-hour limit. They read GemRB's SDLVideo.cpp / SDL20Video.cpp / EventMgr.cpp whole again and again (4-10 k tokens each, 5+ times). Over all logs, re-reading a file already read in the session was 36% of carried output; since 2026-12-02 it is 4.7%: the budget cap and prompt rule 7 work.
  - Since 2026-12-02 (211 sessions, $449, about $2.10 each): the largest kind is reading the process docs at session start, AGENTS.md + task-workflow.md + working-rules.md, ~6.4 k tokens, 13.6% of carried output. Filed [slim-session-docs](/tasks/slim-session-docs.md).
  - Next: whole reads of the translator modules (`Read tools/*.py` 10%; dlgbuild.py, bafbuild.py, core.py are 16-31 k tokens whole, read ~55 times each). Added `tools/pydef.py` (outline / one def / defs containing a text) and named it in the worker prompt and the working rules.
  - `cat`, `grep`, `Get-Content`, `sed` output together ~32%: mostly scoped already; no single pattern worth a tool. Screenshots (`build/*.png`, 1.5 k tokens each) 3.8%: needed.
  - The prompting style is not the cause: the cost came from the sessions' own reading habits, not from user requests.

## Depends on
- Nothing: this task can start now.

Opened (user, 2026-12-05): no more "later" tasks. Scope for one run: the worker runs since the last review (work/workers logs, `tools/doc_usage.py --runs`); file proposals for the three heaviest kinds of work.
