---
type: task
title: 'ship: backport PR #2675 (dim dialog replies already picked) and rebuild ship-install'
description: 'Cherry-pick the two #2675 commits (8018c62c7 TextArea tint, 4cf52e14d DialogHandler) onto gemrb-wt/ship as a 0.9.5 backport, rebuild ship-install and ship-nogl-install, and run both suites on them.'
status: draft
task_state: open
priority: 3
size: M
parent: upstream-dim-spoken-dialog-choices
depends_on: [/tasks/upstream-dim-spoken-dialog-choices-submit.md]
touches: [.okf/reference/gemrb-source-build.md]
tags: [gemrb, needs-quiet]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-11T18:00:00Z
---

# ship: backport PR #2675 and rebuild `ship-install`

User request (2026-12-11): pull the #2675 change into our build now, as was done for the fade fix (#2653) before it merged, so
[ds-dim-spoken-choices-enable](/tasks/ds-dim-spoken-choices-enable.md) can turn it on in the port.

PR https://github.com/gemrb/gemrb/pull/2675 (open), branch `pr-dim-spoken-choices` in `D:\Downloads\gemrb\gemrb-wt\pr-dim-spoken-choices`,
2 signed commits on upstream/master `56871aa4a`, head `4cf52e14d` (round 2: the dim is a tint, `TA_LB_SPOKEN` = 0xb4b4b4ff):
- `8018c62c7` `TextArea: let each SelectOption tint its text`
- `4cf52e14d` `DialogHandler: dim dialog replies already picked`

## Do
1. In `D:\Downloads\gemrb\gemrb-wt\ship` (`d34105d13`, 0.9.5 plus our pending fixes), cherry-pick both with `-x` (signed).
   Expect conflicts: all ten touched source files differ between `ship` and `56871aa4a` (334+/277-, mostly 0.9.5 vs
   master context such as license headers and `Holder<>` vs raw pointers). Keep the change itself identical; note each
   backport difference in the commit body, as the #2588 and #2620 backports did.
2. Check the 0.9.5 parts the change relies on: `SelectOption` users (`Console.cpp`, any GUIScript binding), the
   `TextSpan::DrawContentsInRegions` color lookup, `GUIColors` enum order vs the 0.9.5 `colors.2da` rows
   (`TA_LB_SPOKEN` goes last in both), and `GUIOPTExtra.OpenGUIEnhancementsWindow`'s slot cleanup in 0.9.5.
3. With no GemRB running (`needs-quiet`): `tools/gemrb_build.py D:\Downloads\gemrb\gemrb-wt\ship ship`, then
   `ship-nogl` (`-DOPENGL_BACKEND=None`), so both `SOURCE.txt` stamps match.
4. `tools/gemrb_dim_choices_bg2ee_test.py <ship-install> <name> on|off 150 291` on stock BG2:EE: the looped reply is
   dimmed (0xb40000) with the bit set, unchanged with it clear.
5. Both suites on main's game: `harness.py --all` and `harness.py --all --ds2`.
6. Record the new `ship` head and commits in [Building GemRB from source](/reference/gemrb-source-build.md) ("The ship build").

## Done when
`ship-install` and `ship-nogl-install` carry both commits, the BG2:EE check passes, both suites pass, and
`gemrb-source-build.md` lists the new `ship` head.
