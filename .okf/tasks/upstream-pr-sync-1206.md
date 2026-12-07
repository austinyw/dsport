---
type: task
title: 'Sync the board with GitHub: upstream PRs merged 2026-12-05/06'
description: 'The user reported all upstream PRs merged; check every PR of ours against GitHub, record the merges in the GemRB reference, close the -submit tasks and file the ship cherry-pick.'
status: draft
task_state: done
priority: 3
size: XS
depends_on: []
touches: [.okf/reference/gemrb-reference.md, .okf/tasks/]
tags: [gemrb, upstream]
verify_none: 'docs and board only: no build input, scenario or run tool changed'
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-06T22:00:00Z
---

# Sync the board with GitHub: upstream PRs merged 2026-12-05/06

## Result
- `gh pr list -R gemrb/gemrb --author @me --state all`: 26 PRs, **25 merged, 1 open**. #2643 (NextTriggerObject in dialog conditions) is still open: mergeable, SonarCloud gate passed, no review comment yet.
- Merged since the last sync, all by lynx, issues closed: #2616 (after two review rounds; lynx: "my bad, it's an actual trigger"), #2620, #2626, #2628, #2630, #2632, #2634 (~14:40 UTC), #2637, #2639, #2641, #2645, #2647 (~20:52 UTC). Merge SHAs recorded in [GemRB reference](/reference/gemrb-reference.md), which still had #2616 and the batch of five as **open** and had no entries for the batch of six.
- Batch of six checked: each PR head equals the local `pr-*` head in `D:\Downloads\gemrb\gemrb` (`1ee9b571d`, `31bd34e3e`, `1493343de`, `0152f25cf`, `e71001db2`, `900dfe4c8`), and each issue (#2636-#2646) ends with `A fix is ready: PR #<n>.`. Their six `-submit` tasks, still `needs-user`, are now `done`.
- Filed [ship-merged-upstream-fixes-1206](/tasks/ship-merged-upstream-fixes-1206.md) (open): `ship` is `db591ffa3` with 8 of our fixes; the 11 merged since (all but #2630, already on it) are not on it. It folds in the proposed [ship-next-trigger-object](/tasks/ship-next-trigger-object.md).
- Not changed: the `-submit` tasks whose PRs were never opened (`upstream-all-pcs-dead-crash`, `-dualclass-lookup-guards`, `-live-tests-windows`, `-mapreverb-*`, `-savegame-args-fix`, `-win32-opendir-long-path-leak`) stay `needs-user`; no PR of ours exists for them.
