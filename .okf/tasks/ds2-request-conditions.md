---
type: task
title: 'DS2 REQUEST 23/24/40: add, test and remove conditions'
description: 'REQUEST 23 (ADD_CONDITION), 24 (HAS_CONDITION) and 40 (REMOVE_CONDITION) put, test and clear a DS2 condition (35 Afraid, 69 Paralyzed, 70 Petrified, 91 Slowed, ...) on objects; map them onto the condition effects spells.py already builds.'
status: draft
task_state: done
parent: ds2-request-codes-rest
priority: 5
size: M
depends_on: []
touches: [tools/translate/actions.py, tools/translate/core.py, tools/translate/dlgbuild.py, tools/spells.py, gemrb/override/effects.ids]
tags: [ds2, translator]
verify: [ds2_request_conditions, ds2_condition_chandelier]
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

### After verifier fail 1 (agent, 2026-12-11)
- **Game path** (scenario `ds2_condition_chandelier`, PASS 6/6): D2RG3C's own dialogs. S10560C0 (GPL 99@0x0a95) holds and slows Player1 (DSCA069/070/091); S099D858 (GPL 99@0x08dc) frees it and ends on "Ahh, release from this everlasting tomb!". The first run found the release broken in game: the GETPARTY loop's `it != 9999` was assumed true and the release ran as a dialog call whose host script the open dialog froze, so the page "... is suddenly released" repeated for ever (report: S099D858 s2 -> s2, `until !StateCheck(Player1,65536)` timed out). `dlgbuild.do_set` now ends a dialog's `it = GETPARTY(it)` loop after one pass (the body's member ops already act on Player1-4), so the release is inlined in the page's own transitions.
- **More conditions mapped** (`spells.DS2_SCRIPT_COND`, no IE state for any): 19 Burning (1d10 fire once, as 297 Burning Touch; GPL 89, 162, 184), 98 Strength (+1d6 STR an hour, as Adrenalin Control; GPL 184's tome), 47 Immune to Missiles (opcode 83 vs the weapon projectile, as Inertial Barrier; GPL 164), 11 Blinking (GemRB's Blink, IWDOpcodes `fx_blink`, named `0x1B1 Blink` in `gemrb/override/effects.ids`, p2 = 1: ETHEREALNESS 50; without it the 20 << 8 hit the stat's 255 cap and `255 & 0x64` made every attack on it miss; GPL 164). `ds2_request_conditions` (PASS) now also checks Player3's HP drop for 19, STR +1..6 and back for 98, Player4's ETHEREALNESS 50 and back for 11; 47's opcode 83 has no stat to read (not checked in game).
- **HAS 26 Detect Traps** (GPL 9, 137): no IE state, and nothing in the port gives it (no ported DS2 spell's condition byte is 26, `spells.DS2_EFF`): left TODO, no follow-up (it needs a DS2 Find Traps spell first).
- **TODO sites** (`tools/todo_summary.py ds2`): main (Stage A 10868d9e; main's translator unchanged since) 4146 (1048 assumed true, 766 bodies skipped); this branch 4129 (1045, 766): -17. Condition sites (ADD/REMOVE/HAS_CONDITION): 16 -> 4 (ADD 1 at GPL 89, ADD 2 at GPL 122 and 236, HAS 26 at GPL 137).
- **Follow-up** ds2-request-conditions-rest narrowed to the untraced: codes 1/2, REMOVE a >= 113's list, the add timer b.

Result: done. REQUEST 23/24/40 map 11 of the conditions the DS2 scripts use; the chandelier's hold and release work through the game's own dialogs.
