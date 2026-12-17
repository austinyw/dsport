---
type: architecture
title: "Dialog translation"
description: "Turning GPL talk handlers and script-started dialogs into DLG state machines through plaintext .d sources."
status: draft
tags: [dialog, dlg, translator]
generated:
  by: okf-backfill/0.12.0
  at: 2026-11-24T08:00:00Z
sources:
  - id: session-a8a6b7a9-76f6-4076-859e-9e21fd04e81d.jsonl-1733
    resource: session:a8a6b7a9-76f6-4076-859e-9e21fd04e81d.jsonl:1733
    last_modified: 2026-11-23T17:28:52Z
  - id: git-cdefbc4c26f72646f66298e615b08122996bfce6
    resource: git:cdefbc4c26f72646f66298e615b08122996bfce6
    last_modified: 2026-11-23T18:40:13Z
  - id: git-5d916e75809e63a942dc104bab36cdd7ab36e68f
    resource: git:5d916e75809e63a942dc104bab36cdd7ab36e68f
    last_modified: 2026-11-23T18:56:35Z
  - id: git-df9ac586bc25f6ecca5b6e53d6a2dde0809cae95
    resource: git:df9ac586bc25f6ecca5b6e53d6a2dde0809cae95
    last_modified: 2026-11-23T19:06:45Z
  - id: git-063e0df07b1d35ca783acaad92e75817828b5b41
    resource: git:063e0df07b1d35ca783acaad92e75817828b5b41
    last_modified: 2026-11-24T02:39:17Z
  - id: git-453df361bf72e2af82b4735cab6907e156275675
    resource: git:453df361bf72e2af82b4735cab6907e156275675
    last_modified: 2026-11-24T02:39:37Z
  - id: session-24741933-6db6-4803-9c9f-581007d2c142.jsonl-4954
    resource: session:24741933-6db6-4803-9c9f-581007d2c142.jsonl:4954
    last_modified: 2026-11-24T05:28:49Z
---

# Dialog translation

Queued arithmetic (dlg-addglobals-stale). GPL 159@0131 and @0182 add a sale to Notaku's running total, then immediately test it. A condition on the adding transition sees the old total, as does a condition on its destination. The builder splits a dependent branch out of the current run, then inserts an unconditional Continue before a destination that reads an AddGlobals or GlobalSubGlobal target. The extra pages let the action queue advance without reordering payments or inventory changes. Keep arithmetic targets in the run memo key even when other actions write the same variables.

**GemRB side:** bundle `D:/Downloads/gemrb/gemrb/.okf/subsystems/gamescript.md`, `D:/Downloads/gemrb/gemrb/.okf/data/ie-file-formats.md`; source `D:/Downloads/gemrb/gemrb-wt/ship/gemrb/core/DialogHandler.cpp`, `D:/Downloads/gemrb/gemrb-wt/ship/gemrb/plugins/DLGImporter/` ([map](/engine/index.md#gemrb-side-map)).

- `tools/translate/dlgbuild.py` and `driver.py` build dialog states, triggers and TODOs from GPL talk handlers; stage A writes `.d` files and `strings.tra`, stage B compiles DLG ([Plaintext sources pipeline](/pipeline/plaintext-sources-pipeline.md)). A semantic diff checked 125 dialogs equivalent to the earlier direct output; a later commit mentions 129 dialogs: [UNCLEAR] which count is current.
- State budgets are `MAX_STATES` 1500 and `MAX_RUNS` 100000 (raised from 600 and 40000). Widening keeps variables written by pending SetGlobal actions, so a target state's trigger does not read a stale value (stale reads fell from 4694 to 18; see [Dialog evaluation order](/engine/dialog-evaluation-order.md)).
- `tools/plain/dsrc.py` can prepend a `DT<dialog>` SetGlobal per transition ([Dialog path tracing](/testing/dialog-path-tracing.md)).
- Dialogs can be started from scripts: DialogBuilder builds them from GPL text addresses with the call stack. PRINT_STRING pieces are joined with no separator because DS appends them that way; the active member name is substituted for `<CHARNAME>`.
- Tokens in replies (2026-11-27, [charname-reply-token](/tasks/charname-reply-token.md)): GemRB's DialogHandler fetches reply text without `RESOLVE_TAGS`, and TLKImporter resolves a string's tokens only with that flag or when the TLK entry has flag 4. `formats.write_tlk` sets flag 4 on every entry with a `<TOKEN>` (76 strings in DS1), so tokens resolve wherever a string is shown. `CharNameIsGabber = 1` in `gemrb/override/gemrb.ini` makes `<CHARNAME>` the talking PC (DS: the active member, `obj_special(0x25)`), as in IWD; otherwise it is always PC 1. Scenario `charname_reply` (screenshot: the prisoner's first reply is the PC's name).
- **ASK_YES_NO** (2026-11-26): DS1's yes/no prompt after a text. When a text state is followed by an IF/WHILE whose pending condition contains `ASK_YES_NO()`, the state gets replies 'Yes' and 'No' (`dlgbuild.yes_no_trans`), each running on with the call replaced by 1 / 0. Text states follow forward ELSE/JUMP (straight-line flow), so a prompt printed inside a then-branch still gets the question that follows the IF. TODOs 193 → 9 (the rest ask without a text before them). Unlocked most "behind logic" exits ("Do you wish to enter?" → TELEPORT); scenario `yes_no_exit`. `usewith_object` and `usewith_infopoint` now answer the lock-pick / water-jug questions.
  - **Stored answer** ([ds2-ask-yes-no-assigned](/tasks/ds2-ask-yes-no-assigned.md), 2026-12-07): DS2 usually stores the answer and tests it later, `SET(lflag[0], ASK_YES_NO())` ... `IF(lflag[0])`. A text state now also ends at such a SET (`dlgbuild.yes_no_set`), and `yes_no_trans(..., set_ins=)` gives 'Yes' / 'No' replies that each do the SET with 1 / 0 (a `SetGlobal` of the local, and the value in the environment so the later IF folds) and run on after it. DS2: 136 dialogs gained the replies ("Go down the hole?", "Enter the tent?", "Leave the tunnels?", "Give it?"), todo sites 4560 → 4450; DS1 1579 → 1577. Scenario `ds2_ask_yes_no_set`. Left: 10 DS2 `IF(...)` tests on `ASK_YES_NO` with no text state before them ("condition on command ASK_YES_NO; assumed true").
- Creature dialogs built from USE/LOOK handlers: [Creature dialogue](/gameplay/creature-dialogue.md).
- Planned: USEWITH handlers become dialogue replies on the target gated by `PartyHasItem` (BG2 pattern), not a real use-item-on-target ([Item conversion](/conversion/item-conversion.md)).
- Dialog continue/end button placement: [Dialog continue window](/engine/dialog-continue-window.md).
- **Build speed** (2026-12-03, [ds2-region01-dialog-cost](/tasks/ds2-region01-dialog-cost.md)): `driver.drain` keeps the cyclic GC off while the dialog queue drains (the GC re-walked each build's growing live heap), so code on the build path must not make reference cycles: no recursive local functions (a function and its closure cell form a cycle), hoist them or `del` them after use. Pure formula functions (`unsat`, `cnf_ok`, `simplify` of and/or, `to_triggers`) are cached by `core.formula_text` (repr cached by identity). Formulas must not be mutated after they are built. Together: DS2 region 01 `translate_inits` 533 → 92 s, DS1 `translate_inits` 336 → 177 s, output byte-identical.
