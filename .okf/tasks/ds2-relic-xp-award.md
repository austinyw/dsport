---
type: task
title: 'DS2: the relic experience award at the temple statues'
description: 'GPL 124@0x033f-0x0456 (each relic placed on a statue) awards experience from lnum[1]/lbignum[0] sums the translator only partly expresses (TODOs @0x0389, @0x03a8, PRINT_NUMBER @0x0408); make the award and its message match DS2.'
status: draft
task_state: open
priority: 5
size: S
depends_on: [/tasks/ds2-temple-statues.md]
touches: [tools/translate/core.py, tools/translate/actions.py]
tags: [ds2, translator]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-03T00:00:00Z
---

# DS2: the relic experience award at the temple statues

**Opened (agent, 2026-12-03):** from [ds2-temple-statues](/tasks/ds2-temple-statues.md).

## Context
- GPL 124: relics 1-3 give lbignum[0] = 25000, lnum[1] = 1 (`AWARD(32766, 25000)`); the fourth adds 420000 / 14 awards, +150000 / +5 if `RANGE(gname[5], name(-2))`, +60000 / +2 for each of gnum[21] bits 1 and 2 clear, then a WHILE loop of `AWARD(32766, 30000)` lnum[1] times. "Each party member receives <n> experience points!" prints lbignum[0].
- Translated (D2RG440A-D): `lnum[1] + 14` is now `IncrementGlobal("L124N01",..,14)` (bafbuild: `x = x +/- k` with x unknown, ds2-temple-statues), but the RANGE and gnum[21] IFs are skipped, PRINT_NUMBER has no mapping; dialog S124BBDB then awards 25000 only when L124N01 = 1, else sets a resume var.
- `REQUEST(5, gname[12])` (toggle state of OTHER after SET_OTHER(gname[8])) is also untranslated there.

- **Harness failure this causes** (2026-12-03): `ds2_journal_end` passes all 28 expects but FAILs on "trace var mismatch" at the fourth relic's S124BBDB: the harness takes its continue as transition 1 (`!Global("L124N01",..,1)`, sets DTS124BBDB = 2 and PW80EA0637), and its var diff shows L124N01 1 -> 12 (the PW80EA0637 award loop counting down from 1 + 14), yet DT is not 2 at the end of the run. Likely order: the dialog's transition is picked while L124N01 is still 1 (before or after `IncrementGlobal(14)`?), so engine and harness disagree. Before the IncrementGlobal fix it was the same mismatch with L124N01 1 -> 0. Check `GN077 > 3` block order in D2RG440A-D (`IncrementGlobal("L124N01",..,14)` then `StartDialogOverride("S124BBDB")`) against when GemRB evaluates the continue transition.

## Done when
Each relic placement gives the DS2 award (a scenario checks the XP), the message shows the amount, and `ds2_journal_end` passes with no trace mismatch.
