---
type: task
title: 'Drop the IsDualClassed monkey-patch once GemRB ships the fix'
description: 'After a GemRB release contains the IsDualClassedDetailed bit-scan fix, delete _IsDualClassedDS, _IsDualClassedDetailedDS, PatchGUICommon and Game.FixGUICommon.'
status: draft
task_state: in-progress
parent: dualclass-upstream-mr
priority: 8
size: S
depends_on: [/tasks/ship-merged-upstream-fixes.md]
touches: [gemrb/GUIScripts/darksun/DSCharGenRules.py, gemrb/GUIScripts/darksun/Game.py]
tags: [gemrb, chargen, cleanup]
verify: [chargen_rules]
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

## Open question (2026-12-04)
Claimed by an unattended worker on 2026-12-04 because `depends_on` (the submit task) is `done`, but the real gate is not met: `gh api repos/gemrb/gemrb/pulls/2618` says `state: open, merged: false`, and the latest GemRB release is still v0.9.5 (2026-03-23), which lacks the fix. Nothing was changed.

**User:** set this back to `open` once PR #2618 is merged and the GemRB build dsport ships contains it (or tell us to drop the patch against a master build). Until then the monkey-patch must stay.

Note (2026-12-05): #2618 is merged into GemRB master (`931d6b835`); still waits for a GemRB release the port ships.

**Reopened (user, 2026-12-05):** no longer waits for a GemRB release. Players will run a release new enough to have the fix (the port may require it), so drop the workaround once [ship-merged-upstream-fixes](/tasks/ship-merged-upstream-fixes.md) has put the fix on `ship-install`, and validate there.

## Result (2026-12-06)
- Deleted `_IsDualClassedDS`, `_IsDualClassedDetailedDS`, `PatchGUICommon` (and `_patched_guicommon`) and the header comment from `DSCharGenRules.py`, plus the now-unused `CommonTables` import (shared `GUICommon` loads it on import) and `MC_WAS_ANY_CLASS`. `PatchGUICommon` also installed `PatchSetupHP`; that stays, called at module level and from `FinalizePC`.
- `Game.FixGUICommon` became `Game.UseDSSetupHP`, which still imports `DSCharGenRules` at game start so the SetupHP override covers the shared `LevelUp.py`.
- Docs updated: [Character rules](/gameplay/character-rules.md), [GemRB reference](/reference/gemrb-reference.md).
- On `ship-install` (`db591ffa3`, has #2618 as `d33da9c12`): `chargen_rules` passes (its `IsDualClassed(Detailed)` CLASS13 assert runs before `FinalizePC`, and all FinalizePC expects pass).
- Suites on `ship-install`: DS1 `--all` 138/138 (681 s); DS2 `--all --ds2` 21/21 (381 s) on the second run. The first DS2 run had `ds2_death_give` time out at 242-246 s in parallel, with the same steps done as main's 207 s pass (the slow D2RG44 trip, pitfalls). It passed alone in 199 s and in the rerun.
