---
type: task
title: 'Trim kb.py --section output'
description: 'kb.py --section calls average 1645 tokens (max 6.9 k) and carried 8.8% of worker output since 2026-12-07; check whether the 80-line cap or section choice overshoots.'
status: draft
task_state: done
priority: 6
size: S
parent: kb-section-usage-check
touches: [tools/kb.py]
verify_none: kb.py is a docs reader, not a build input or GemRB-run tool; kb.py --selftest checks the char cap (char cap, char cap keeps one whole line)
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

## Result (2026-12-11)
**Result:** cause found and fixed: long lines, not the 80-line cap. Scanned every `kb.py --section` call in `work/worker-logs/*.jsonl` (380 calls, avg 1515 tokens): only 13 results hit the 80-line cap, and only 4 later calls followed a `more:` line. The heavy ones are short sections of paragraph-per-line pages (translator-internals.md:115/116 "Variables and objects": 54-59 lines, longest line 2676 chars, ~6.7 k tokens; creature-spell-sets.md / psionics.md: longest line 3987 chars). Simulated character caps on the logged outputs: 3000 chars -> 56% of the tokens, 4000 -> 62%, 6000 -> 73%, 8000 -> 81%.
- Fix: `SECTION_CHARS = 6000` in `tools/kb.py`: `--section` now stops at 80 lines or 6000 characters, whichever comes first, always whole lines (at least one), with the usual `more:` line to continue. `--bullets` output is unchanged. Check: `kb.py --section .okf/translation/translator-internals.md:80` prints 5400 chars and `more: ...:89 (27 more lines in this section)` (was the whole ~26 k-char section). Expected saving ~27% of `--section` tokens.
- `kb.py --selftest`: the new `char cap` and `char cap keeps one whole line` checks pass; the one FAIL (`old ui-journal-window words: no facts bullet`, got 0.469) fails the same way on main's kb.py, unrelated to `section`: filed as kb-selftest-ui-journal-fail.
