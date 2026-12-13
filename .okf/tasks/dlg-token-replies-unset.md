---
type: task
title: 'DS1 dialogs: menu replies shown as tokens that may be unset'
description: 'After gap-cond-lflag-or-chain, DS1 has 11,226 menu replies whose text is an lstr token (main before it: 7,421). A token in a root state, or on a path where no SetToken ran, shows nothing.'
status: draft
task_state: proposed
parent: gap-cond-lflag-or-chain
priority: 4
size: M
depends_on: []
touches: [tools/translate/dlgbuild.py, tools/translate/core.py]
tags: [translation, ds1, dialog]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-12T23:40:00Z
---

# Menu replies shown as possibly unset tokens

**Opened (agent, 2026-12-12):** from [gap-cond-lflag-or-chain](/tasks/gap-cond-lflag-or-chain.md).

## Context
- Translating flag OR-chains made the dialog builder explore both sides of each chain, which widened more paths: menu replies whose `lstr` the path no longer knows became `<LnnnSmm>` tokens (count of `// <L...S..>` reply comments in `work/ds1/src/dlg/*.d`: 7,421 on main → 16,417).
- `core.LOCAL_STR_CONST` (an lstr its chunk copies only one constant into) brought it back to 11,226 and fixed Churrr's root menu (G1160025 s21 'See you later.', scenario `range_local_var`).
- The rest are lstr with several values. In a root state (or any state reached without a SetToken for that token in the same talk) GemRB shows the token unset.

## Why
A reply with no text is a visible bug, and it can be on the first talk with an NPC.

## Approach
1. A check in `tools/` that lists reply tokens in root states (and states whose every incoming path lacks the SetToken), DS1 and DS2.
2. Fix by keeping the string in the state key (no widening of strings that feed a MENU), or SetToken in the state's entry.

## Done when
The check lists no root-state reply token; a scenario on one such reply.
