---
type: task
title: 'Psionics: use a power from the action bar, with its PSP cost shown'
description: 'Players need a way to use a PCs psionic powers in play: a BG2-style innate/special-abilities button listing the powers with their PSP cost, greyed when the PSPs are short.'
status: draft
task_state: done
priority: 5
size: M
depends_on: [/tasks/psionics-psp-pool.md]
touches: [gemrb/GUIScripts/darksun, tests/scenarios]
tags: [ds1, ui, psionics]
verify: [psionics_use_ui, ui_action_bar, thief_stealth_backstab, psionics_psp_pool]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-05T13:00:00Z
---

# Psionics: use a power from the action bar, with its PSP cost shown

**Opened (user, 2026-12-05):** split from the epic [phase-4-rules-ui](/tasks/phase-4-rules-ui.md) when the user asked to break every epic into real tasks; priority set by the agent.

## Goal
A player can pick and use any power the selected PC knows, sees its cost and the PC's current PSPs, and cannot pick one it cannot pay for.

## Do
- Reuse GemRB's innate-spell (special abilities) action button, or a dedicated Psionics button if the action bar layout ([ui-action-bar](/tasks/ui-action-bar.md)) gives one; show cost and current/max PSPs.
- A scenario presses the button, picks a power and targets a creature through the real UI (press and click steps, no helper).

## Done when
The scenario passes through the real buttons; all scenarios pass.

## Result
Done 2026-12-12: the special-abilities chooser (`DSActionBar.Abilities`) shows "PSP cur/max", each power's cost on its icon and in its tooltip, and the powers the pool cannot pay as disabled buttons. Scenario `psionics_use_ui` presses the bar button, picks Ego Whip and clicks the drummer: it is cast and the pool pays (prove: main FAIL, branch PASS). Docs: `.okf/gameplay/psionics.md` "Using a power in play".
