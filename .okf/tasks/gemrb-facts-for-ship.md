---
type: task
title: 'GemRB facts learned from source are written down, marked for 0.9.5'
description: 'The GemRB bundle describes upstream master and stays map-level; record what workers dig out of the 0.9.5 source in dsport engine concepts, and mark which bundle pages hold for our binary.'
status: draft
task_state: done
priority: 2
size: M
depends_on: [/tasks/gemrb-bundle-links.md]
touches: [.okf/engine, .okf/reference/gemrb-reference.md, AGENTS.md]
tags: [docs, okf, audit]
generated:
  by: claude-code/claude-fable-5-2
  at: 2026-12-04T07:20:00Z
---

# GemRB facts learned from source are written down, marked for 0.9.5

**Opened (user request, 2026-12-04):** from [docs-lookup-tasks](/tasks/docs-lookup-tasks.md).

## Context
Measured over the 223 worker runs that finished a task (2026-12-01..04, tool calls matched by path): GemRB bundle `D:/Downloads/gemrb/gemrb/.okf` opened in 0 runs; `pitfalls.md` in effectively 0 although the worker prompt names it; GemRB `doc/en` or `gemrb-reference.md` in 11 (4%); GemRB C++ source in 112 (50%, 1,381 calls); dsport's own concepts in 200 (89%), because task files link to them. Agents read what is put in front of them and do not go looking.
- The questions workers take to the source are specific ("what does GiveItemCreate do with a dead actor", "does NextTriggerObject change the Sender"), and half of all runs re-derive such answers from C++. Some answers already sit in task files and `pitfalls.md`, where nobody finds them.
- The GemRB bundle (31 files) was written on the clone's `master`; our binary is 0.9.5 (`ship` worktree). It is untracked in the GemRB clone. GemRB is not ours: this task does not edit the clone or its bundle.

## Approach
1. `.okf/engine/gemrb-facts.md` (split by subsystem when it grows): one entry per fact, each with the question it answers, the answer, `file:line` in the `ship` worktree, the date, and "also true on master: yes/no/unchecked". Short entries, searchable by the action, trigger or function name.
2. Seed it by harvesting: grep done task files and `pitfalls.md` for GemRB behaviour statements (start with the tasks tagged engine, upstream, harness) and move or copy them in with their source line re-checked. Do not copy a claim whose source line cannot be found: list it under "unverified".
3. In the engine index table from [gemrb-bundle-links](/tasks/gemrb-bundle-links.md), add a column: bundle page holds for 0.9.5 (yes / differs: see fact / unchecked). Check the pages the port leans on first: GameScript, GUIScript, file formats, gemrb.ini flags.
4. AGENTS.md session loop step 2 ("write what you learned into the relevant concept"): name this file for GemRB behaviour, with the `file:line` requirement.
5. The user decides separately whether the GemRB bundle itself should be corrected or regenerated on `ship`: file that as `needs-user` only if step 3 finds pages that are wrong for 0.9.5.

## Done when
`gemrb-facts.md` holds at least 30 source-checked entries harvested from existing tasks and pitfalls, `tools/kb.py` finds them by function name, and the four leaned-on bundle areas are marked for 0.9.5.

## Result
Done 2026-12-04: [GemRB facts](/engine/gemrb-facts.md) holds 41 entries checked in the ship source (each with `file:line` and a master marker, all but 3 also confirmed on master), 4 unverified claims listed apart, and a "Bundle pages on 0.9.5" section: guiscript, file formats and ini flags hold; gamescript differs only in the action signature (`Action*` vs master's `Holder<Action>`), so no needs-user task for correcting the bundle. The side map has a "bundle holds for 0.9.5" column; AGENTS.md step 2 names the file. Found on the way: `RandomNum` does not re-roll per evaluation (one value per script pass), corrected in [GemRB reference](/reference/gemrb-reference.md). `tools/kb.py` does not exist yet ([kb-lookup-tool](/tasks/kb-lookup-tool.md), open); every entry carries its function name, so Grep finds it now.
