---
type: task
title: 'ship: cherry-pick the merged upstream fixes (#2602, #2612, #2614, #2618) and rebuild ship-install'
description: 'Bring GemRB master fixes merged from our PRs onto the ship branch (0.9.5 + our fixes) and rebuild ship-install, so the port can drop its workarounds now and validate against them.'
status: draft
task_state: open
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
