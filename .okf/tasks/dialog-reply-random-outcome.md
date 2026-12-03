---
type: task
title: 'Keep the random outcomes of a player reply'
description: 'A menu reply whose outcome forks on RandomNum keeps only one case (menu_trans: "random outcome after reply ... collapsed to one case", 68 notes in the DS1 todo files); an IE reply cannot fork randomly.'
status: draft
task_state: open
priority: 3
size: M
depends_on: []
touches: [tools/translate/dlgbuild.py]
tags: [translator, dialogs]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-03T12:00:00Z
---

# Keep the random outcomes of a player reply

## Goal
A reply whose GPL outcome is random (a random farewell, a random reward) keeps all its cases in the built dialog.

## Context
`menu_trans` (tools/translate/dlgbuild.py) keeps the non-random alternatives when a reply's run forks on RandomNum: several replies with the same text and RandomNum triggers would show 0..n copies. 68 notes "collapsed to one case" in `work/ds1/src/todo/todo_rgn*.txt` (3 of them G0220001's 'Goodbye.' reply, since [dialog-split-sentence-random](/tasks/dialog-split-sentence-random.md) merges its cut farewell into each case instead of a fragment page). Survey first: which of the 68 lose actions (rewards, flags), which only lose text variety.

## Approach
Options: the reply sets a random global (an action, e.g. `SetGlobalRandom`-style via a script) and the next state's continue transitions test it; or the reply leads to a state that forks (needs text: only when the cases start with a page anyway). Check GemRB support for the action used.

## Done when
The surveyed replies that lose actions keep every case (a scenario for one of them), no new TOO BIG dialog.

## Depends on
- None
