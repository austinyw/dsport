---
type: task
title: 'Trim kb.py --section output'
description: 'kb.py --section calls average 1645 tokens (max 6.9 k) and carried 8.8% of worker output since 2026-12-07; check whether the 80-line cap or section choice overshoots.'
status: draft
task_state: proposed
priority: 6
size: S
parent: kb-section-usage-check
touches: [tools/kb.py]
tags: [process, tokens]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-10T12:00:00Z
---

# Trim kb.py --section output

**Opened (agent, 2026-12-10):** from [kb-section-usage-check](/tasks/kb-section-usage-check.md).

## Why
`token_report.py --since 2026-12-07`: `PowerShell: tools/kb.py --section` is the top kind, 6.08 M carried (8.8%), in 68 calls averaging 1645 tokens and up to 6932. The READ FIRST commands work (workers use them), so each one's size now matters.

## Do
- List the largest `--section` calls (`token_report.py --calls`) and see why: the 80-line cap, long lines, a parent heading taken when a subsection would do, or `--bullets` on pitfalls.
- If one cause dominates, fix it (lower cap, a character cap, or point READ FIRST at the deepest heading).

## Done when
The cause is in the result, and either a fix is merged or the result says why the size is needed.
