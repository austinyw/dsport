---
type: playbook
title: "Shared session notes"
description: "Open questions for the user, read at session start. Pitfalls are in pitfalls.md; per-session progress in each worktree's SESSION.md."
status: draft
tags: [workflow, tasks, resume]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-11-26T03:00:00Z
---

# Shared session notes

Read at session start (after `AGENTS.md`'s session loop, plus `CLAUDE.md` or `GEMINI.md` for your harness). Since 2026-11-26 every task runs in its own worktree via `tools/session.py`; where a session stopped is in that worktree's `SESSION.md` (gitignored), and an orphaned worktree is resumed by the next `session.py start`. Add to this file only in a task commit (a question for the user), never rewrite it whole: several branches merge into it. Pitfalls go to [Pitfalls](/project/pitfalls.md), which is searched when needed, not read at start.

## Questions for the user
- Area transitions (2026-11-28): confirm by ear/eye what DS1/DS2 show and play on a region change: [area-transition-confirm](/tasks/area-transition-confirm.md).
- Party-to-creature RANGE (2026-12-01): mirror globals in the creature's script, wait for an upstream NextTriggerObject fix, or leave ~65 bodies skipped: [range-party-distance](/tasks/range-party-distance.md). Pitfall: GemRB's `NextTriggerObject` does not change the Sender (it only swaps the next trigger's object parameter).
- Fullscreen window shrink (2026-12-01): it comes from WindowBlinds on this PC. Check with `gemrb.exe` excluded from WindowBlinds, then choose no PR, PR anyway, or own build only: [upstream-fullscreen-window-size](/tasks/upstream-fullscreen-window-size.md).
- DS2 sub-map regions (2026-12-06): 14+ DS2 regions pack 2–24 sub-maps onto one 128×98 canvas via `MAP_BORDER`/`OVERHEAD_MAP` (116+50 sites, 96 BMPs). Choose: keep one GemRB area per DS2 region (no-op 33/34, accept scrolling past room borders), split into ~90+ `.ARE` areas, or keep one area + file an upstream camera-clamp task: [ds2-sub-map-regions](/tasks/ds2-sub-map-regions.md).
