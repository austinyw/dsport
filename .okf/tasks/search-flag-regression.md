---
type: task
title: 'search_flag fails on main: wrong state after "Goodbye." in Cragg''s body dialog'
description: 'Scenario search_flag fails every run since script-fresh-locals: trace var mismatch on S1686355 (s1 -> s421 on "Goodbye.").'
status: draft
task_state: done
priority: 1
size: M
depends_on: []
touches: [tools/translate/bafbuild.py, tests/scenarios/search_flag.json]
tags: [translation, scripts, regression, testing]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-11-28T12:00:00Z
---

# search_flag fails on main

## Goal
Make scenario `search_flag` pass again, fixing the translator if the fault is there, or the scenario if it no longer matches the corrected flow.

Result (2026-11-28): fixed by [outcast-dialog-explosion](/tasks/outcast-dialog-explosion.md) (73a66c8, the only translator merge since the failure was seen), no change here. Its immediate SetGlobal transitions and `stale_writes` rebuilt S1686355: "Goodbye." in s1 now goes unconditionally to s730 (before: s421). `search_flag` passes 3/3 alone and in `harness.py --all`.

Note (2026-11-28, outcast-dialog-explosion): `search_flag` passes since that task (in the full run and alone; S1686355 changed). Likely cause, unverified: the root transitions' fresh-locals resets (SetGlobal ... 0) were queued, so the next state's triggers saw the stale lflag[7] = 1; they are compiled IE_DLG_IMMEDIATE now and run first. Confirm (e.g. the DT trace of the passing run vs the failing one) and close.

## Context
- Seen first in ds1-party-chargen's baseline (2026-11-28), before any change of that task, and on every rerun since; also in creature-talk-and-use's full run (52/53, 2026-11-28). Not a timing flake.
- Symptom: expects 3/3, but "trace var mismatch" on Cragg's body dialog S1686355: "Goodbye." in s1 goes to s421, not the state the scenario expects.
- [Fresh locals in script handlers](/tasks/script-fresh-locals.md) changed this flow (handlers start with chunk locals at 0) and its Result says `search_flag` passed with the corrected flow; something merged after it broke the scenario again. Candidates: later merges into main that touch dialog/script translation (check `git log` after script-fresh-locals).
- The scenario was added by [RAND assignments](/tasks/rand-assignments.md) (SEARCH splits). [Scenario format](/testing/scenario-format.md); pitfalls in [Shared session notes](/project/resume.md).

## Approach
1. Read the failing run's report (`tools/harness.py search_flag`) and compare S1686355.d's s1 transitions with what the scenario expects.
2. Bisect the merges since script-fresh-locals (build + run search_flag) to find the change that broke it.
3. Decide: translation bug (fix the translator) or the scenario expects the old flow (update the scenario, say why in its `about`).

## Done when
`search_flag` passes, and `tools/harness.py --all` passes in full.
