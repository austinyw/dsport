---
type: task
title: 'D1RG29 load reads a negative TLK strref'
description: 'Loading D1RG29 logs "Invalid seek position 4294967288 in file dialog.tlk": something asks for a negative strref.'
status: draft
task_state: done
priority: 4
size: S
depends_on: []
touches: [gemrb/override/strings.2da]
tags: [translate]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-02T11:40:00Z
sources:
  - id: journal-run
    resource: 'build/harness/runs/20261202-113911-journal_entries/run.log (harness-journal-checks worktree)'
    title: 'journal_entries run, start D1RG29 (2920,2634), DS_AREA pre-set to 1042'
---

# D1RG29 load reads a negative TLK strref

## Goal
Result: the -8 seek came from `Game::AddJournalEntry`, which passes the blank `JournalChange` row of strings.2da (-1) to `TLKImporter::GetStringBlock`; `gemrb/override/strings.2da` sets that row to 0 (empty block, no seek), and journal_entries now logs no tlk seek error (run 20261202-174549).

Find what asks dialog.tlk for a negative strref when D1RG29 loads (right after `[LoadScreen] close`, before any harness step) and fix it in the translator.

Seen while doing harness-journal-checks: `[Streams/ERROR]: Invalid seek position 4294967288 in file dialog.tlk (limit: 784328)`. 4294967288 is a 32-bit -8, which suggests a strref of -1 (or 0xFFFFFFFF) somewhere in the area (actor name, region/info-point text, container or door string). Not the same as the past-the-end strref in .okf/engine/gemrb-practicalities.md. Repro: `tools/harness.py journal_entries`.

## Done when
A D1RG29 run logs no tlk seek error, and the faulty field writes no strref (or 0xFFFFFFFF where GemRB expects "none") instead.

## Depends on
- Nothing: this task can start now.
