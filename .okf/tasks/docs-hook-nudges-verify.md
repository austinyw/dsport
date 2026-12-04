---
type: task
title: 'Check in worker transcripts that the guard doc nudges reach agents and get followed'
description: 'After docs-hook-nudges is merged, find worker runs where the GemRB-source or pitfalls nudge fired and see whether the agent opened the named page; tune the wording or mapping if not.'
status: draft
task_state: open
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
