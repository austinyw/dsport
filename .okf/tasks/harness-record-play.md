---
type: task
title: 'Harness: record manual play'
description: 'In manual mode, DSHarness records each dialog opened, the replies offered and chosen, variable changes, area changes and actors created or removed to events.jsonl, and the report lists them.'
status: draft
task_state: open
priority: 3
size: M
depends_on: [/tasks/harness-manual-mode.md]
touches: [tools/harness.py, gemrb/GUIScripts/darksun/DSHarness.py]
tags: [harness, testing]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-11-28T10:00:00Z
sources:
  - id: idea
    resource: /ideas/harness-record-manual-play.md
    title: 'Record manual play in the harness'
---

# Harness: record manual play

Second of three tasks for [Record manual play in the harness](/ideas/harness-record-manual-play.md).

## Goal
A manual session leaves a transcript. In the 2026-11-24 Semyon check ([task](/tasks/semyon-offer-check.md)), the run archive held only `start`/`ready`, and the result existed only in the user's report.

## What to record (events.jsonl, one event each)
- dialog opened (dialog resref, speaker), each page shown (state, text strref), the replies offered, and the one chosen
- global and local variable changes (name, old -> new)
- area changes (new area, party position)
- actors created or removed (CLONE/TRANSFORM, DestroySelf), by script name

## Context and open points
- Scripted runs already report dialog pages through DSDialogUI hooks ([Play-test harness](/testing/play-test-harness.md)). Reuse those hooks and add the chosen reply.
- Variables: GemRB's Python API has no "list all globals". Options: poll a known name list each tick (the build's variable names, as the trace vars do), or parse GemRB.log variable lines with a [DebugMode](/testing/debugmode-flags.md) bit set for manual runs. Pick the cheaper one and record why in the play-test-harness concept.
- Polling must stay cheap; it runs every tick for the whole session.

## Done when
A manual run in which the user frees the prisoner (`prisoner_free` start) reports the dialog pages and replies chosen, the variables set, and the prisoner swap (318 destroyed, 319 created). The report stays compact (see [Working rules](/project/working-rules.md) on token use).

## Depends on
- [Harness: manual mode](/tasks/harness-manual-mode.md)
