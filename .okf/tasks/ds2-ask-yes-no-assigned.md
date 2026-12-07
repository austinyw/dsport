---
type: task
title: 'DS2 dialogs: SET(flag, ASK_YES_NO()) gives no Yes/No choice (148 sites, 143 dialogs)'
description: 'dlgbuild turns IF(ASK_YES_NO()) into Yes / No replies, but not the form that stores the answer first, SET(lflag[0], ASK_YES_NO()) then IF(lflag[0]). That site is "assignment not expressible" and the later test is "assumed true", so the dialog runs the Yes branch with no choice.'
status: draft
task_state: open
priority: 3
size: M
depends_on: []
touches: [tools/translate/dlgbuild.py]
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
