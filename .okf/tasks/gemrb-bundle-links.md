---
type: task
title: 'Link GemRB bundle pages from dsport concepts and task templates'
description: 'dsport concepts are read in 89% of runs because tasks link them; link the matching GemRB bundle and doc/en pages from those concepts so the same path leads there.'
status: draft
task_state: done
priority: 2
size: S
depends_on: []
touches: [.okf/engine, .okf/reference/gemrb-reference.md, .okf/translation, AGENTS.md]
tags: [docs, okf, audit]
generated:
  by: claude-code/claude-fable-5-2
  at: 2026-12-04T07:20:00Z
---

# Link GemRB bundle pages from dsport concepts and task templates

**Opened (user request, 2026-12-04):** from [docs-lookup-tasks](/tasks/docs-lookup-tasks.md).

## Context
Measured over the 223 worker runs that finished a task (2026-12-01..04, tool calls matched by path): GemRB bundle `D:/Downloads/gemrb/gemrb/.okf` opened in 0 runs; `pitfalls.md` in effectively 0 although the worker prompt names it; GemRB `doc/en` or `gemrb-reference.md` in 11 (4%); GemRB C++ source in 112 (50%, 1,381 calls); dsport's own concepts in 200 (89%), because task files link to them. Agents read what is put in front of them and do not go looking. The only pointer to the GemRB bundle is one paragraph at line 20 of `.okf/reference/gemrb-reference.md`; AGENTS.md, CLAUDE.md and the worker prompt do not mention it.

## Approach
- For each concept in `.okf/engine/` and the engine-facing ones in `.okf/translation/`, `.okf/conversion/` and `.okf/testing/`: add a short "GemRB side" line with the bundle page(s) and `doc/en` file that cover the same subsystem (absolute paths, since they live outside this repo; say so once in the bundle's conventions so validators do not flag them).
- `.okf/engine/index.md` gets a table: subsystem -> dsport concept -> GemRB bundle page -> `doc/en` file -> source folder in the `ship` worktree. This is also the map [docs-hook-nudges](/tasks/docs-hook-nudges.md) uses: keep it machine-readable (one row per line).
- AGENTS.md Musts, in the "GemRB is not ours" bullet: one clause naming the bundle and `tools/kb.py` as the first stop before GemRB source.
- Task-filing rule in task-workflow.md: a task about engine behaviour lists the page in `reads:`.

## Done when
Every engine concept has its GemRB-side line, the index table exists and `okf:validate` passes (or its one new exception is documented).

## Result (2026-12-04)
- 24 concepts (all of `engine/`, and the engine-facing ones in `translation/`, `conversion/`, `testing/`) got a `**GemRB side:**` line under the title: bundle page(s), `doc/en` file(s), `ship` source paths, as absolute code spans (every path checked to exist). Skipped as DS-only: `gpl-semantics`, `gff-container-format`, `region-conversion-results`, `dialog-verification-tools`, `scenario-format`.
- `.okf/engine/index.md` has the "GemRB side map" table, one row per line (cells `;`-separated, relative to the three roots named above it), for [docs-hook-nudges](/tasks/docs-hook-nudges.md).
- The absolute-path convention is stated once in [GemRB reference](/reference/gemrb-reference.md); as code spans they are not links, so `okf:validate` passes with no exception (695 concepts, conformant).
- Found and fixed: `gemrb-reference.md` (and `kb-lookup-tool`) gave `doc/en` as `D:/Downloads/gemrb/doc/en`, which does not exist; it is `D:/Downloads/gemrb/gemrb-wt/ship/gemrb/docs/en`.
- AGENTS.md "GemRB is not ours" bullet names the bundle and the map (and `tools/kb.py` once [kb-lookup-tool](/tasks/kb-lookup-tool.md) lands, since it does not exist yet). task-workflow.md's field table documents the optional `reads` field ([start-read-first](/tasks/start-read-first.md) will make `start` print it).
