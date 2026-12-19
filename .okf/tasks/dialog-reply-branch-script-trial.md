---
type: task
title: 'Dialogs: trial running a reply''s branching GPL in a script instead of one transition per branch combination'
description: 'A one-line yes/no prompt (DS2 caravan from Tyr) becomes 3,425 transitions and 11 MB because a dialog reply cannot branch; try a reply that sets one variable and a script that runs the branches as independent blocks, on four prompts, and report size, time and behaviour.'
status: draft
task_state: open
parent: workflow-improvement-plan
priority: 1
size: M
depends_on: []
touches: [tools/translate/dlgbuild.py, tools/translate/bafbuild.py, tests/scenarios]
tags: [build-speed, translator]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-19T03:00:00Z
---

# Dialogs: trial moving a reply's branching into a script

**Why:** after a reply, the original runs a GPL routine that tests quest state as it goes. A GemRB reply has one trigger list and one fixed action list, so the translator writes one transition per combination of those tests (`yes_no_trans`). Counted 2026-12-19 in main's output:

| Dialog | Speech lines | Conditions tested both ways | Transitions | Size |
|---|---|---|---|---|
| DS2 `S137850D` "A caravan is ready to leave Tyr. Do you go?" | 1 | 17 | 3,425 | 11 MB (×3 copies) |
| DS2 `S096…` "Leave the underdark?" | 1 | | 3,599 | 8 MB |
| DS2 `S2383027` "Enter the tunnel?" | 5 | 48 | 3,920 | 16 MB |
| DS2 `S0090707` "<CHARNAME> falls" | 3 | | 4,352 | 9 MB |
| DS1 `S125D1D1` "Please, there is no time to waste!…" | 14 | 20 | 15,586 | 57 MB |
| DS1 `G1200001` | 67 | 59 | 47,313 | 169 MB |

Profiled on DS2 region 32, 820 of 925 s of `DialogBuilder.build` is under `yes_no_trans`. Scripts had the same fan-out until [ds2-bafbuild-sequential-if-unroll](/tasks/ds2-bafbuild-sequential-if-unroll.md) wrote runs of independent IFs as `Continue()` side blocks (one BCS 4.1 MB -> 45 KB).

## Do (trial only)
- For the four DS2 prompts above (caravan, underdark exit, tunnel, `<CHARNAME> falls`): the reply sets one variable; a script (area or a dedicated one) runs the branches as independent blocks, using bafbuild's side-block form, and clears the variable.
- Behaviour: harness scenarios that answer each prompt and check the resulting state (party moved, the right creatures deactivated/activated, globals, the fade) on main and on the trial; state must match. Note any tick of delay between the dialog closing and the actions.
- Commit after each step that works, so a capped or stopped session resumes from it.

## Done when
- Size, transition count and per-dialog build time before/after for the four prompts in the Result.
- The new scenarios pass on the trial and their checks match main's behaviour; both suites pass (or fail only as main's baseline does).
- A recommendation: apply everywhere, apply only to some pattern, or not; and the follow-up filed as **proposed** (not open) for the user to promote. The full rollout is not part of this task.
