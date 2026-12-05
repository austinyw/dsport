---
type: task
title: 'Drop the IsDualClassed monkey-patch once GemRB ships the fix'
description: 'After a GemRB release contains the IsDualClassedDetailed bit-scan fix, delete _IsDualClassedDS, _IsDualClassedDetailedDS, PatchGUICommon and Game.FixGUICommon.'
status: draft
task_state: proposed
parent: dualclass-upstream-mr
priority: 8
size: S
depends_on: [/tasks/dualclass-upstream-mr-submit.md]
touches: [gemrb/GUIScripts/darksun/DSCharGenRules.py, gemrb/GUIScripts/darksun/Game.py]
tags: [gemrb, chargen, cleanup]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-04T00:00:00Z
---
# Drop the IsDualClassed monkey-patch once GemRB ships the fix

## Goal
Stop patching a shared GemRB GUIScript at runtime once the upstream fix ([dualclass-upstream-mr](/tasks/dualclass-upstream-mr.md)) is in the GemRB release dsport ships.

## Context
`DSCharGenRules._IsDualClassedDS` (0.9.5 API) and `_IsDualClassedDetailedDS` (master API) copy GemRB's dual-class check with an unbounded multi-bit scan so the psionicist (ID 22, MULTI bit 21) is found; `PatchGUICommon()` installs them on import and from `Game.FixGUICommon`. Upstream commit on `pr-dualclass-upstream-mr`: `IsDualClassedDetailed: scan all set bits of the class MULTI mask`.

## Approach
Blocked until the PR is merged and the GemRB build dsport ships contains it (0.9.5 does not). Then delete the two copies, `PatchGUICommon`, its call sites and `Game.FixGUICommon`, and the header comment line in `DSCharGenRules.py`.

## Done when
The patch is gone and `chargen_rules` plus the DS1 suite pass on the GemRB build that has the fix.
