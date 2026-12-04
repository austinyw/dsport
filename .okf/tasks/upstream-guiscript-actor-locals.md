---
type: task
title: 'Upstream idea: a GUIScript API to read an actor''s LOCALS by script name'
description: 'The harness finds a speaker by probing global IDs (one "Runtime Error:" log line per non-actor id) because no GUIScript call looks an actor up by script name or reads its variables; ask whether to propose one upstream.'
status: draft
task_state: done
priority: 9
size: S
depends_on: [/tasks/harness-speaker-locals.md]
touches: []
tags: [harness, upstream, needs-user]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-03T13:30:00Z
---

# Upstream idea: a GUIScript API to read an actor's LOCALS by script name

**Decision (user, 2026-12-04): no.** No upstream PR: the id probe works and only adds `Runtime Error` lines to GemRB.log. If the noise ever gets in the way, filter those lines out of the harness reports locally.

## Goal
Decide whether to propose a GemRB change so the harness can read a speaker's LOCALS without probing ids.

## Context
- [harness-speaker-locals](/tasks/harness-speaker-locals.md) and [Play-test harness](/testing/play-test-harness.md) "Speaker LOCALS in page predictions": `SpeakerID` probes global IDs from 10001 with `GetPlayerName(id, 2)`; each non-actor id logs `[GUIScript/ERROR]: Runtime Error:` (70 lines in `mind_field_read`). It works; this is only log noise.
- Possible upstream shapes: `GemRB.CheckVar(name, context, globalID)` (an optional sender), or a lookup of an actor's global ID by script name in the current area. Never modify GemRB locally ([Working rules](/project/working-rules.md)).

## Question for the user
Worth an upstream PR (two tasks per PR: work + `-submit`), or is the probe noise acceptable? If yes, file the work task.

## Done when
The user has decided; a yes becomes an upstream work task.
