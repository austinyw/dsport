---
type: task
title: 'Harness: turn a recorded session into a scenario'
description: 'A tool turns a manual run''s events.jsonl into a draft scenario JSON (start, talk/reply/click steps, expects from the recorded variable changes), so a manual repro becomes a regression test.'
status: draft
task_state: open
priority: 5
size: S
depends_on: [/tasks/harness-record-play.md]
touches: [tools/play2scenario.py]
tags: [harness, testing]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-11-28T10:00:00Z
sources:
  - id: idea
    resource: /ideas/harness-record-manual-play.md
    title: 'Record manual play in the harness'
---

# Harness: turn a recorded session into a scenario

Third of three tasks for [Record manual play in the harness](/ideas/harness-record-manual-play.md).

## Goal
`tools/play2scenario.py <run folder or archive> [name]` writes `tests/scenarios/<name>.json` as a draft. It keeps the session's `start` and turns the recorded talks, replies and clicks into steps, and the recorded variable changes into `expects`, all in the [Scenario format](/testing/scenario-format.md).

## Context
- Reply steps must name replies the way scenarios do (by text or index, whichever the format uses). Variable expects should keep only the variables the dialogs set, not every tick-level change.
- The tool writes a draft. The user or a session trims it and runs it before it joins `--all`.

## Done when
The prisoner-freeing run from [Harness: record manual play](/tasks/harness-record-play.md) becomes a scenario that passes when replayed.

## Depends on
- [Harness: record manual play](/tasks/harness-record-play.md)
