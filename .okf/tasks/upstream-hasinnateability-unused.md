---
type: task
title: 'Upstream: HasInnateAbility checks the Sender, its own function is never registered'
description: 'GemRB maps the "hasinnateability" trigger to GameScript::HaveSpell, so HasInnateAbility(O,S) looks at the Sender''s spellbook, not O''s; GameScript::HasInnateAbility (Triggers.cpp) targets O but is dead code. Check against IESDP and prepare an upstream fix.'
status: draft
task_state: open
priority: 8
size: S
depends_on: []
touches: [gemrb-wt/pr-hasinnateability]
tags: [gemrb, upstream, claude-only]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-03T18:30:00Z
---

# Upstream: HasInnateAbility checks the Sender, its own function is never registered

## Goal
An upstream GemRB fix so `HasInnateAbility(O:Object*,I:Spell*Spell)` checks the object's spellbook, or a clear answer that the shared HaveSpell path is intended.

## Context
- Found by the `/code-review medium` of [upstream-havespellres-marked](/tasks/upstream-havespellres-marked.md) (2026-12-03, pre-existing), verified on upstream/master cd2140f1a: `gemrb/core/GameScript/GameScript.cpp:191` has `{ "hasinnateability", GameScript::HaveSpell, 0 }, //these must be the same`; `GameScript::HasInnateAbility` (`Triggers.cpp:1260`, declared in `GameScript.h:523`) resolves the trigger's object (`GetScriptableFromObject`) and checks its resref/int spell, but nothing references it.
- So a script `HasInnateAbility(Player2, ...)` checks the running script's own actor. With int 0 and no resref it also hits HaveSpell's IWD2 marked-spell path.
- Check first: which games' trigger.ids carry HasInnateAbility and with which signature (IESDP), `git log -S HasInnateAbility` for why the table points at HaveSpell ("these must be the same": shared trigger id?), and whether the ids give it an object parameter.
- Workflow: [GemRB upstream MR conventions](/reference/gemrb-upstream-mrs.md) (worktree `D:\Downloads\gemrb\gemrb-wt\pr-hasinnateability` from upstream/master, demo test like `tools/gemrb_havespellres_test.py`, `/code-review medium`, lint, texts in `D:\Downloads\gemrb\pr-text\`, file the `-submit` task).

## Done when
Either a signed commit on `pr-hasinnateability` with issue and PR texts and a `-submit` task, or a recorded finding that the mapping is intended (then this task ends `done` with that note).
