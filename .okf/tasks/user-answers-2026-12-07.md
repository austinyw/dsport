---
type: task
title: 'User answers 2026-12-07: eleven needs-user questions'
description: 'Record the user''s answers to the needs-user list of 2026-12-06: DS2 sub-maps, FLI cinematics, DS2 heal weights, XP share, DS2 portraits, fade underflow, point overrun fold, kb-section-reader, baseline regressions, music ear check, thri-kreen review.'
status: draft
task_state: done
priority: 3
size: XS
depends_on: []
touches: [.okf/tasks/, .okf/decisions/port-decisions.md]
tags: [process]
verify_none: 'board and docs only: no build input, scenario or run tool'
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-07T00:40:00Z
---

# User answers 2026-12-07

Each answer is written into its task under "Answer (user, 2026-12-07)".

1. [ds2-sub-map-regions](/tasks/ds2-sub-map-regions.md): option 2, split multi-sub-map regions into separate areas. `open` (plan it as several tasks first).
2. [ds2-area-transition-cinematics](/tasks/ds2-area-transition-cinematics.md): option 1, the task now covers `2.FLI`-`4.FLI` with CD tracks 38-40; retitled. `open`.
3. [ds2-dscombat](/tasks/ds2-dscombat.md): option 2, give Cure Serious Wounds and Steal Breath a weight (a port decision against DS2's weight 0). `open`.
4. [xp-share-ds-divisor](/tasks/xp-share-ds-divisor.md): option 1, keep GemRB's rule. `done`; row "Kill XP share" in [Port decisions](/decisions/port-decisions.md).
5. [ds2-pc-figure-portraits](/tasks/ds2-pc-figure-portraits.md): a face; the model follows race/class/sex; any face may be picked. `open`; row "DS2 portraits" in Port decisions.
6. [upstream-fadefromcolor-underflow](/tasks/upstream-fadefromcolor-underflow.md): both, an upstream PR and a `ship` cherry-pick. `open`.
7. [upstream-text-point-param-overrun](/tasks/upstream-text-point-param-overrun.md): fold into upstream-text-param-blind-skips only if it does not weaken that PR, else reject. `open`.
8. [kb-section-reader](/tasks/kb-section-reader.md): yes, the measurement moves to kb-section-usage-check. `done` (code on main since `319e5656`).
9. baseline-regression-2026-12-06-1/-2/-3: "leave it open until its known. closing would be premature." `open`, depending on [ds2-temple-creature-script-size](/tasks/ds2-temple-creature-script-size.md) and [ds2-d2rg44-load-hang](/tasks/ds2-d2rg44-load-hang.md); a suite run on main after those decides.
10. [music-gm-render](/tasks/music-gm-render.md): "A is still the best one ... with _dry being closest". `open`: find what differs between A's render and the build's other than the reverb level.
11. [sprite3d-thrikreen-model-review](/tasks/sprite3d-thrikreen-model-review.md): better, but grasshopper-like; longer gangly arms, more orange than green. `done`; follow-up [sprite3d-thrikreen-arms-colour](/tasks/sprite3d-thrikreen-arms-colour.md) (open).
