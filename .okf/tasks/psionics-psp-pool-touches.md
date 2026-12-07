---
type: task
title: 'Narrow psionics-psp-pool touches to the files it needs'
description: 'psionics-psp-pool listed the whole darksun GUIScript folder and tests/scenarios, so it overlapped 11 held tasks and could not be claimed; narrow it to the files its design uses.'
status: draft
task_state: done
priority: 3
size: XS
depends_on: []
touches: [.okf/tasks/]
tags: [process]
verify_none: 'board only: no build input, scenario or run tool'
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-07T05:00:00Z
---

# Narrow psionics-psp-pool touches

[psionics-psp-pool](/tasks/psionics-psp-pool.md) touched `gemrb/GUIScripts/darksun` and `tests/scenarios` whole, so `session.py start --task` refused it (overlap with 11 held tasks). Its design (2026-12-07): the pool in actor variables, a new `DSPsionics.py` that charges a power's cost when its innate SPL is depleted and keeps only affordable powers memorized, refilled on rest; max PSP from `pregens.py` / `actors.py`. Touches now: `tools/pregens.py`, `tools/actors.py`, `DSPsionics.py`, `Game.py`, `tests/scenarios/psionics_psp_pool.json`, `.okf/gameplay/psionics.md`. Held overlap checked: none (only `neutralize-poison-ds-poison` holds `tools/spells.py`, which this design avoids).
