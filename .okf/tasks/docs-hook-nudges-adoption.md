---
type: task
title: 'Count how often organic worker runs follow the guard doc nudges'
description: 'After a week of worker runs, count hook_additional_context nudges in transcripts and how many were followed by a Read of the named page; tune the wording if most are ignored.'
status: draft
task_state: ready
priority: 4
size: S
depends_on: [/tasks/docs-hook-nudges-verify.md]
touches: [tools/hooks/claude_guard.py]
tags: [workflow, docs, hooks, audit, claude-only]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-04T13:00:00Z
---

# Count how often organic worker runs follow the guard doc nudges

**Opened (docs-hook-nudges-verify, 2026-12-04):** the live check showed both nudges arrive and can be followed, but no worker run had hit one on its own yet (0 attachments in transcripts since the merge).

## Approach
1. Once workers have run for a while (about 20 or more sessions after 2026-12-04), scan `~/.claude/projects/D--Downloads-gemrb-dsport*/*.jsonl` for lines with `"type": "hook_additional_context"` whose `content` holds `GemRB bundle page for this area` or `Known pitfall that may match this failure`. Skip session be2ecb94 (the verify run that set them off on purpose).
2. For each one, check the next 5 assistant tool calls for a Read / Grep of the named page or `pitfalls.md` line.
3. Record the counts (fired, followed) per nudge kind here. If fewer than half are followed, make the wording firmer (for example "Read X before the C++") or tighten `AREA_PAGES` / `CORE_FILES` where the page did not fit the file.
4. Also check whether a run ever cut its `FAIL` lines with `| Select-Object -Last N` so the nudge could not fire (see the verify task's result). If that happens, either tell workers in the prompt to keep the FAIL lines or have the hook rerun `kb` on the harness report under `build/harness/runs/`.

## Done when
- Counts are recorded and any wording or mapping change they call for is made, with `claude_guard.py --selftest` passing.
