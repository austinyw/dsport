---
type: task
title: 'Harness: record manual play'
description: 'In manual mode, DSHarness records each dialog opened, the replies offered and chosen, variable changes, area changes and actors created or removed to events.jsonl, and the report lists them.'
status: draft
task_state: done
priority: 5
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

Result (2026-12-02): manual and `--record` runs report a play transcript (dialog pages and replies taken, variable changes, travel, actors created/removed) built from GemRB.log variable lines plus an Exists() sweep; verified on a recorded scripted prisoner_free run.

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

## Done (2026-12-02)
- Variables and dialog pages come from GemRB.log, not polling: manual (and `--record`) runs set `DebugMode=4`, and `harness.py play_log` reads the variable writes/reads and the `DT<dialog>` trace writes from `run.log` after the run. Zero per-tick cost, every global/area variable, no name list needed. Why and limits: [Play-test harness](/testing/play-test-harness.md), "Recording manual play".
- Actors and areas: `DSHarness.TrackPlay` sweeps `Exists("DS<oid>")` over the build's creature names, 48 per tick, and emits `actor`/`area` events; each event is also logged as `[DSHarness]: ev <n>` so the report interleaves it with the log lines.
- `--record` / `"record": true` records a scripted run the same way; it is how this was verified without the user (see Verification).
- Not done: the replies listed are the source's, not trigger-filtered; LOCALS writes are summarised without owner (GemRB does not log it); the speaker is not shown.

## Verification (2026-12-02)
- `harness.py prisoner_free --record` (now `"record": true` in the scenario): PASS 6/6; the transcript shows `dialog G00503A3 opened`, pages s6/s128/s121/s98/s115 with the replies taken, `var GF027 0->1`, `L005F08 0->1`, `TW319 0->1`, then `actor DS318 removed`, `actor DS319 created`, `actor DS2603 created`, and the G0051982 talk after it; about 80 report lines for both views together.
- Without `--record` the report and cfg are unchanged (no DebugMode, 45 lines). `--all -j6`: 99/100; init_arm_sets fails alone too, also with main's DSHarness.py (noted in [init-arm-sets-flaky](/tasks/init-arm-sets-flaky.md)).
- The visible manual run is the user's: folded into [harness-manual-mode-user-check](/tasks/harness-manual-mode-user-check.md).

## Depends on
- [Harness: manual mode](/tasks/harness-manual-mode.md)
