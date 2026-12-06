---
type: task
title: 'ship: cherry-pick the merged upstream fixes (#2602, #2612, #2614, #2618) and rebuild ship-install'
description: 'Bring GemRB master fixes merged from our PRs onto the ship branch (0.9.5 + our fixes) and rebuild ship-install, so the port can drop its workarounds now and validate against them.'
status: draft
task_state: done
priority: 3
size: S
depends_on: []
touches: [.okf/reference/gemrb-source-build.md]
tags: [gemrb, claude-only, needs-quiet]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-05T14:00:00Z
---

# ship: cherry-pick the merged upstream fixes and rebuild

**Opened (user, 2026-12-05):** players will run whatever GemRB release is current (the port may require e.g. 0.9.6), and we never ship our own GemRB; but we validate now instead of waiting for a release ([Port decisions](/decisions/port-decisions.md), "GemRB version").

## Do
- Cherry-pick onto `D:\Downloads\gemrb\gemrb-wt\ship` the merges of #2602 (`c9226a173`, HaveSpellRES), #2612 (`3b01ed660`, drmtxt2 rest), #2614 (`5022329cc`, missing stance animation) and #2618 (`931d6b835`, IsDualClassedDetailed); resolve conflicts against 0.9.5 and note any commit that needs a backport change.
- With no GemRB running (needs-quiet: the install's files are locked otherwise): `tools/gemrb_build.py D:\Downloads\gemrb\gemrb-wt\ship ship`, then `harness.py --all` and `--all --ds2` on main's game.
- Record the new `ship` head and its commits in [Building GemRB from source](/reference/gemrb-source-build.md), "The ship build".

## Done when
`ship-install` carries the four fixes, both suites pass on it (known flakes aside), and the reference lists them. The workaround-drop tasks then run against it.

## Result (2026-12-05)
- Cherry-picked with `-x` from the PR commits (not the merges) onto `gemrb-wt\ship` (`a09249002`), all clean and signed: `135be7e52` #2602 HaveSpellRES (from `798691ec0`), `d33da9c12` #2618 IsDualClassedDetailed (from `a48314f85`; same one-line change, only the context differs: 0.9.5 names the function `IsDualClassed`, so `patch-id` differs; no backport change), `ed6c74cd2` #2614 missing stance animation (from `9e3a6bc2e`), `db591ffa3` #2612 drmtxt2 rest (from `4b73819a1`). `ship` = `db591ffa3`.
- With no GemRB running, after main's rebuild and baseline: `gemrb_build.py D:\Downloads\gemrb\gemrb-wt\ship ship`: configure 10 s, build 11 s, install 23 s; `ship-install\gemrb_core.dll` rebuilt, `GUIScripts\GUICommon.py:422` has the `bit_length` loop.
- Suites on main's game (`d132d86`, run with main's `tools/harness.py`): DS1 136/136 in 640 s (`-j4`; `click_use_creature` flaky, passed on rerun), DS2 20/20 in 311 s. Main's baseline on the old install had `click_far_object` failing (known flake, [click-far-object-flaky](/tasks/click-far-object-flaky.md)); it passed here.
- Recorded in [Building GemRB from source](/reference/gemrb-source-build.md) "The ship build" and [Repository layout](/reference/repository-layout.md). The workaround-drop tasks (for example [drmtxt2-override-remove](/tasks/drmtxt2-override-remove.md)) can now run against `ship-install`.
