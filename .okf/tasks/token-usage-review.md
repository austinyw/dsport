---
type: task
title: 'Review token-heavy work'
description: 'Periodically find token-heavy tasks and replace them with local tools that print compact results.'
status: draft
task_state: done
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

- **2026-12-05** (this task). `token_report.py --since 2026-12-04` (after [slim-session-docs](/tasks/slim-session-docs.md) landed): 258 worker sessions, $339 at list prices (~$1.31 each, was $2.10), 128.7 M tokens carried.
  - slim-session-docs worked: reads of task-workflow.md carried 15.9 M on 2026-12-03 and 0.9 M / 0.5 M on 12-04 / 12-05. `pydef.py` worked: 165 calls, and only 11 whole reads of a `.py` file against 205 ranged ones. Re-reading a file already read: 4.0%.
  - Heaviest kinds now: (1) reading `.md` docs, about 16% (Get-Content 11.1% of which 9.9 M are `.md`, Read `.okf/*.md` 4.6%, plus cat/sed); the top file is `gemrb-upstream-mrs.md` (~6.3 M, ~30 upstream sessions), then `scenario-format.md` (~2.8 M). Filed [upstream-mrs-checklist](/tasks/upstream-mrs-checklist.md) and [kb-section-reader](/tasks/kb-section-reader.md). (2) searches (Grep content 6.0%, grep 3.4%, Select-String 3.0%): 1331 calls averaging ~270 tokens, only 16 over 2 k tokens; scoped already, no tool. (3) `Read: tools/*.py` 5.2%, ranged already (see above), then screenshots and montages (`build/*.png`, 4.3%, 102 calls, ~1.5 k tokens each): filed [screenshot-crop-helper](/tasks/screenshot-crop-helper.md) as the one with a tool to gain.
  - The prompting style is not the cause.
  - The per-file breakdown came from a throwaway script over `token_report.session()`; a `--by file` option would make the next review cheaper (small, not filed).

## Depends on
- Nothing: this task can start now.

Opened (user, 2026-12-05): no more "later" tasks. Scope for one run: the worker runs since the last review (work/workers logs, `tools/doc_usage.py --runs`); file proposals for the three heaviest kinds of work.
