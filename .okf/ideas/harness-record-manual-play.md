---
type: idea
title: 'Record manual play in the harness'
description: 'When the user plays by hand in a harness session, record dialogs, chosen replies, variable changes and area changes so the test leaves a transcript.'
status: draft
idea_state: accepted
tasks: [/tasks/harness-manual-mode.md, /tasks/harness-record-play.md, /tasks/harness-play-to-scenario.md]
tags: [tools]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-11-24T11:00:00Z
---

# Record manual play in the harness

The [Play-test harness](/testing/play-test-harness.md) logs only scripted steps. In the 2026-11-24 manual check of Semyon ([task](/tasks/semyon-offer-check.md)) the user freed the prisoner and talked to him again, but the run archive held only the `start`/`ready` events, so the result existed only in the user's report.

Wanted: a manual mode (e.g. `harness.py <scenario> --manual`) that
- keeps the game open with no steps (today an empty `steps` list quits at once; the workaround was a `{"wait": 3500000}` step),
- records every dialog opened, the replies offered and the one chosen, global/local variable changes, area changes, and actor creation/removal (CLONE/TRANSFORM) to events.jsonl,
- writes the same compact report as scripted runs when the window closes (including on Alt+F4),
- can turn the recorded session into a draft scenario JSON so a manual repro becomes a regression test.

## Tasks
- [Harness: manual mode](/tasks/harness-manual-mode.md)
- [Harness: record manual play](/tasks/harness-record-play.md)
- [Harness: turn a recorded session into a scenario](/tasks/harness-play-to-scenario.md)
