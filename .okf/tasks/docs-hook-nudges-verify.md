---
type: task
title: 'Check in worker transcripts that the guard doc nudges reach agents and get followed'
description: 'After docs-hook-nudges is merged, find worker runs where the GemRB-source or pitfalls nudge fired and see whether the agent opened the named page; tune the wording or mapping if not.'
status: draft
task_state: done
priority: 3
size: S
depends_on: [/tasks/docs-hook-nudges.md]
touches: [tools/hooks/claude_guard.py]
tags: [workflow, docs, hooks, audit, claude-only]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-04T12:00:00Z
---

# Check in worker transcripts that the guard doc nudges reach agents and get followed

**Opened (docs-hook-nudges, 2026-12-04):** the unattended worker that built the nudges could not run a nested `claude -p` (denied by the auto-mode classifier, see pitfalls.md), and a session's hooks come from the checkout it started in, so the live check waits for worker runs after the merge.

## Approach
1. Wait until a few workers have run on main with the new `.claude/settings.json` (Read|Grep|Glob pre hook, PostToolUseFailure hook).
2. In the session transcripts (`~/.claude/projects/D--Downloads-gemrb-dsport*/*.jsonl`), find hook attachments containing `GemRB bundle page for this area` or `Known pitfall that may match this failure`, and check the next few tool calls for a Read of the named page / pitfalls line.
3. If the context never shows up: check the hook output shape against the Claude Code hooks reference (PreToolUse `hookSpecificOutput.additionalContext` without `permissionDecision`). If it shows up but is ignored: make the wording firmer or the mapping (`AREA_PAGES`, `CORE_FILES`) more precise. Record the counts in the task result.

## Done when
- One real worker run's transcript shows a nudge followed by the agent opening the named page, or the task records why not and what changed.

## Result (2026-12-04, unattended worker, session be2ecb94)
- **Organic hits so far: 0.** No session transcript since the merge (2026-12-04 06:37 UTC) holds a `hook_additional_context` attachment with either nudge; the only text matches were the docs-hook-nudges session writing the code. Organic follow rate goes to [docs-hook-nudges-adoption](/tasks/docs-hook-nudges-adoption.md).
- **Live check in this worker run (started on main with the new settings):**
  - Source nudge: `Read D:/Downloads/gemrb/gemrb/gemrb/core/PathFinder.cpp` gave `PreToolUse:Read hook additional context: GemRB bundle page for this area: D:/Downloads/gemrb/gemrb/.okf/subsystems/pathfinding.md ...`. Stored in the transcript as `{"type": "attachment", "attachment": {"type": "hook_additional_context", "hookName": "PreToolUse:Read", "content": [...]}}`, which is what an audit should grep for. The output shape (`additionalContext` without `permissionDecision`) works.
  - Pitfalls nudge: a failing PowerShell call whose command names `harness.py` and prints `FAIL prisoner_free: timeout waiting for dialog` gave `PostToolUseFailure:PowerShell hook additional context` with pitfalls.md:22, :34 and :45. The worker then opened pitfalls.md:22 (the rerun-first entry). The nudge was followed.
  - A real `harness.py` call on a missing scenario (`FileNotFoundError`) got no nudge. That is correct: pitfalls.md has no entry for this error.
- **Gap fixed:** workers are told to send long output to a file and read its tail (`*> build/h.log`, `> build/build.log`). The post hook saw only console output, so a redirected failing run never got a nudge. `claude_guard.py post` now also reads the last 200 lines of any file a harness / build command redirects into (`>`, `>>`, `*>`, `N>`, `Tee-Object`, `tee`; skips `$null`, `/dev/null` and missing files). Selftest covers this. A simulated PostToolUse payload with `*> build/h2.log` returned the three prisoner_free pitfalls.
- **Same gap, not fixed:** a `| Select-Object -Last N` that cuts off the `FAIL` / `error:` lines also hides them from the hook (seen with argparse's usage text). harness `--all` prints its `FAIL name: reason` block last, so `-Last 20` keeps it.
