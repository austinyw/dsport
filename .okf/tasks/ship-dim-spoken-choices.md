---
type: task
title: 'ship: backport PR #2675 (dim dialog replies already picked) and rebuild ship-install'
description: 'Cherry-pick the two #2675 commits (8018c62c7 TextArea tint, 4cf52e14d DialogHandler) onto gemrb-wt/ship as a 0.9.5 backport, rebuild ship-install and ship-nogl-install, and run both suites on them.'
status: draft
task_state: done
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

## Progress (Claude, 2026-12-11)
Steps 1, 2 and 4 done; 3, 5 and 6 wait for a quiet machine (7 worker sessions and their GemRB runs were using `ship-install`).
- `gemrb-wt\ship` = `8171d1e7e` (on `d34105d13`), 2 signed `-x` commits: `1d97eff6e` TextArea tint (backport: raw
  `Font::PrintColors*` instead of `unique_ptr`; TextSpan's destructor and `ClearColors` kept), `8171d1e7e` DialogHandler
  (backport: 0.9.5's enhancements window has six options, so the checkbox takes slot 7, free in every game, PST included,
  and the cleanup starts at 26; no `GE_SNAP_PORTWIN`, no speaker-color line). Other `SelectOption` users on 0.9.5
  (`Console.cpp`, GUIScript `emplace_back(i, string)`) build unchanged; `ResRefMap` exists; `TA_LB_SPOKEN` is last in
  the enum and in all 7 `colors.2da`.
- Built into a separate install, `gemrb-build\ship-dim-install` (`ship-install` untouched). Stock BG2:EE, GORAPR loop:
  bit set: first visit 267 px full red, after the loop 0 full red / 294 dim red (0xb40000), hovered 286 px dimmed white,
  moved away 294 dim red again; bit clear (run `ship-dim-off3`): 267 full red before and after, plain hover. Options window
  shows "Dim dialog replies already picked" in slot 7, checked.
- Test tool race: `tools/gemrb_dim_choices_bg2ee_test.py` talks 2 s after `CreateCreatureObjectOffset`; on a loaded
  machine GORAPR was not created yet (`ActionOverride failed for object: gorapr`, no dialog, 2 of 2 bit-clear runs).
  A copy with a 6 s delay passed. Raise the delay in the tool if it is used again.

Left: with no GemRB running, `tools/gemrb_build.py D:\Downloads\gemrb\gemrb-wt\ship ship` and
`ship-nogl ... -DOPENGL_BACKEND=None`, both suites on main's game, record the head in gemrb-source-build.md. (`gemrb-build\ship-dim` and `ship-dim-install` were removed after the check.)

Handed back open (user, 2026-12-11): workers never take `needs-quiet`, so an interactive session does the rest when no workers run.

## Result (Claude, 2026-12-11)
Done on a quiet machine (workers stopped, main's rebuilder idle after its baselines). `ship` = `8171d1e7e`.
- `ship` and `ship-nogl` compiled while main's rebuilder ran, installed once it was idle; both `SOURCE.txt` =
  `8171d1e7e67c4e3047f5e12d456cc3cf24410451` (`ship-nogl` with `-DOPENGL_BACKEND=None`, checked in its CMakeCache).
- Stock BG2:EE on `ship-install` (6 s talk-delay copy of the test): bit set: first visit 267 px full red, after the loop
  0 full / 294 dim red, hovered 286 px dimmed white, moved away 294 dim red; bit clear: 267 full red before and after.
- Suites on main's game `1982a173`: DS1 215/216 in 1087 s (`dialog_event_cell_row` fails, as in main's baseline on
  the previous `ship-install` at 13:51; `area_object_sight` flaky, passed on rerun), 205 runs on `ship-nogl-install`;
  DS2 59/59 in 391 s (main's baseline had `ds2_exit_d2rg01` failing).
- Recorded in [Building GemRB from source](/reference/gemrb-source-build.md) ("The ship build").
