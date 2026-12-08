---
type: task
title: 'DS2 dialogs: SET(flag, ASK_YES_NO()) gives no Yes/No choice (148 sites, 143 dialogs)'
description: 'dlgbuild turns IF(ASK_YES_NO()) into Yes / No replies, but not the form that stores the answer first, SET(lflag[0], ASK_YES_NO()) then IF(lflag[0]). That site is "assignment not expressible" and the later test is "assumed true", so the dialog runs the Yes branch with no choice.'
status: draft
task_state: done
verify: [ds2_ask_yes_no_set]
priority: 3
size: M
depends_on: []
touches: [tools/translate/dlgbuild.py, tests/scenarios/ds2_ask_yes_no_set.json]
tags: [ds2, translator, dialogs]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-07T18:30:00Z
---

# DS2 dialogs: SET(flag, ASK_YES_NO()) gives no Yes/No choice

**Opened (agent, 2026-12-07):** from [ds2-rg39-passage-facing](/tasks/ds2-rg39-passage-facing.md).

## What happens
`dlgbuild` handles a prompt whose answer is tested in place (`IF(ASK_YES_NO())`, `dlgbuild.py:1119`: 'Yes' / 'No'
replies). Many DS2 prompts store the answer first and test it later:

    SET(lflag[0], ASK_YES_NO())      -- "assignment not expressible"
    IF(lflag[0]) ...                 -- "lflag[0] holds a value the engine computed; assumed true"

The dialog therefore gets no replies and takes the Yes branch at once. Example: `S269C7B9` ("The passage descends
into the dark. Go down?", GPL 269@0x0229/0x023b) sends the party to D2RG3A with no question asked. In the DS2
Stage A output (2026-12-07) `grep -c "ASK_YES_NO" work/ds2/src/dlg/*.d` finds 148 such sites in 143 dialogs;
check DS1 as well.

## Do
- In `dlgbuild`, treat `SET(<local>, ASK_YES_NO())` like the in-place prompt: 'Yes' / 'No' replies, each of
  which continues with the local set to 1 or 0, so that the later `IF(<local>)` folds (or reads a GLOBAL that
  the reply sets).
- Report the `tools/todo_summary.py ds2` totals before and after, and spot-check a few of the 143 dialogs.

## Done when
`S269C7B9` offers Yes / No: Yes travels to D2RG3A, No closes the dialog. A scenario proves it, and the count of
"ASK_YES_NO ... assignment not expressible" sites drops to the ones that cannot be done, each listed with its reason.

## Result (Claude, 2026-12-07)
- `tools/translate/dlgbuild.py`: `yes_no_set(ins)` spots `SET(var, ASK_YES_NO())`; `_text_state` ends the page there, and `yes_no_trans(..., set_ins=)` gives 'Yes' / 'No' replies that each run that SET with the call replaced by 1 / 0 (`do_set`: a SetGlobal of the local and the value in the environment, so the later `IF(local)` folds) and go on after it.
- Translator sites (`tools/todo_summary.py`, group: ASK_YES_NO assignments): DS2 4560 -> 4450 (conditions assumed true 1168 -> 1100, assignment not expressible 988 -> 945); DS1 1579 -> 1577 (548 -> 547). `SET(..., ASK_YES_NO())` TODOs: DS2 136 -> 0, DS1 1 -> 0; none left that cannot be done. Not this form: 10 DS2 `IF(...)` tests "condition on command ASK_YES_NO" with no text state before them (unchanged).
- 136 DS2 dialogs gained Yes / No; spot-checked G2420001 ("Give it?", No -> s34), S0746149 ("Enter the tent?", Yes -> D2RG3B, No exits) and S2380E82 ("Leave the tunnels?", Yes -> D2RG01).
- `S269C7B9` is not in main's build: it only exists with the facing override that [ds2-rg39-passage-facing](/tasks/ds2-rg39-passage-facing.md) holds back (it depends on this task and adds its scenario). The proof uses the same form on a reachable prompt: scenario `ds2_ask_yes_no_set` (S245972F "Go down the hole?", D2RG37): No stays, Yes reaches D2RG36. `--prove`: main's game FAIL (2/3), this build PASS (3/3). Gates: DS2 13/13, DS1 14/14.
- Follow-up: [ds2-yuanti-infighting](/tasks/ds2-yuanti-infighting.md) (seen in that run). Concept: [Dialog translation](/translation/dialog-translation.md) "Stored answer".
