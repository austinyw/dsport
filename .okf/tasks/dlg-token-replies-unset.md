---
type: task
title: 'DS1 dialogs: menu replies shown as tokens that may be unset'
description: 'After gap-cond-lflag-or-chain, DS1 has 11,226 menu replies whose text is an lstr token (main before it: 7,421). A token in a root state, or on a path where no SetToken ran, shows nothing.'
status: draft
task_state: done
parent: gap-cond-lflag-or-chain
priority: 4
size: M
depends_on: []
touches: [gemrb/override/instant.ids, tools/plain/dsrc.py, tools/dlg_token_audit.py, tests/scenarios/dlg_token_reply.json]
verify: [dlg_token_reply]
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

## Result
- Done (2026-12-15): Added `tools/dlg_token_audit.py` to audit DS1 and DS2 `.d` dialogs (plus calling `.baf` scripts) for `<LnnnSmm>` / `<GSnn>` reply tokens in root states and states whose paths never run `SetToken`. Both games have **0** root-state reply tokens (`ds1: root_reply_tokens=0, never_set=38, path_unset=196`; `ds2: root_reply_tokens=0, never_set=35, path_unset=1312`).
- Writing the live scenario `tests/scenarios/dlg_token_reply.json` (Notaku `DS264` in `D1RG07`, `G1570001 s11 -> s822` setting `SetToken("L157S00", @920)`) uncovered a live engine bug: `247 SetToken(S:Token*,I:STRREF*)` was missing from `gemrb/override/instant.ids` and `tools/plain/dsrc.py`'s `_INSTANT` regex, so transitions with `SetToken` compiled without `IE_DLG_IMMEDIATE` and ran *after* the target menu had already rendered literal `<L157S00>`. Added `SetToken` to both (`gemrb/override/instant.ids`, `tools/plain/dsrc.py`) and recorded the GemRB facts in `.okf/engine/gemrb-facts.md`.
- Proved `dlg_token_reply` (`--prove`: main FAIL, this build PASS); DS1 gate 15/15, DS2 gate 12/12.
