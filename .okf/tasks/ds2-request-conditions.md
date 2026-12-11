---
type: task
title: 'DS2 REQUEST 23/24/40: add, test and remove conditions'
description: 'REQUEST 23 (ADD_CONDITION), 24 (HAS_CONDITION) and 40 (REMOVE_CONDITION) put, test and clear a DS2 condition (35 Afraid, 69 Paralyzed, 70 Petrified, 91 Slowed, ...) on objects; map them onto the condition effects spells.py already builds.'
status: draft
task_state: open
parent: ds2-request-codes-rest
priority: 5
size: M
depends_on: []
touches: [tools/translate/actions.py, tools/spells.py]
tags: [ds2, translator]
verify: [ds2_request_conditions]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-06T00:00:00Z
---

# DS2 REQUEST 23/24/40: conditions

**Opened (agent, 2026-12-06):** from [ds2-request-codes-rest](/tasks/ds2-request-codes-rest.md), which named the codes ([DS2 REQUEST codes](/reference/ds2-request-codes.md)). REQUEST 23 has 19 todo lines (e.g. GPL 322: condition 35 Afraid on object 363, then FLEE). 24 is a query (GPL 99 tests 69 Paralyzed, 70 Petrified, 91 Slowed). 40 has 4 lines (GPL 99 removes those; a >= 113 removes a fixed list of ailments). Condition codes index DS2's condition table (`spells.ds2_condition_name`).

## Leads
- spells.py already turns DS2 conditions into effect opcodes for SPLs (task ds2-spell-effects). A small SPL per condition the scripts use (`ApplySpellRES`) would do 23; 40 could apply a cure SPL (an opcode removing that state), and 24 could be a state trigger (`StateCheck`) where the condition has an IE state.

## Done when
The conditions the scripts add, test and remove are mapped, with a scenario.

## Result (agent, 2026-12-11)
- `spells.DS2_SCRIPT_COND`: per condition the add SPL `DSCA<code>` (no save), the remove SPL `DSCR<code>` (the IE cure opcode plus opcode 321 RemoveEffectsByResource of the add SPL) and the GemRB state bit (ie_stats.h). Mapped: 18 Brave (cure panic + fear immunity a turn), 35 Afraid (panic, a turn), 37 Feebleminded, 69 Paralyzed (hold, opcode 109: STATE_HELPLESS; 175 sets only IE_HELD, which StateCheck cannot see, so the first run failed), 70 Petrified (the same 109 hold: opcode 134 runs LeaveParty on a PC, so `Player1` then named another member and the scenario's petrify and slow checks failed; it also fires a died trigger and the death window when all are stone, while GPL 99 frees its member later; HAS_CONDITION 70 is then true for a 69 hold too), 71 Poisoned (1 HP a round for a turn), 91 Slowed (40, for a day: with timing 1 `fx_set_slowed_state` returns FX_PERMANENT and the state never showed, on any actor). DS2's own timer (REQUEST's b, ovr24+0x166F) is not traced: until cured except fear and poison.
- REQUEST 23/40 -> `ApplySpellRES("DSCA/DSCR<code>",who)` (`actions.ds2_condition`); 24 -> `StateCheck(who,bit)` (`core.has_condition_formula`). gname[8] right after GETPARTY (`env['_reg8_party']`, `core.party_member_reg`) is "each party member": GPL 99's chandelier release loop tests an OR over Player1-4 and removes from all four, so the hold/petrify/slow GPL 99 puts on the active member comes off again.
- Build (DS2): `ApplySpellRES("DSCA069"/"DSCA071",LastTrigger)` (D2RG3606 trap, GPL 238), `DSCA069/070/091` on Player1 (GPL 99), `DSCA035` on "DS363" (GPL 322).
- Left TODO (follow-up ds2-request-conditions-rest): codes 1, 2, 11, 19, 47, 98, HAS 26, REMOVE a >= 113.
- Scenario `ds2_request_conditions`: each mapped condition's add SPL sets its state bit on Player1, the remove SPL clears it.
- GPL 99's release loop is a dialog call (S099D858 -> PWC22F0092 units in D2RG3C0C.baf): `dlgbuild` now seeds the call with the GETPARTY flag when the call reads gname[8], so its units test `StateCheck(Player1-4, bit)` and remove from Player1-4 (before: "HAS_CONDITION of a computed object", body skipped).
- Scenario `ds2_request_conditions`: 13/13 (main's game 7/13: no DSC SPLs there).

## Verifier

### Verifier fail 1 (2026-12-11)

Reasons: Replace or extend the ds2_request_conditions scenario so it reaches the conditions through the game's own path instead of raw `do ApplySpellRES`. For example, walk a party member onto the D2RG3606 trap and expect `StateCheck` hold or poison on it, or run GPL 99's chandelier dialog so the translated Player1-4 `StateCheck`/`DSCR0xx` units clear a held member. Then add the TODO-site totals to the task's Result: DS2 untranslated GPL sites from `tools/todo_summary.py ds2`, before (main) and after (this branch), with the delta. Finally, either map the conditions the scripts still use that do have an IE equivalent (at least 98 Strength and 19 Burning), or give in the task file a traced reason each has none. Keep only the untraced codes 1/2, the a >= 113 list and the timer in ds2-request-conditions-rest as new research scope.

- check-done-when: pass - The built DS2 scripts carry the mapped add/test/remove lines (D2RG3606.baf:41-86 `ApplySpellRES("DSCA069"/"DSCA071",LastTrigger)`, D2RG3C0C.baf:127-237 `StateCheck(Player1-4,…)` + `DSCR069/070/091` on Player1-4) and my run of `harness.py ds2_request_conditions --ds2` printed `PASS  expects 13/13`.
- check-scenarios: fail - Every step of tests/scenarios/ds2_request_conditions.json is a raw `{"do": "ApplySpellRES(\"DSCA0xx\",Player1)", "who": 2}`, so no player or game path (the D2RG3606 trap firing on LastTrigger, GPL 322's DS363 dialog, GPL 99's chandelier dialog call and its new Player1-4 dlgbuild seeding) is exercised.
- check-loosened: pass - `git diff main...HEAD --stat -- tests/` shows only the new file ds2_request_conditions.json (+49), so no existing expect, wait or timeout changed.
- check-todo-delta: fail - The task changes tools/translate/ (actions.py, core.py, dlgbuild.py) but its Result records no before/after TODO-site totals as tasks/todo-burndown-metric.md requires (my `todo_summary.py ds2` gives 4135 on the worktree vs 4146 for main's older build).
- check-followups: fail - The new .okf/tasks/ds2-request-conditions-rest.md takes over conditions the scripts still add or remove (98 Strength from the GPL 184 tome, 19 Burning, 47, 11, REMOVE a >= 113, all still `ADD_CONDITION … condition with no port effect` lines in work/ds2/src/todo), which this task's "Done when" ("the conditions the scripts add, test and remove are mapped") covers.
