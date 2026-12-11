---
type: task
title: 'DS2: BCS scripts still over 2 MB after the side-block change (DS438/467/434/433, D2RG3E/3D/32, DS562, DS73/156/194x)'
description: 'ds2-bafbuild-sequential-if-unroll fixed the 2^N unroll of plain IF runs (DS406..429, DS523), but 13 DS2 BCS still exceed 2 MB, driven by other patterns (budget-cut units with many creature-state literals in GPL 245/246, area init paths).'
status: draft
task_state: done
verify_none: size-only translator change (same behaviour, fewer blocks); proved by the full DS1 and DS2 suites (gate) and the BCS sizes in the Result section
priority: 4
size: M
parent: ds2-bafbuild-sequential-if-unroll
touches: [tools/translate/bafbuild.py]
tags: [translator, ds2, size, performance]
generated:
  by: claude
  at: 2026-12-10T00:00:00Z
---

# DS2: BCS scripts still over 2 MB

## Goal
Find and fix the patterns behind the DS2 BCS that still exceed 2 MB after [ds2-bafbuild-sequential-if-unroll](/tasks/ds2-bafbuild-sequential-if-unroll.md), so no DS2 BCS is over 2 MB (that task's "done when", not met by it alone).

## Justification
These scripts are loaded and evaluated by GemRB every script pass of their actor or area; 10 MB scripts cost load time and memory, and the remaining size is mostly duplicated trigger lists, not behaviour.

## Context (worktree build, 2026-12-10, after the side-block change)
- BCS sizes: `DS438` 10.98 MB, `D2RG3E` 8.0, `DS467` 5.3, `DS434` 4.7, `D2RG3D` 4.5, `DS433` 3.8, `DS562` 2.6, `DS73`/`DS156`/`DS1941`/`DS1943`/`DS1944` 2.57 each, `D2RG32` 2.5 (on main these were the same or larger; DS406..429 and DS523 went from 4.1/6.6 MB to under 70 KB).
- `DS438` is one handler, CREATE_ATTACK_TRIGGER GPL 246@0x011b: 138 resume units of ~36 blocks, 1,771 "branch budget" cuts, 122 "loop" cuts. Its block triggers are long lists of `InMyArea("DSnnn")` / `!StateCheck("DSnnn",2048)` / `GlobalGT("DSRG<oid>_<n>_<m>","MYAREA",0)` literals. GPL 246 calls GPL 245@0x04ed and runs a CLONE loop (`WHILE lnum[0] > 0` with a 15-case COMPARE, 0x02b6..0x0417), not a run of plain IFs, so the side blocks do not apply.
- Side blocks need a run of at least two plain IFs (`InitBuilder.side_next`): a lone one only splits a path into Continue() blocks that cannot merge, which made `DS438` grow 10.1 -> 11.0 MB in a first try.

## Approach
Per script, count blocks per resume unit and the instruction behind each budget cut (`// resume: branch budget` lines), then decide per pattern: e.g. side blocks for IFs whose body is a call to straight-line code, or a cheaper existence test per creature.

## Done when
No DS2 BCS exceeds 2 MB, and both DS1 and DS2 suites pass.
Scope split approved by the user on 2026-12-11 (see "Open questions"): this task ends with 6 DS2 BCS still over 2 MB, and [ds2-bcs-shared-tail-units](/tasks/ds2-bcs-shared-tail-units.md) carries the goal for them.

## Open questions (needs-user, 2026-12-11)
1. **Approve the scope split?** This branch makes three translator changes (side calls, gone objects, shared prefixes) and takes DS2 BCS from 16 scripts over 2 MB to 6. The remaining 6 need another design (a "join" cut that shares a tail between resume units, or something else). Option A: accept this task as done with the numbers below, and promote `ds2-bcs-shared-tail-units` (proposed, same goal, now listing the 6 scripts) for the rest. Option B: keep this task open (needs-user -> open) until all 6 are under 2 MB. The branch passes the gate either way, so merging it now would not lose anything.
2. D2RG4400 is over 2 MB because of main, not this branch: main's build has 4.28 MB (it was 1.71 MB on this branch before the merge of main 8055c092). This branch takes it to 3.60 MB. Should it count toward this goal?

What was tried (2026-12-11): the per-unit prefix choice (`bcs_estimate`) with deferrable actions in final blocks weighted at 8 B: DS2 BCS 47.0 MB (DS562 2.55 MB, D2RG3E 5.10); at 128 B (no deferrable rule): 46.2 MB (DS562 3.03); at 64 B: 45.9 MB (DS562 2.72, D2RG3E 4.68), kept. None of them brings D2RG3E/3D or DS438 under 2 MB: D2RG3E's init has 57 distinct resume units of ~35 blocks; DS438 has 61 units over GPL 245's tail.

## Answers (user, 2026-12-11)
1. Option A: this task is done with the numbers below; `ds2-bcs-shared-tail-units` is promoted for the remaining 6.
2. D2RG4400 goes on the follow-up's list (it is over 2 MB whatever the cause).

## Result
2026-12-11 (needs-user, goal not met). Branch at 26b3e7e5 + this commit (main 8055c092 merged in), both builds on the same main code:
- Two more changes after side calls: **gone objects** (a TRANSFORMed or CLONEd object stays gone, ending DS438's GPL 245/256 recursion) and **shared prefixes** (a path's actions before a split become one `Continue()` block when the BCS estimate says it pays). See [Translator internals](/translation/translator-internals.md) "Gone objects" and "Shared prefixes".
- DS2 BCS, main -> branch: all 87.32 -> 49.34 MB; scripts over 2 MB 16 -> 6. DS438 10.35 -> 3.17, D2RG3E 9.16 -> 4.79, D2RG3D 5.56 -> 3.71, D2RG4400 4.28 -> 3.60, D2RG32 4.05 -> 2.20, DS562 2.62 -> 2.72 (+0.10, still over), DS467 5.20 -> 1.92, DS434 4.54 -> 1.66, DS433 3.81 -> 1.40, D2RG33 2.35 -> 1.16.
- BAF: DS2 55.29 -> 27.27 MB, DS1 8.95 -> 7.66 MB.
- TODO-site delta (`tools/todo_summary.py`, main's build vs this branch's): DS1 1417 -> 1417 sites (0; lines 3703 -> 3697, note-only sites 223 -> 217); DS2 4237 -> 4231 sites (-6; assumed true 1078 -> 1079, bodies skipped 792 -> 790, lines 11773 -> 11757).
- Gate (`session.py gate --build` on the merged branch): DS1 14/14, DS2 13/13 passed; finish precheck passed.

Earlier (2026-12-10): **side calls** (`InitBuilder.side_call` + `dead_after`, see [Translator internals](/translation/translator-internals.md) "Side calls"). A call whose callee splits into paths that all return now becomes one `Continue()` block per callee path, and the caller is walked once after it. Before, the caller was walked once per callee path: GPL 196@0x005e calls 8 runner subroutines in a row.
- DS2 BCS, main -> this branch: DS73 2.57 -> 1.41 MB, DS156 2.57 -> 1.41, DS1941..1944 2.57 -> 1.40, D2RG3E 9.00 -> 7.83, D2RG3D 4.93 -> 4.02; DS438 and D2RG32 unchanged. All DS2 BCS: 82.8 -> 73.6 MB. Scripts over 2 MB: 15 -> 9. DS2 BAF: 53.3 -> 44.0 MB, no script grew by more than 20 KB.
- DS1 BAF: 9.22 -> 9.13 MB (e.g. D1RG22 10.2 -> 2.1 KB, D1RG1F 25 -> 17 KB; a few small region scripts grew by under 2 KB).
- Gate (`session.py gate --build`): DS1 15/15, DS2 12/12 passed.
- Not done: the 9 BCS still over 2 MB (DS438 10.35, D2RG3E 7.83, DS467 5.19, DS434 4.54, D2RG3D 4.02, DS433 3.81, D2RG32 3.80, DS562 2.62, D2RG33 2.41). DS438's GPL 246 -> 245@0x04ed has text and WHILE loops, so side calls do not apply. Its size comes from 138 resume units that each re-walk 245's tail: follow-up [ds2-bcs-shared-tail-units](/tasks/ds2-bcs-shared-tail-units.md) (proposed).

## Verifier

### Verifier fail 1 (2026-12-10)

Reasons: The task's "Done when" (no DS2 BCS over 2 MB) is not met: 9 BCS are still over 2 MB, the largest DS438 at about 10.3 MB. The author changed the scope in their own session and moved that exact goal to the new follow-up `ds2-bcs-shared-tail-units`, with no user approval recorded. To fix this, the author should either get the user to approve the new scope and record that approval, or keep the task open until every DS2 BCS is under 2 MB. The author should also record the TODO-site delta for this translator change, even if it is 0.

- check-done-when: fail - `find build/ds2/override -iname "*.bcs" -size +2048k` on the HEAD 16a0a746 build lists 9 DS2 BCS over 2 MB (DS438 10,349,759 bytes, D2RG3E 7,827,257, DS467, DS434, D2RG3D, DS433, D2RG32, DS562, D2RG33 2,406,687), so "No DS2 BCS exceeds 2 MB" is not met; I did not re-run the DS1 or DS2 suites myself.
- check-scenarios: n/a - `git diff main...HEAD -- tests/` is empty, so no scenario was added or changed.
- check-loosened: n/a - `git diff main...HEAD -- tests/` is empty, so no expect, wait or timeout changed.
- check-todo-delta: fail - this changes the translator (`tools/translate/bafbuild.py`), but `grep -il todo` on the task file finds nothing, so there is no TODO-site delta in the format of `.okf/tasks/todo-burndown-metric.md`, not even 0.
- check-followups: fail - the new `.okf/tasks/ds2-bcs-shared-tail-units.md` has the same "Done when" as this task ("No DS2 BCS exceeds 2 MB, and both DS1 and DS2 suites pass"), so it carries this task's unmet goal rather than new scope.
