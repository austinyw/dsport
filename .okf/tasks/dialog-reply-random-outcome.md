---
type: task
title: 'Keep the random outcomes of a player reply'
description: 'A menu reply whose outcome forks on RandomNum keeps only one case (menu_trans: "random outcome after reply ... collapsed to one case", 68 notes in the DS1 todo files); an IE reply cannot fork randomly.'
status: draft
task_state: done
priority: 3
size: M
depends_on: []
touches: [tools/translate/dlgbuild.py, tools/plain/dsrc.py, gemrb/GUIScripts/darksun/DSHarness.py]
tags: [translator, dialogs]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-03T12:00:00Z
---

# Keep the random outcomes of a player reply

## Goal
A reply whose GPL outcome is random (a random farewell, a random reward) keeps all its cases in the built dialog.

Result: every random case is its own same-text reply, made exclusive by `!RandomNum` of the earlier cases (GemRB tests all reply triggers on one roll); 65 collapse notes -> 0, scenario `reply_random_outcome`.

## Context
`menu_trans` (tools/translate/dlgbuild.py) keeps the non-random alternatives when a reply's run forks on RandomNum: several replies with the same text and RandomNum triggers would show 0..n copies. 68 notes "collapsed to one case" in `work/ds1/src/todo/todo_rgn*.txt` (3 of them G0220001's 'Goodbye.' reply, since [dialog-split-sentence-random](/tasks/dialog-split-sentence-random.md) merges its cut farewell into each case instead of a fragment page). Survey first: which of the 68 lose actions (rewards, flags), which only lose text variety.

## Approach
Options: the reply sets a random global (an action, e.g. `SetGlobalRandom`-style via a script) and the next state's continue transitions test it; or the reply leads to a state that forks (needs text: only when the cases start with a page anyway). Check GemRB support for the action used.

## Done when
The surveyed replies that lose actions keep every case (a scenario for one of them), no new TOO BIG dialog.

## Outcome (2026-12-03)
- GemRB check: `RandomNumValue` is set once per script pass (`GameScript::Update`), and `DialogHandler`'s `GetDialogOptions` tests every reply trigger of a state in one synchronous loop. So same-text replies with `RandomNum(n,k)` triggers all read the same roll, and exactly one shows; the click runs that transition without testing again. No global or extra state is needed.
- `dlgbuild.exclusive_alts`: one reply per random case, each with the negation of the earlier random cases (branch() relies on order, but every true reply is shown). Used in `menu_trans` (was: keep the non-random case + note) and `yes_no_trans` (was: the fall-through 'No' showed next to the random 'No', S124656D/S16404E5).
- Survey (`SetGlobal("L…")` bookkeeping ignored): of the random reply groups per state, 125 differ in real actions (`G0290001` @112, `G1700067` @21, `G1860001`/`S186EB32` @11, `G1890001` @1088/@1105, `S124656D`/`S16404E5` yes/no), 1,535 only in the next page (text variety), 50 are the same. "collapsed to one case" notes 65 -> 0, 0 TOO BIG, `.d` 109 -> 111 MB.
- Scenario `reply_random_outcome`: Tristram's ghost, '<CHARNAME>' reply, random=2 -> one reply offered, L170N00 = 1 (main kept only the fall-through, 2).
- Harness: the random pin (`dsrc.pin_random` in traced builds, `DSHarness.Eval`) only rewrote a bare `RandomNum(n,k)`; `!RandomNum(n,k)` now becomes `!Global(DSRAND,k)` and, unpinned, `!RandomNum(n,k)` as before. Without it the negated checks rolled for real and the scenario passed about 2 runs in 3.
- Follow-ups: [dialog-reply-random-flush](/tasks/dialog-reply-random-flush.md), [dialog-random-negation-prune](/tasks/dialog-random-negation-prune.md).

## Depends on
- None
