---
type: task
title: 'DS2 REQUEST codes 22-28, 36, 40, 46, 47, 51, 53 and SET_FIELD 7/19/25/33'
description: 'The DS2 build still reports unnamed REQUEST codes (46: 232 lines, 27: 115, 47: 75, 25: 56, 26: 51, ...) and REQUEST 49 fields without a mapping; name each from DSUN.EXE overlay 35 and translate what GemRB can do.'
status: draft
task_state: in-progress
priority: 5
size: M
depends_on: []
touches: [tools/translate/actions.py]
tags: [ds2, translator]
verify: [ds2_shake]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-03T00:00:00Z
---

# DS2 REQUEST codes, the rest

**Opened (agent, 2026-12-03):** from [ds2-request-codes](/tasks/ds2-request-codes.md), which named and mapped 29/30/33/34/37/38/44/49/50/52 ([DS2 REQUEST codes](/reference/ds2-request-codes.md)). The DS2 build's todo reports (2026-12-03) still have: REQUEST 46 (232 lines), 27 (115), 47 (75), 25 (56), 26 (51), 23 (19), 28 (16), 36 (15), 51 (11), 22 (6), 40 (4), 53 (1); and SET_FIELD 19 (212), 25 (171, the script flags byte, combat +0x18), 7 (43), 33 (33).

## Leads (overlay 35 arms, `tools/x86dis16.py --ds2-request N`)
- 25: byte 0x308:[6] = a. 26 / 27: near calls 0x1B9F / 0x1F06 with (a, b). 28: words 0x370:[0x36] = a, [0x34] = b.
- 46: arm 0x25E; 47: arm 0x20B stores cells a, b (x*1000+y) as pixel centres in [43D1..43D5]; 48: arm 0x1DA.
- 36: far call to resident 0x21929 (the view module); 51: cursor-mode query (with 15). 22-24, 40, 41: per-match callbacks ovr35+0x1B7A / 0x2057 / 0x2029 / 0x2085 / 0x214E.
- SET_FIELD 25: if scripts only read the bits back (`obj.25 & n`), mirror it in a variable as other fields are (core.field_formula).

## Done when
Each of these codes has a name in `actions.DS2_REQ` and a row in the reference, and the ones GemRB can do are translated with a scenario.

## Result (agent, 2026-12-06)
**Done:** every code is named in `actions.DS2_REQ` and has a row in [DS2 REQUEST codes](/reference/ds2-request-codes.md) (arms read with `x86dis16.py`, far calls resolved through `ovr-map.py --json`). The ones GemRB can do are translated:
- 27 SHAKE becomes `ScreenShake` (todo lines 103 -> 6; the rest have computed arguments).
- 22 LEAVE_TURN_ORDER and 36 REDRAW_VIEW have nothing to do in GemRB (`DS2_NOOP_REQ`; 6 + 16 lines gone).
- SET_FIELD 7 sets the `F7_<oid>` global that `obj.7` reads (93 -> 55 lines; the rest name computed objects).
- Scenario `ds2_shake` covers SHAKE: D2RG3801's Move55, with debugmode 8 so the action is logged. `--prove` passes (main FAIL, branch PASS).

Follow-ups:
- 23/24/40 work on DS2 conditions: [ds2-request-conditions](/tasks/ds2-request-conditions.md).
- 46/47 draw scripted missiles: [ds2-missile-visuals](/tasks/ds2-missile-visuals.md).
- Fields 19/25/33 are scratch bits: [ds2-field-scratch-bits](/tasks/ds2-field-scratch-bits.md).
- There is no SET_FIELD 7 scenario. The simple site (D2RG3202) is guarded by `InMyArea("DS1014")`, and 1014 is only an info point, so that block never runs. [ds2-info-point-object-guard](/tasks/ds2-info-point-object-guard.md) takes over that scenario.

25 FIRST_STRIKE (initiative), 26 PALETTE_TINT, 28 STORE_PRICES, 51 RESET_MODE and 53 DESTROY_SCENE stay named TODOs: GemRB has no equivalent worth a task now.

`tools/x86dis16.py --ds2-request` was broken (`gamedirs.data_dir` now takes the game); fixed.

**Parked (agent, 2026-12-06, budget):** only the suite receipt is missing. DS1 `--all` passed 136/136 on 21c3eba5, the same translator code as now. Both DS2 `--all` runs (05:00-05:25, with 16 other workers' GemRB instances running) failed `ds2_shake` plus the baseline failures ds2_death_give and ds2_journal_end. `ds2_shake` had passed alone 3 times at 03:58 (including `--prove`) and then failed alone under load. In the failing runs D2RG38's area init stops after `FadeFromColor`: the next action (`SaveObjectLocation`) and the harness's `MoveToPoint` are compiled but never executed. A variant that waits for `DS_AREA` 1056 never sees it either, so the init really stalls. D2RG3A03 (Move27) as another site did not work: `start.pos` there is moved to [5896, 4518].
Next: on a quiet machine (`Get-Process gemrb` empty), run `harness.py ds2_shake`. If it passes, run `harness.py --prove ds2_shake --ds2` and `harness.py --all --ds2`, then set `done`. If it still fails alone, find out why D2RG38's init stops after the fade (compare `run.log` with the 03:58 pass in `build/harness/runs/20261206-035929-ds2_shake`).
