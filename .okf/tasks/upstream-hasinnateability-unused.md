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

## Findings (2026-12-04)
- IESDP: only IWD2 has it, `0x40C8 HasInnateAbility(S:InateAbility*,O:Object*)`: a resref and an object, its own ID (HaveSpell is 0x4031). Table entry and `GameScript::HasInnateAbility` both came in with 148e8959b (Avenger, 2005); the "these must be the same" comment is not about a shared ID. Same mapping in 0.9.5.
- Fix: one line, the table entry points at `GameScript::HasInnateAbility`. Unit tests: 280 pass, 2 known VFS failures. Commit 66b977b40 on `pr-hasinnateability` (`D:\Downloads\gemrb\gemrb-wt\pr-hasinnateability`, from upstream/master 722720dd5), signed; lint and clang-format clean.
- Demo test (area script, Sender = AR0100, gives Player1 DSSP019 as an innate, checks `HasInnateAbility("DSSP019",Player1)` -> DayNight and a control `HasInnateAbility("HIANONE",Player1)` -> Wait): unfixed master build (`pr-ctest-multiconfig-install`) evaluates the trigger 14x, DayNight never; fixed build: 20x, DayNight 10x, Wait never. The throwaway script was `build/hia_test.py` (a copy of `tools/gemrb_havespellres_test.py` with the checks in ar0100.bcs; not committed, to keep this task off the suite gate).
- Texts: `D:\Downloads\gemrb\pr-text\issue-hasinnateability.md`, `pr-hasinnateability.md`; submit task [upstream-hasinnateability-unused-submit](/tasks/upstream-hasinnateability-unused-submit.md).
- `/code-review medium` (2026-12-04): 3 nits, none changed. (1) searches every spellbook, not only innates, and (2) a spent ability reads false: both were already so through HaveSpell's resref path (same `Spellbook::HaveSpell(resref, 0)`), so the PR changes only whose spellbook is checked; the original IWD2 semantics are unknown here. (3) no IWD2 script was run: no IWD2 data on this PC.

Reopened (user, 2026-12-05): not pushed until the bug and the fix are verified for real, per "Everything verified for real" in [GemRB upstream MR conventions](/reference/gemrb-upstream-mrs.md). Check the evidence above against it: reproduce on a stock setup through the shipped code path with the real trigger, show the fix on that same path (before and after), record both here, rebase onto current upstream/master and rerun `tools/upstream_check.py lint`. If it cannot be verified, set `needs-user` asking for what is missing, or close it.
