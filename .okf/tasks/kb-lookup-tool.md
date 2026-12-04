---
type: task
title: 'tools/kb.py: one cheap command that searches every doc source'
description: 'A lookup script over both OKF bundles, GemRB doc/en and pitfalls.md that prints the best hits as path:line snippets in under 40 lines, so a doc lookup costs less than grepping source.'
status: draft
task_state: done
priority: 2
size: S
depends_on: []
touches: [tools/kb.py, tools/workers.py, AGENTS.md]
tags: [workflow, docs, audit]
generated:
  by: claude-code/claude-fable-5-2
  at: 2026-12-04T07:20:00Z
---

# tools/kb.py: one cheap command that searches every doc source

**Opened (user request, 2026-12-04):** from [docs-lookup-tasks](/tasks/docs-lookup-tasks.md).

**Result (2026-12-04):** `tools/kb.py` done; named in AGENTS.md's token-use must and workers.py rule 7. Ranking weights words by idf (a rare word like `GiveItemCreate` outranks `dead`/`actor`) and picks the snippet line the same way; a pitfalls bullet shows only when it carries at least half the top hit's weight. Measured: the three Done-when queries hit 2-4 sources each in 18-26 lines, about 0.1 s; a missing GemRB bundle prints one `note:` line and exits 0. Importable: `search`, `render`, `task_words` (for [start-read-first](/tasks/start-read-first.md), [docs-hook-nudges](/tasks/docs-hook-nudges.md)). GemRB's docs/en has no action reference (no `GiveItemCreate`), so action lookups still end in the dsport bundle or source.

## Context
Measured over the 223 worker runs that finished a task (2026-12-01..04, tool calls matched by path): GemRB bundle `D:/Downloads/gemrb/gemrb/.okf` opened in 0 runs; `pitfalls.md` in effectively 0 although the worker prompt names it; GemRB `doc/en` or `gemrb-reference.md` in 11 (4%); GemRB C++ source in 112 (50%, 1,381 calls); dsport's own concepts in 200 (89%), because task files link to them. Agents read what is put in front of them and do not go looking.

## Approach
- `tools/kb.py "<words>" [--src dsport|gemrb|doc|pitfalls] [-n N]`: search `.okf/` of this checkout (tasks excluded unless `--tasks`), the GemRB bundle (`paths` gets its location; skip quietly when the folder is absent, the port must work without it), `D:/Downloads/gemrb/gemrb-wt/ship/gemrb/docs/en` (the old `D:/Downloads/gemrb/doc/en` does not exist), and `.okf/project/pitfalls.md`.
- Rank: all words in a title or description first, then heading hits, then body hits by count; pitfalls entries always shown when they match. Output per hit: source tag, `path:line`, the heading, one snippet line. At most 40 lines total, ASCII, no colour.
- `kb.py --for-task <slug>`: the same search driven by the task's title, tags and `touches` (the matcher [start-read-first](/tasks/start-read-first.md) and [docs-hook-nudges](/tasks/docs-hook-nudges.md) reuse). Keep the matcher importable.
- Name it in AGENTS.md's token-use must and in workers.py's prompt rule 7, next to `pydef.py`: "before reading GemRB source or debugging a failure, `tools/kb.py <words>`".
- No index file, no embeddings: plain scanning is fast enough for a few hundred markdown files.

## Done when
- `kb.py "GiveItemCreate dead actor"`, `kb.py "rng seed"` and `kb.py "cache directory"` each print relevant hits from at least two sources in under 40 lines and under 2 s.
- It exits 0 with a one-line note when the GemRB bundle folder is missing.
