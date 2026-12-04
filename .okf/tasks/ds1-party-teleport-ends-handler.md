---
type: task
title: 'DS1: a party TELEPORT should end the handler'
description: 'The region 38 sewer handler (GPL 60@0x09bb) TELEPORTs the party to 40 (97,4) and then again to (88,4) or (68,3): the translated script runs both, so the party ends at the second spot.'
status: draft
task_state: done
priority: 3
size: S
depends_on: []
touches: [tools/translate/actions.py, tools/translate/bafbuild.py, tools/translate/dlgbuild.py, tests/scenarios/yes_no_exit.json]
tags: [ds1, translator, exits]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-03T00:00:00Z
---

# DS1: party TELEPORT ends the handler?

**Opened (agent, 2026-12-03):** from [ds1-exits-follow-calls](/tasks/ds1-exits-follow-calls.md). GPL 60@0x09bb (D1RG26 Exit1-5, the sewer prompt): `IF gname[1] > 50: TELEPORT 32766, 40, 97, 4` with no EXIT_GPL after it, then `IF lflag[13]: TELEPORT 32766, 40, 88, 4 ELSE TELEPORT 32766, 40, 68, 3`. A recorded yes_no_exit run (`--record`) shows each member travelled twice: `D1RG28 [4680.216]`, then `[4248.216]`. The same handler was a proximity script before; it ran the same way.

## Do
- Find out whether DS1 stops a GPL handler at a party TELEPORT (the area change), e.g. in DSUN.EXE's TELEPORT opcode, or whether the second TELEPORT really wins in the original.
- If the first wins, end the translated block after a party TELEPORT (bafbuild) and extend yes_no_exit to check Player1's cell in D1RG28.

## Done when
The party lands where the original puts it, or this file says why the second TELEPORT is right.

**Result (2026-12-03):** Verified in DS1 `DSUN.EXE` (`043D:1EAE` -> `7372:0857` -> `7155:1487` -> `039D:0000` -> `043D:0001`): a cross-region party `TELEPORT` runs `MAS <region>` via the non-reentrant `gpl_run`, overwriting the single global GPL VM state (`3781:`) and code buffer so the caller never resumes (same-region party `TELEPORT`s return normally). Added `actions.ends_handler` and wired it into `dlgbuild` and `bafbuild` to end DS1 paths after a cross-region party `TELEPORT`, extended `yes_no_exit` to check Player1's landing cell `(97,4)` (`[4680,216]`) in `D1RG28`, documented the rule in [GPL semantics](/translation/gpl-semantics.md), and verified 130/130 scenarios pass (`harness.py --all -j4`).
