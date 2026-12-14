---
type: task
title: 'DS2 baseline regression: ds2_click_warrior_talk, ds2_tapestry now fail on main'
description: 'main''s DS2 baseline lost 2 scenario(s) that passed before; merged since: sprite3d-sd-textures, ds2-talk-locals-persist, ds-dim-spoken-choices-enable, difficulty-voice-cues, ds2-bcs-shared-tail-units, difficulty-voice-cues-apply, gap-toggle-state-rest, psionics-power-ranks, gemrb-live-usage-review, bafbuild-side-if-instant-writes, ds2-start-hp-gold-source, psionics-share-strength-drop, ui3d-panels, ui-journal-tabs-polish, gap-cond-register-leftovers, instant-sets-unheld-blocks-audit, baseline-regression-2026-12-12-1, ds-party-death-screen, ds2-haste-any-side, ds1-joining-npc-weapon-cache, demo-creatures-drop, gap-cond-engine-lnum, loot-window-bone-frame, installer-gemrb-flatpak, note-window-paper-frame, psionics-use-ui, ds2-chargen-levels, stage-a-seed-share-check, ds2-request-game-over-decode, resume-task-brief, gap-cond-get-los, installer-gemrb-flatpak-shortcut, dso-new-art-door-renders, ds2-fli-flag-6298, ds2-attack-routine-conditions, gemrb-live-python-eval, harness-click-unseen-target, gap-area-object-triggers, baf-continue-atoms-instant-writes, items3d-icons-ds2, ds2-automap-marker-stretch, upstream-hide-light-unsigned-wrap, ds2-exit-d2rg01-flake, art-free-gear-adopt, psionics-pm-exact-amounts, ds2-default-party-priest-books-higher, music-gm-macos-apply, ds2-automap-magenta-repaint, psionics-psionic-defence, workers-claim-race, ranged-material-to-hit-once, items3d-icon-variety, item-info-paper-frame, loot-window-overflow-scroll, difficulty-story-sound, psionics-pregen-ranks, ds2-start-menu-music, ds1-multi-class-name-order, ds1-level1-priest-spell-effects, gap-cond-get-status, art-concept-thrikreen-four-arms-run, upstream-light-level-tint-negative, ds2-area-template-trace, ds2-tile-minimap-magenta, sprite3d-sd-textures-run, ds2-two-weapon-low-dex-bonus, stage-a-seed-gap-fail-hint, ds-party-death-followup, area3d-cliff-geometry, ie-area-art-reference, drag-select-box-frozen, d1rg08-rope-spot-dialog-stuck.'
status: draft
task_state: done
priority: 1
size: S
depends_on: []
touches: [tools/translate/core.py, tools/translate/driver.py]
tags: [testing, regression, baseline]
verify: [ds2_click_warrior_talk, ds2_tapestry]
generated:
  by: tools/mainbuild.py (baseline-regression-task)
  at: 2026-12-13T07:11:18Z
---

# DS2 baseline regression on main (2026-12-13)

**Opened (mainbuild, 2026-12-13):** the baseline `harness.py --all --ds2` run on main
found scenarios failing that passed in the previous baseline. Each merge passed its targeted `--gate` receipt before
merging; main's post-merge full suite caught the regression.

## Context
- Lost scenarios: `ds2_click_warrior_talk`, `ds2_tapestry`
- Merged since the previous baseline: sprite3d-sd-textures, ds2-talk-locals-persist, ds-dim-spoken-choices-enable, difficulty-voice-cues, ds2-bcs-shared-tail-units, difficulty-voice-cues-apply, gap-toggle-state-rest, psionics-power-ranks, gemrb-live-usage-review, bafbuild-side-if-instant-writes, ds2-start-hp-gold-source, psionics-share-strength-drop, ui3d-panels, ui-journal-tabs-polish, gap-cond-register-leftovers, instant-sets-unheld-blocks-audit, baseline-regression-2026-12-12-1, ds-party-death-screen, ds2-haste-any-side, ds1-joining-npc-weapon-cache, demo-creatures-drop, gap-cond-engine-lnum, loot-window-bone-frame, installer-gemrb-flatpak, note-window-paper-frame, psionics-use-ui, ds2-chargen-levels, stage-a-seed-share-check, ds2-request-game-over-decode, resume-task-brief, gap-cond-get-los, installer-gemrb-flatpak-shortcut, dso-new-art-door-renders, ds2-fli-flag-6298, ds2-attack-routine-conditions, gemrb-live-python-eval, harness-click-unseen-target, gap-area-object-triggers, baf-continue-atoms-instant-writes, items3d-icons-ds2, ds2-automap-marker-stretch, upstream-hide-light-unsigned-wrap, ds2-exit-d2rg01-flake, art-free-gear-adopt, psionics-pm-exact-amounts, ds2-default-party-priest-books-higher, music-gm-macos-apply, ds2-automap-magenta-repaint, psionics-psionic-defence, workers-claim-race, ranged-material-to-hit-once, items3d-icon-variety, item-info-paper-frame, loot-window-overflow-scroll, difficulty-story-sound, psionics-pregen-ranks, ds2-start-menu-music, ds1-multi-class-name-order, ds1-level1-priest-spell-effects, gap-cond-get-status, art-concept-thrikreen-four-arms-run, upstream-light-level-tint-negative, ds2-area-template-trace, ds2-tile-minimap-magenta, sprite3d-sd-textures-run, ds2-two-weapon-low-dex-bonus, stage-a-seed-gap-fail-hint, ds-party-death-followup, area3d-cliff-geometry, ie-area-art-reference, drag-select-box-frozen, d1rg08-rope-spot-dialog-stuck
- Previous baseline: 2026-12-12 07:15:08 at main 704e3e813f9719ec199efde6d4623647c4383c1a (65/66 passed in 456s (-j4, 7 lib), reruns 31s)
- This baseline: 2026-12-13 02:11:18 at main 41de2e03cd874fede81a38550fb69c9dbb24a734 (77/79 passed in 484s (-j4, 7 lib), reruns 53s)
- Full output: `build/baseline-ds2.txt`; result `build/baseline-ds2.json` (both overwritten by the next
  baseline: copy what you need first).

## Approach
1. Rerun each lost scenario alone in a worktree (`tools/harness.py --ds2 <name>`) to rule out a flake.
2. More than one merge landed since the previous baseline (sprite3d-sd-textures, ds2-talk-locals-persist, ds-dim-spoken-choices-enable, difficulty-voice-cues, ds2-bcs-shared-tail-units, difficulty-voice-cues-apply, gap-toggle-state-rest, psionics-power-ranks, gemrb-live-usage-review, bafbuild-side-if-instant-writes, ds2-start-hp-gold-source, psionics-share-strength-drop, ui3d-panels, ui-journal-tabs-polish, gap-cond-register-leftovers, instant-sets-unheld-blocks-audit, baseline-regression-2026-12-12-1, ds-party-death-screen, ds2-haste-any-side, ds1-joining-npc-weapon-cache, demo-creatures-drop, gap-cond-engine-lnum, loot-window-bone-frame, installer-gemrb-flatpak, note-window-paper-frame, psionics-use-ui, ds2-chargen-levels, stage-a-seed-share-check, ds2-request-game-over-decode, resume-task-brief, gap-cond-get-los, installer-gemrb-flatpak-shortcut, dso-new-art-door-renders, ds2-fli-flag-6298, ds2-attack-routine-conditions, gemrb-live-python-eval, harness-click-unseen-target, gap-area-object-triggers, baf-continue-atoms-instant-writes, items3d-icons-ds2, ds2-automap-marker-stretch, upstream-hide-light-unsigned-wrap, ds2-exit-d2rg01-flake, art-free-gear-adopt, psionics-pm-exact-amounts, ds2-default-party-priest-books-higher, music-gm-macos-apply, ds2-automap-magenta-repaint, psionics-psionic-defence, workers-claim-race, ranged-material-to-hit-once, items3d-icon-variety, item-info-paper-frame, loot-window-overflow-scroll, difficulty-story-sound, psionics-pregen-ranks, ds2-start-menu-music, ds1-multi-class-name-order, ds1-level1-priest-spell-effects, gap-cond-get-status, art-concept-thrikreen-four-arms-run, upstream-light-level-tint-negative, ds2-area-template-trace, ds2-tile-minimap-magenta, sprite3d-sd-textures-run, ds2-two-weapon-low-dex-bonus, stage-a-seed-gap-fail-hint, ds-party-death-followup, area3d-cliff-geometry, ie-area-art-reference, drag-select-box-frozen, d1rg08-rope-spot-dialog-stuck). Bisect over those merge commits in a worktree: check out each merge commit (or revert one merged slug at a time), rebuild with `tools/build_ds2.py`, and run `tools/harness.py --ds2 <scenario>` on each build to isolate the breaking merge.
3. Fix it, or file a task for the merged slug's owner area and revert there.

## Done when
- `tools/harness.py --ds2 --all` on main passes every scenario listed above.

## Findings (worker, 2026-12-13; parked: budget spent while the machine-wide Stage A build pool was full)
- Both failures reproduce alone at c44019d8 (`harness.py --ds2 <name>`): not a flake.
- **Breaking merge: b703b980 gap-cond-get-status** (it only ran the DS1 suite). Bisected with tools/ from each
  merge plus `build_ds2.py a 32` (partial Stage A, ~2 min when a pool slot is free): at 59a29b0c (merge before it)
  `S163EA68.d` has 215 `Yes` replies and G1550001 16 states; at b703b980 9 replies and 1312 states (HEAD: 10 replies, 558).
- **ds2_click_warrior_talk**: the dialog is right (DS123 still says "Go away. I can't talk while I'm on duty."),
  but the new RAND comparisons (`RandomNumLT(100,26)` + `RandomNum(3,k)` lines for DS110..DS113) add root states,
  so DS123's page moved from s12 to s20. Scenario fix only: expect `DTG1550001` 20001 (or better, check the
  page text / `Name("DS123")` page so state numbers do not matter).
- **ds2_tapestry**: a real regression. GPL 163@0x0246 `RAND(99) < 50` (was untranslatable -> assumed true, no fork)
  now forks, the dialog grows past the builder's limits, and the driver's retry ladder (driver.py `tries`,
  ~line 676 parallel / ~890 serial) falls to `collapse=True`: the text-free `IF gflag[388]` at 163@0x1205 becomes a
  script call, gflag[21] turns OPAQUE, and 163@0x12bd `IF(gflag[21])` is "assumed true" (TODO line in
  S163EA68.d). That drops the `else` branch (163@0x131d..: `gnum[21] |= 64`, `TELEPORT` to region 51/60), so
  'Yes' no longer takes the party to D2RG3C. Old s6 had 215 guarded Yes variants (GF388/GF021/GF284/GN026 tests).
- Unverified fix idea: add a retry step before the collapse ones that builds with RAND comparisons untranslated
  (the pre-b703b980 behaviour: `formula` raises Untranslatable for `RAND op c`, i.e. assumed true), e.g. a
  `C.RAND_CMP` flag cleared by the driver for that try. Confirm with a debug line in the `tries` loop which try
  S163EA68 lands on (expected: `(0, True, True)`). Then rebuild DS1+DS2 (`ab`), rerun ds2_tapestry,
  ds2_click_warrior_talk and gap-cond-get-status's `verify:` scenarios.
- Bisect helper used: check out `tools` from a rev, `build_ds2.py a 32`, `git checkout HEAD -- tools`, count
  `EXIT  // Yes` in work/ds2/src/dlg/S163EA68.d. NB: `a 32` swaps work/ds2/src to region 32 only: rebuild with
  `build_ds2.py ab` before running other DS2 scenarios.

## Result
Added `core.RAND_CMP` and retried too-big dialogs with `rand_cmp=False` at `WIDEN, 1, 0` before `collapse=True` in `driver.py`, so `S163EA68` keeps its seeded `lnum[0..2]` (`D2RG3C` teleport) and `G1550001` stays at `s12` with no scenario edits; both DS1 and DS2 targeted gates pass (`ds2_click_warrior_talk`, `ds2_tapestry`). `todo_summary.py`: DS1 989 -> 976 sites (195 -> 197 conditions assumed true, 224 -> 224 bodies skipped); DS2 3595 -> 3565 sites (720 -> 724 conditions assumed true, 667 -> 667 bodies skipped; `lnum[N]` OPAQUE 422 -> 416).
