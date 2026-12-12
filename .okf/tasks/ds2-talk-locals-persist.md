---
type: task
title: 'Talk handlers keep the locals of a GPL chunk they call (Alhena ends every talk after the first Goodbye)'
description: 'Fresh locals (fresh_locals) reset only the handler chunk''s own locals; a talk handler that calls another chunk (DS2 G0560001: GPL 56 -> 54) keeps that chunk''s lflags as globals across talks, so lflag[10] (menu exit) set by Goodbye makes every later talk with Alhena end at once.'
status: draft
task_state: done
priority: 3
size: S
parent: gap-cond-money-runtime-var
depends_on: []
touches: [tools/translate/dlgbuild.py, tools/translate/core.py, tools/plain/areasrc.py, tests/scenarios]
tags: [translation, ds2, dialog]
verify: [ds2_money_debt_repay, prisoner_free]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-11T17:00:00Z
---

# Talk handlers keep a called chunk's locals

**Opened (agent, 2026-12-11):** found while writing scenario `ds2_money_debt_repay` in [gap-cond-money-runtime-var](/tasks/gap-cond-money-runtime-var.md).

## Context
- Alhena (DS8, D2RG3B) talks through G0560001, GPL chunk 56's talk handler, which runs GPL 54's menu. Her "Nothing else. Goodbye." sets GPL 54's `lflag[10] = 1` (`L054F10`), the loop's exit flag (GPL 54@0x1d54 / 0x1fa1).
- GPL locals are per-call stack state; [Fresh locals at a talk handler](/translation/translator-internals.md) resets the handler chunk's own locals (`fresh_locals`, `keep_read_resets`), not those of chunk 54. So the next talk starts with `L054F10 = 1`, and s0's transitions that test `Global("L054F10","GLOBAL",0)` fail: the harness saw `[G0560001 s0] What can I do for you? [2] (end)` on the second talk (run `20261211-163925-ds2_money_debt_repay`, worktree build).
- The scenario `ds2_money_debt_repay` clears `L054F10` by hand between its two talks; drop that step once this is fixed.

## Approach
1. Extend `fresh_locals` / the entry resets to the locals of every chunk the talk handler reaches by a call (GPL 54 here), with the same `keep_read_resets` pruning.
2. Count DS1/DS2 dialogs affected (handlers calling another chunk with locals read in triggers).

## Justification
In the shipped DS2 build the first Goodbye to Alhena (loans, equipment, information) makes her dialog unusable for the rest of the game; other handlers that call a menu chunk likely do the same.

## Done when
A second talk with Alhena after Goodbye shows her menu without the manual reset in `ds2_money_debt_repay`, and `harness.py --all` and `--all --ds2` pass.

**Result (2026-12-12):** done. `fresh_locals` also zeroes (static env + entry resets) the locals of every chunk the talk handler reaches by `CALL_GLOBAL`; `keep_read_resets` keeps any read `L###[FNB]##` reset. `ds2_money_debt_repay` PASS without its manual `L054F10` reset (second talk: `[G0560001 s0] What can I do for you?` with the full menu). Affected talk dialogs (resets of a called chunk's locals in the built DLGs): DS2 44/205 (e.g. G0560001:054, G1720001:162-171, G2750001-G2840001:293), DS1 12/208 (e.g. G1160025:115, whose dialog-called script in DS9.BAF now also has the GN088 = 1 branch). DS2 dialog states after: 38,746 (no main baseline count recorded). Suites: `--all --ds2` 63/64, the one failure `ds2_exit_d2rg01` (chosen Yes did not register; S0304D5A and all BCS byte-identical to main's build) passed alone right after, filed as [ds2-exit-d2rg01-flake](/tasks/ds2-exit-d2rg01-flake.md). `--all` DS1 225/228: `fire_palette_cycle`, `region_palette_cycle` and `dialog_event_cell_row` failed because Stage B had run with 1 worker (commit cap) and `areasrc.compile_dir`'s serial path skipped `cycle_animations` (1,332 vs main's 10,669 `D???????.BAM`); fixed by running the pool job serially (serial compile now writes 9,337 cycle BAMs, the same total); after a pooled Stage B rebuild all three plus `prisoner_free` PASS.

**TODO sites (verifier fail 1, 2026-12-12):** branch merged with main (13d3f5ab, whose Stage A stamps 2e73f1e2/e6f5d3bb have the same `tools/translate` and `tools/plain` as main HEAD), Stage A rebuilt; `tools/todo_summary.py` main → branch: **DS1 1,331 → 1,332** (assumed true 460 → 461, lines 3,363 → 3,364), **DS2 4,125 → 4,122** (lines 12,315 → 12,312). The diff of every `todo/*.txt` against main's is this change alone (no other translator commit differs):
- DS1 +1: `G0040001: GPL 2@0x15e5 IFCOMPARE(0, 5648)`. G0040001 (GPL 4's handler) calls GPL 2's menu, which does `lnum[0] = gnum[12]`, then `IF lflag[3]==1 && gnum[12]<3: lnum[0]=5` and `IF lflag[8]==1 && lnum[0]!=4: lnum[0]=6` (0x15a6-0x15e1), then `COMPARE(lnum[0])` (0x15e2). Before, `L002F03`/`L002F08` were runtime globals at entry, so the walk took the "lnum[0] = 6" branch and the switch was static; now they start at 0 (as in the original: lflag[8] is only set later, at 0x125b, during the menu loop), so the first pass switches on the computed `gnum[12]` and the case-0 test is an honest computed-value TODO. Same dialog: 286 states both, transitions 9,334 → 8,542 (paths that needed a stale `L002F03`/`L002F08` = 1 at entry are gone; tests of them 8,640 → 6,912). DS1 script-dialog states 41,900 → 41,854.
- DS2 -3: `G1120001` GPL 111@0x026d (FIRST_STRIKE), @0x028f (CLONE), @0x04e3 (SET special) are no longer reached: main's dialog had s0/s1 branches on `L111F11`/`L111F00` = 1 at talk entry (stale values from an earlier call, e.g. s1 "Thank you. I'll go and get your reward." + take DI04412); with GPL 111's locals at 0 they fold away, 14 → 6 states. All other DS2 TODO lines are only reordered. DS2 script-dialog states 100,275 → 100,269.
Gate after the merge: `session.py gate --build` passed for ds1 and ds2 ("finish precheck passed").

## Verifier

### Verifier fail 1 (2026-12-12)

Reasons: The task touches tools/translate/dlgbuild.py but its Result line records no TODO-site totals before and after as AGENTS.md / todo-burndown-metric require; add the DS1 and DS2 `tools/todo_summary.py` totals for main's base and this branch, and explain or fix the extra DS1 site `G0040001: GPL 2@0x15e5 IFCOMPARE(0, 5648) -- condition: lnum[0] holds a value the engine computed; assumed true` (worktree 1336 vs main 1335), saying whether this change or main's later translator commits cause it.

- check-done-when: pass - My `harness.py --all --ds2` run gave "64/64 passed" (ds2_money_debt_repay PASS with no manual `L054F10` reset; its second `talk DS8` step `say "money I owe"` succeeded) and `harness.py --all` gave "228/228 passed", both at HEAD b9989404.
- check-scenarios: pass - The only changed scenario, ds2_money_debt_repay, drops its `py` SetGlobal('L054F10') reset; it talks to DS8, says "Goodbye", then talks again and must find the "money I owe" reply, which nothing in the scenario sets.
- check-loosened: pass - `git diff main...HEAD -- tests/` removes only the manual L054F10 reset step, and no expect, wait or timeout is loosened; this is what the task's "Done when" asks for.
- check-todo-delta: fail - The task changes tools/translate/dlgbuild.py but its Result records no before/after TODO-site totals; my todo_summary.py run shows DS1 1336 (worktree) vs 1335 (main), with the extra site `G0040001: GPL 2@0x15e5 IFCOMPARE(0, 5648)` left unexplained.
- check-followups: pass - The only filed task, ds2-exit-d2rg01-flake, covers a harness flake (it failed in parallel and passed on rerun in my run too), which is outside this task's "Done when".
