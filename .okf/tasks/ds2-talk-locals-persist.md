---
type: task
title: 'Talk handlers keep the locals of a GPL chunk they call (Alhena ends every talk after the first Goodbye)'
description: 'Fresh locals (fresh_locals) reset only the handler chunk''s own locals; a talk handler that calls another chunk (DS2 G0560001: GPL 56 -> 54) keeps that chunk''s lflags as globals across talks, so lflag[10] (menu exit) set by Goodbye makes every later talk with Alhena end at once.'
status: draft
task_state: open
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

## Verifier

### Verifier fail 1 (2026-12-12)

Reasons: The task touches tools/translate/dlgbuild.py but its Result line records no TODO-site totals before and after as AGENTS.md / todo-burndown-metric require; add the DS1 and DS2 `tools/todo_summary.py` totals for main's base and this branch, and explain or fix the extra DS1 site `G0040001: GPL 2@0x15e5 IFCOMPARE(0, 5648) -- condition: lnum[0] holds a value the engine computed; assumed true` (worktree 1336 vs main 1335), saying whether this change or main's later translator commits cause it.

- check-done-when: pass - My `harness.py --all --ds2` run gave "64/64 passed" (ds2_money_debt_repay PASS with no manual `L054F10` reset; its second `talk DS8` step `say "money I owe"` succeeded) and `harness.py --all` gave "228/228 passed", both at HEAD b9989404.
- check-scenarios: pass - The only changed scenario, ds2_money_debt_repay, drops its `py` SetGlobal('L054F10') reset; it talks to DS8, says "Goodbye", then talks again and must find the "money I owe" reply, which nothing in the scenario sets.
- check-loosened: pass - `git diff main...HEAD -- tests/` removes only the manual L054F10 reset step, and no expect, wait or timeout is loosened; this is what the task's "Done when" asks for.
- check-todo-delta: fail - The task changes tools/translate/dlgbuild.py but its Result records no before/after TODO-site totals; my todo_summary.py run shows DS1 1336 (worktree) vs 1335 (main), with the extra site `G0040001: GPL 2@0x15e5 IFCOMPARE(0, 5648)` left unexplained.
- check-followups: pass - The only filed task, ds2-exit-d2rg01-flake, covers a harness flake (it failed in parallel and passed on rerun in my run too), which is outside this task's "Done when".
