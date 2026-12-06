---
type: task
title: 'Upstream: HasInnateAbility checks the Sender, its own function is never registered'
description: 'GemRB maps the "hasinnateability" trigger to GameScript::HaveSpell, so HasInnateAbility(O,S) looks at the Sender''s spellbook, not O''s; GameScript::HasInnateAbility (Triggers.cpp) targets O but is dead code. Check against IESDP and prepare an upstream fix.'
status: draft
task_state: done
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

Result (2026-12-06): bug and fix verified on stock IWD2 (before: Player1's script sees Player2 holding Player1's innate; after: the object's spellbook is read); branch rebased, lint clean, texts updated for the `-submit` task.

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

## Verification attempt (2026-12-05, worker)
- **No shipped content hits the trigger.** Scanned the local stock IWD2 (GOG, `D:\GOG Galaxy\Games\Icewind Dale 2`, the only game whose trigger.ids has it): every BCS in its BIFs and `Override\` for trigger id 16584 (0x40C8): 0 hits (control: HaveSpell 16433 finds 135 scripts, so the scan works); every DLG for the trigger text in any case: 0 hits; the 16 party-AI scripts in `Scripts\`: 0 hits. TRIGGER.IDS does list it. IESDP lists it for IWD2 only, so no BG/BG2/IWD/PST (EE) data uses it either. Scanner: `build/scan_bcs.py` (KEY/BIF reader, not committed).
- So the bug cannot be reproduced "as a maintainer would meet it" with any game's own data: the only way to hit it is a script that calls it (a mod, or a test script like the earlier demo on AR0100). The earlier demo drove the real trigger through the real `GameScript` table on a real build (before 14x evaluated / DayNight never, after DayNight 10x), but on dsport data with a throwaway area script, not a stock game.

## Open questions (needs-user)
1. Does a mod-style test on **stock IWD2** count as verified for real (GemRB on the GOG IWD2 install, a test script that calls `HasInnateAbility("<innate>",Player1)` from another Sender, before/after builds)? Then the next session runs it (template `tools/gemrb_nto_bgee_test.py`, iwd2 GUIScripts), rebases onto upstream/master and reruns `tools/upstream_check.py lint`.
2. Or close it: no shipped content in any game uses the trigger, so per "Everything verified for real" there is no PR (the `-submit` task then closes too).

## User answer (2026-12-06)
A test script on stock IWD2 counts as verified for real. Next session: run GemRB on the GOG IWD2 install (`D:\GOG Galaxy\Games\Icewind Dale 2`) with a test script that calls `HasInnateAbility("<innate>",Player1)` from another Sender, before and after builds (template `tools/gemrb_nto_bgee_test.py`, iwd2 GUIScripts), record both here, rebase `pr-hasinnateability` onto upstream/master, rerun `tools/upstream_check.py lint`, update the PR text's test section, then set `done` so [upstream-hasinnateability-unused-submit](/tasks/upstream-hasinnateability-unused-submit.md) takes over.

## Verified on stock IWD2 (2026-12-06, worker)
- Rebased `pr-hasinnateability` onto upstream/master 7ebfa5f18: now 1493343de, signed (`%G?` = G), diff still the one line in `GameScript.cpp`, no `.okf/` path. `tools/upstream_check.py lint`: 0 findings, exit 0. Unit tests (`gemrb_build.py --only test`, USE_TESTS build): 283 passed, 0 known failures.
- Builds: after = `gemrb-build\pr-hasinnateability-install` (the rebased branch), before = `gemrb-build\pr-hasinnateability-before-install` (upstream/master 7ebfa5f18, the same base; its worktree and build dir are removed, delete the install once verified).
- Test: `build/hia_iwd2_test.py <install> <name>` in this worktree (untracked, not committed: keeps the task off the suite gate). GemRB on the GOG IWD2 install (game folder only read; the two BCS files go in the run's cache folder with `KeepCache=1`), iwd2 GUIScripts copy with its own Start.py: new game, Player1 10MALE1 learns the innate SPIN275 (Power Attack, `LearnSpell(1,"SPIN275",8,8)`: 1 innate known), Player2 10FEM1 none. The party moves to AR1001, `EndCutSceneMode()`, `ChangeEnemyAlly(Myself,PC)` (see the new pitfalls entry), then override scripts: HIAP1 on Player1 `HasInnateAbility("SPIN275",Player2)` -> HIAD, `("SPIN275",Myself)` -> HIAE; HIAP2 on Player2 `("SPIN275",Player1)` -> HIAA, `("HIANONE",Player1)` -> HIAC. Plus `EvaluateString` from the area. Run with `HIA_DEBUG=24 HIA_WAIT=40`; logs in `build/hiaiwd2/{before,after}/run.log`.
- Results (each run: 78 PC-sender evaluations of `hasinnateability(s:inateability*,o:object*)`):

  | build | HIAA | HIAC | HIAD | HIAE | area P1 | area P2 |
  |---|---|---|---|---|---|---|
  | before (master) | 0 | 0 | **1** | 0 | 0 | 0 |
  | after (PR) | **1** | 0 | 0 | 1 | **1** | 0 |

  Before, Player1's script reads its own spellbook for `Player2` (HIAD true, wrong; HIAE stays 0 only because HIAD's block comes first), and Player2's reads its own for `Player1` (HIAA false, wrong). After, each check reads the object's spellbook.
- Texts updated: `D:\Downloads\gemrb\pr-text\issue-hasinnateability.md` (steps on stock IWD2) and `pr-hasinnateability.md` (results table, 283 unit tests).
- Commit body still says "Tested on the demo game" (true, the earlier test): `git commit --amend` to cite IWD2 was refused by the session's permission classifier. The user may amend before the push; proposed text: "Tested on IWD2: with only Player1 knowing an innate, Player2's script checking HasInnateAbility(<innate>,Player1) never fired and Player1's checking Player2 did; now it is the other way round."
