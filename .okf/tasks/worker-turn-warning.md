---
type: task
title: 'Workers: tell headless sessions their turn count before the cap kills them'
description: 'claude -p --max-turns kills a session at the cap without telling it how many turns it used; warn it through the guard hook and raise the cap.'
status: draft
task_state: done
priority: 2
size: S
depends_on: []
touches: [tools/hooks/claude_guard.py, tools/workers.py, .claude/settings.json, .okf/project/task-workflow.md]
tags: [workflow, workers]
verify_none: worker tooling, no game or scenario change; proven by `claude_guard.py --selftest` and the hook run on a real 150-turn worker transcript
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-04T16:30:00Z
---

# Workers: tell headless sessions their turn count before the cap kills them

**Opened (user, 2026-12-04):** asked whether headless sessions know their turn count; they do not.

## Context
- `workers.py` runs `claude -p --max-turns 150`. The prompt names the cap, but nothing tells the session how many turns it has used. Three sessions were killed mid-call at 151 turns with no closing lines (summary.log `ERROR`): `pc-animation` (w3, 2026-12-02), `ds2-teleport-regions` (w4, 2026-12-03), `ds2-ward-door-stairs` (w1, 2026-12-04). The cap comment says finished tasks took up to 220 turns.

## Approach
- `claude_guard.py post` counts turns from the hook's `transcript_path`: assistant messages with a `tool_use` block, distinct by message id (parallel calls in one message count once). On the w1 transcript this gives 150, matching its `num_turns` 151. Read incrementally (offset kept in `%TEMP%/claude_guard/<session>.turns.json`).
- Active only when `CLAUDE_HEADLESS_WORKER=1` and `CLAUDE_WORKER_MAX_TURNS` is set (workers.py sets both, plus `CLAUDE_WORKER_ROLE`). Notes at 40 left (wrap up) and 15 left (worker: finish if done, else SESSION.md + `session.py park` + `outcome: parked`; verifier: closing lines now), each once per session.
- settings.json: a second PostToolUse entry for `Read|Edit|Write|Grep|Glob` that exits at once outside a worker, so interactive sessions start no extra Python.
- `MAX_TURNS` 150 -> 220; the prompt allows `parked` when the turns run out.

## Done when
- `claude_guard.py --selftest` passes (count, incremental count, half-written line, thresholds, role text, non-worker silence), and the hook on the real w1 transcript emits the worker / verifier notes at cap 160 and 185 and nothing outside a worker.

## Outcome (agent, 2026-12-04)
- Done as above. Selftest ok; real transcript: 150 turns counted, all four notes fire, a non-worker gets none.
