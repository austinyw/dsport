---
type: task
title: 'Recount guard doc-nudge follow-through after the firmer wording'
description: 'After about 30 more worker sessions, count source-area and pitfall nudges in transcripts and how many were followed by a Read of the named page, to see whether the firmer wording from docs-hook-nudges-adoption helped.'
status: draft
task_state: done
priority: 4
wait_runs: 30
wait_since: '2026-12-04 01:44:42'
size: S
depends_on: [/tasks/docs-hook-nudges-adoption.md]
touches: [tools/hooks/claude_guard.py]
tags: [workflow, docs, hooks, audit, claude-only]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-04T15:00:00Z
---

# Recount guard doc-nudge follow-through after the firmer wording

**Opened (docs-hook-nudges-adoption, 2026-12-04):** the first count found 4 source-area nudges in one session, 0 followed by a Read of the bundle page, and 0 pitfall nudges. The wording was made firmer ("Before reading more of this C++: Grep gemrb-facts.md ..., then Read the GemRB bundle page ...") and the once-per-session key became the bundle page.

**Deferred (2026-12-04):** a worker claimed this after only 3 sessions had run since the adoption merge (934d6a2, 2026-12-04 01:44). Added a `wait_runs: 30` gate from that time so the board holds it back until enough worker runs exist.

## Approach
1. Wait until about 30 worker sessions have run after 2026-12-04 (count `*.jsonl` under `~/.claude/projects/D--Downloads-gemrb-dsport*/` newer than the adoption merge). If there are fewer, put the task back to open and stop.
2. Find `"type":"hook_additional_context"` attachments whose content holds `Before reading more of this C++` or `Known pitfall that may match this failure` (skip sessions whose task file quotes these strings). For each, check the next 5 assistant tool calls for a Read / Grep of the named page, `gemrb-facts.md`, or the `pitfalls.md` line.
3. Record (fired, followed) per kind in this file. If the bundle page is still mostly ignored, decide whether the source nudge is worth its context cost: drop the bundle page and keep only the `gemrb-facts.md` hint, or keep it. If pitfall nudges still never fire, check one failing run by hand to see why.

## Result (2026-12-04)
77 transcripts newer than the adoption merge (`build/nudge_count.py` in the task worktree: next 5 tool calls after each `hook_additional_context` attachment; 4 hits from earlier claims of this audit, which quote the strings, excluded).
- **Source nudge:** fired 50, followed by a Read/Grep of the named GemRB bundle page 1 (2%), by a grep of `gemrb-facts.md` only 12 (24%). Most nudges came mid-dig in a `gemrb-wt/pr-*` or ship tree, where the next calls kept reading C++.
- **Pitfall nudge:** now fires (13, was 0), followed by a `pitfalls.md` read about 1 (8%): most came on a suite run whose failures the session already understood (flakes, its own WIP).
- **Decision:** the bundle page was dropped from the source nudge. It now says only "Grep gemrb-facts.md for the symbol or file", plus the dsport concept for `core/GameScript` (`CONCEPTS`), and shows once per session (once more per concept) instead of once per bundle page. Cheaper context, and the half that was followed is kept. The pitfall nudge is unchanged (it fires, and costs nothing on passing runs).

## Done when
- Counts are recorded and the keep/trim decision for the source nudge is made in `tools/hooks/claude_guard.py`, with `claude_guard.py --selftest` passing.
