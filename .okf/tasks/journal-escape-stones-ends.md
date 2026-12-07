---
type: task
title: 'Journal: end of the escape, and the standing stones quest'
description: 'Find the flags that end the slave-pen escape and that start/end the visionary''s standing-stones quest, and add journal entries.'
status: draft
task_state: done
priority: 6
size: M
depends_on: [/tasks/journal-quest-table.md]
touches: [tools/translate/journal.py, tests/scenarios/journal_escape.json, tests/scenarios/journal_standing_stones.json]
verify: [journal_escape, journal_standing_stones]
tags: [ui, content]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-02T00:00:00Z
---

# Journal: end of the escape, and the standing stones quest

## Goal
Result (2026-12-06): ESC2 (DS_AREA 1008/1010, the sewer exits) solves ESC1; STN1 (GF655, the visionary's rod) and STN2 (all of GF343..GF348, the six stone hearts) added; scenarios journal_escape (extended) and journal_standing_stones pass. TODO sites (`todo_summary.py`, DS1): main 85f9704d 1609 sites (566 assumed true, 390 bodies skipped, 4284 lines) → branch a893d9b9 (main merged in) 1609 (566, 390, 4284), delta 0: journal.py only adds BALDUR journal blocks, no GPL statement translation. Rechecked 2026-12-07 after merging main: DS1 1579 on main and on the branch (548 assumed true, 373 bodies skipped), delta 0. Gates: DS1 16/16, DS2 12/12. See translator-internals.md, Quest journal.

The "Escape from the Slave Pens" entry (ESC1, GF548) moves to the done section when the party is out of Draj, and the visionary's quest (the hearts of the standing stones) has start and end entries.

## Context
- [Fill the quest journal table](/tasks/journal-quest-table.md) added ESC1 (GF548, Mirlon agrees to escape, G1430349 region 29) and GEM2 (GF512, gem given to Mirlon). No single flag for "escaped" was found: GF498 = 1 ("I'll follow you up past Kurzak") marks the escape under way, not done. Look at what the first area outside the pens sets (area scripts in `work/ds1/src/baf/`), or an area-entered flag; a new flag set from the area script is fine if DS has none.
- Visionary (G1860001, region 0B): "Retrieve the sparkling hearts of the standing stones" and "In ignorance, Teaquetzl's heart was cast down the watery shaft"; both write GF650 = 0. Also GF646 ("You have come! The Shadows of my visions are Flesh"), GF655 (gives a rod "to take you where the stones have life"). The heart retrieval end flag is still unknown.

## Done when
Both quests have start and end entries, and a scenario per quest sees them.

## Depends on
- [Fill the quest journal table](/tasks/journal-quest-table.md)

## Verifier

### Verifier fail 1 (2026-12-06)

Reasons: The task changes tools/translate/journal.py but its result line does not record the TODO-site delta that .okf/tasks/todo-burndown-metric.md requires for any task touching tools/translate/; add the before/after DS1 TODO totals from tools/todo_summary.py on main versus this branch's build, which should be 0, or state why the change cannot move them since it only adds global-script journal blocks.

- check-done-when: pass - My run of journal_escape and journal_standing_stones passed 2/2; together they check the start and end journal entries for both the escape and the standing-stones quests, and grep confirms each flag comes from the right dialog or area script.
- check-scenarios: pass - The new and extended scenarios watch the translated BALDUR global-script blocks add the entries (journal_escape also has D1RG08's area script set DS_AREA=1008 itself), the expects read journal sections rather than values the scenario set, and prove.json shows base FAIL / head PASS.
- check-loosened: pass - The git diff of tests/ changes no existing expect; journal_escape's total timeout went from 40 to 50 only to fit the new D1RG08 steps added after the old checks.
- check-todo-delta: fail - The branch changes tools/translate/journal.py, but the task's "Result (2026-12-06)" line records no TODO-site before/after totals, which the rule in tasks/todo-burndown-metric.md requires.
- check-followups: n/a - `git diff --name-status main...HEAD -- .okf/tasks/` shows only index.md and this task's own file changed, so no follow-up tasks were filed.

### Verifier fail 2 (2026-12-06)

Reasons: the verifier passed it, but session.py finish refused: journal-escape-stones-ends: ds1: flaky (passed only on rerun): click_look, item_identify, pause_save_quit, talk_click_far_serf journal-escape-stones-ends: ds2: flaky (passed only on rerun): ds2_death_clone_loot, ds2_death_give, ds2_journal_end journal-escape-stones-ends: merge refused (nothing merged), the suite gate (finish-suite-gate): task journal-escape-stones-ends has no `verify: [scenario, ...]` (the scenarios that prove it) and no `verify_none: <reason>` line: add one to its task file and commit

- check-done-when: pass - My `harness.py` run of `journal_escape` and `journal_standing_stones` passed 2/2, and between them they see the start and done entries for both the escape (ESC1/ESC2) and the standing stones (STN1/STN2); the built BALDUR.BCS has the `jqesc2`/`jqstn1`/`jqstn2` blocks.
- check-scenarios: pass - The flags are set by `do`, but the path being tested is the translated BALDUR global-script blocks adding the entries, and the escape end goes through the D1RG08 area script setting DS_AREA=1008 (the only .baf that sets it); the expects read journal sections, not values the scenario set.
- check-loosened: pass - `git diff main...HEAD -- tests/` removes no expect; the only change to an existing setting is `journal_escape`'s total timeout going from 40 to 50 to fit the new D1RG08 steps.
- check-todo-delta: pass - The Result line now records 1609→1609, delta 0, with the reason (journal.py only adds BALDUR blocks), and my `todo_summary.py` run on the branch build (a893d9b9) printed 1609 sites (566 assumed true, 390 skipped, 4284 lines), matching main's 1609.
- check-followups: n/a - `git diff --name-status main...HEAD -- .okf/tasks/` lists only index.md and this task's own file, so the branch files no new tasks.

**Question (workers.py):** the verifier sent this task back 2 times. Fix it by hand, rewrite its "Done when", or merge it anyway (`session.py finish --force`, yours alone)?

**User (2026-12-07):** finish it (interactive session): add the `verify:` line, rerun the gate, merge.
