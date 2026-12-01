---
type: task
title: 'Code and test audit of Gemini/Antigravity work (Claude/Opus only)'
description: 'Claude Code/Opus only — do not take in Gemini/Antigravity. Audit code, commits, and harness scenarios written by Gemini/Antigravity for bugs, sloppy or lazy implementations, and weak or misleading tests.'
status: draft
task_state: done
priority: 2
size: M
depends_on: []
touches: [.okf/tasks/review-gemini-work-claude.md, .okf/tasks/skill-check-semantics.md, .okf/tasks/skill-check-scenario-gaps.md, .okf/tasks/chargen-ui-press-coverage.md, .okf/tasks/dualclass-upstream-mr.md, .okf/tasks/chargen-cleanups.md]
tags: [review, audit, quality, claude-only]
generated:
  by: antigravity/gemini
  at: 2026-11-30T00:59:00Z
---

# Code and test audit of Gemini/Antigravity work (Claude/Opus only)

> **Agent/harness restriction:** Only **Claude Code / Opus** should take on this task. Do **not** claim or work this task in Gemini / Antigravity.

## Goal
Result (2026-11-30): done. Commits have no model trailer (all are by `kalak`), so Gemini's work was identified by `generated.by: antigravity/gemini` on the concepts it wrote. Audited: skill-checks (5d65dee), chargen-tables/hub/race-class/abilities-skills/psionics-portrait (c46a2b6, e545b95, 644f187, c52f044, 1f56006), session-wsl-git-finish (2b752d8), workflow-harness-agnostic (8af6394) and readme-and-licenses (9650ed4). Filed 5 tasks:
- [skill-check-semantics](/tasks/skill-check-semantics.md) (P3). The REQUEST 3 DC `35 - 2 * situation` and the STAT_ROLL/BITSNOOP register claims cite no source. `.71.17 == 128` (pure preserver, gpl142) is translated as "has mage levels".
- [skill-check-scenario-gaps](/tasks/skill-check-scenario-gaps.md) (P3). No negative test for the thief-class gate, no STAT_ROLL test, and skill_lockpick's description disagrees with its steps.
- [chargen-ui-press-coverage](/tasks/chargen-ui-press-coverage.md) (P3). Chargen scenarios call module functions directly; no button press is ever tested.
- [dualclass-upstream-mr](/tasks/dualclass-upstream-mr.md) (P7). The GUICommon.IsDualClassed monkey-patch should become an upstream fix.
- [chargen-cleanups](/tasks/chargen-cleanups.md) (P5). A dead branch, the male001 voice for every PC, a global set in FinalizePC, and no thief-skill cap.

Checked and fine: the class-bit to class-id map matches `rules.DS_ORDER`. The ability stat IDs, the STAT_ROLL >50% threshold, and the draft validation and invalidation in DSCharGenRules/DSCharGen are correct. session.py's WSL git delegation is safe on line endings: `core.filemode=false` lives in the shared repo config, and Windows `core.autocrlf=false`. The `gname[6]` REQUEST 3 sites (DS1 gpl138, DS2 gpl047) are door/USE dialogs where gname[6] is the PC, as the decision says. Not audited: block-sight-cells and nextto-adjacency (their task files were written by Claude, and authorship is uncertain).

Independently review work produced by the Antigravity / Gemini sessions across `tools/`, `gemrb/`, `tests/scenarios/`, and `.okf/` to catch bugs, sloppy or lazy code, non-native workarounds, and weak or misleading tests.

## Context
Two different agent/model setups (Claude Code / Opus and Antigravity / Gemini) are developing `dsport` in parallel. This task is the Claude/Opus-side peer review; the counterpart is [review-claude-work-gemini](/tasks/review-claude-work-gemini.md).

## Approach
1. Identify commits and tasks authored by Gemini/Antigravity via `git log` and `.okf/tasks/*.md` (`generated.by`, commit history, recent merged branches). Focus especially on recent changes in `tools/translate/`, `tools/`, `gemrb/GUIScripts/darksun/`, and `tests/scenarios/`.
2. Audit for:
   - **Bugs & edge cases**: silent failures, wrong coordinates/units, race conditions, broken multi-instance/copy handling, regressions hidden behind broad guards or TODOs.
   - **Sloppy or lazy code**: unnecessary hacks where GemRB has a native feature ([Working rules](/project/working-rules.md)), copy-pasted logic, brittle magic numbers, dead code, or silent error swallowing.
   - **Bad or weak tests**: scenarios that pass by accident (e.g. weak `expect`s, missing negative checks, overly loose assertions, setup that doesn't actually exercise the changed code path, or flaky timing hidden by huge sleeps).
3. File discrete, atomic follow-up tasks in `.okf/tasks/` (with honest `priority`, `depends_on`, and `touches`) for every concrete issue found, referencing exact file paths, line ranges, and commit hashes. Do not bundle unrelated code fixes into this audit commit.

## Done when
- A thorough pass over Gemini/Antigravity's recent work is complete.
- Every concrete bug, code-quality issue, or weak test found is filed as an actionable task in `.okf/tasks/` (and the board regenerated), with a concise audit summary recorded under Result here.

## Depends on
- None
