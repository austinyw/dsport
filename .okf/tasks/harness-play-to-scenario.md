---
type: task
title: 'Harness: turn a recorded session into a scenario'
description: 'A tool turns a manual run''s events.jsonl into a draft scenario JSON (start, talk/reply/click steps, expects from the recorded variable changes), so a manual repro becomes a regression test.'
status: draft
task_state: done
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

## Done (2026-12-02)
- `tools/play2scenario.py <run folder | .zip> [name] [--stdout] [--force]` reads the run's scenario.json, events.jsonl and run.log in log order (the `ev <n>` markers and the `DT<dialog>` trace writes, as `harness.play_log` does). How it maps the play to steps and expects: [Play-test harness](/testing/play-test-harness.md), "Recorded run to scenario".
- Replies: the reply's text when it names one reply of that page alone, else the transition index plus a label (`<CHARNAME>` texts are always by index). Expects: only variables the taken transitions set (SetGlobal/IncrementGlobal/SetGlobalTimer in their actions, LOCALS skipped), and only if the final logged value differs from the value before the run's first write; resets back to the start value go to a `draft` note. Net actor changes become `Exists`/`!Exists`; an actor created mid-run also becomes an `until Exists()` step at that point.
- `tools/buildstamp.py`: `tools/play2scenario.py` added to NOT_BUILD (it is not a build input; without it the harness called the build stale).
- Not done: manual runs do not record which actor the player clicked, so a manual draft guesses the speaker from the ARE/CRE dialog and gives `dialog` (with a note) for actors created in play: [harness-record-manual-clicks](/tasks/harness-record-manual-clicks.md). Travel is noted, not replayed.

## Verification (2026-12-02)
- `harness.py prisoner_free --record` PASS 6/6; `play2scenario.py <that run> prisoner_free_play` wrote talk DS318, say "Where can I get water?", say "I'll free you!", continue, until Exists DS319/DS2603, click DS319, dialog G0051982, say "Goodbye.", continue, and 9 expects (GF027, L005F00, L005F05, L005F08, L005F26, TW319 = 1; !Exists DS318, Exists DS319, DS2603). `harness.py prisoner_free_play`: PASS 9/9. The draft was not committed (it duplicates prisoner_free).
- The same run with its talk/click events removed (what a manual run records): talk DS318 found from the D1RG2A ARE entry; G0051982 becomes a `dialog` step with a note naming DS319/DS2603 as created in the run.

## Depends on
- [Harness: record manual play](/tasks/harness-record-play.md)
