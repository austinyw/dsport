---
type: task
title: 'Check GemRB pull requests against our planned upstream patches'
description: 'Survey gemrb/gemrb open PRs and master commits since b33f0e7 for overlap with the five upstream patches dsport plans to offer.'
status: draft
task_state: done
priority: 2
size: S
depends_on: []
touches: [.okf/tasks/check-gemrb-prs.md, .okf/tasks/upstream-fullscreen-cursor.md, .okf/tasks/upstream-fullscreen-window-size.md, .okf/tasks/bcs-upstream-patch.md, .okf/tasks/drmtxt2-upstream-mr.md, .okf/tasks/dualclass-upstream-mr.md]
tags: [gemrb, upstream, pr]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-01T12:00:00Z
---

# Check GemRB pull requests against our planned upstream patches

## Goal
Know, before staging any upstream PR, whether upstream already fixed the bug or is reworking the same code ([GemRB upstream MRs](/reference/gemrb-upstream-mrs.md), pitfall 5: collisions with active refactors).

Result (2026-12-01): no collisions, and all five bugs are still on master. The user's account has no PRs on gemrb/gemrb yet. Only the BCS patch needs a rebase, because the September `Holder` refactor changed the code around `GameScript::CacheScript`.

## Findings (checked with `gh`, 2026-12-01)
- **Open PRs** (4): #2580 (Android touch, touches `SDL20Video.cpp` only for touch coordinates), #2506 (world map hover), #1788 (GUIScript refactor draft, last update 2026-03-03), #1287 (demo). #1788 shows `IsDualClassed` and `RestParty` only as unchanged context lines. None overlaps our patches.
- **Master since b33f0e7** (2026-03-23, 855 commits ahead):
  - Dual-class: `GUICommon.py` was reworked 2026-03-31 to 04-01 (`IsDualClassedDetailed`, `IsDualClassed` shorthand), but master still loops `for i in range (1,16)`. The fix still applies, but write it against master.
  - drmtxt2: master `Game.cpp:1977` still dereferences `GetResourceStream("drmtxt2", …)` unchecked.
  - Fullscreen (both): the `Video.cpp` (e2e042e1f, 813b82d48) and `SDLVideo.cpp` (9d3fd9288) commits are outside the fullscreen code.
  - BCS: `CacheScript` still reads with `stream->ReadLine` (master `GameScript.cpp:1831`). Commits 90dab6cd1 to eb909dd04 (2026-09) switched script objects to `Holder`, so rebase the patch onto master.
- Re-check right before opening each PR: `gh pr list -R gemrb/gemrb --state open` and `gh api "repos/gemrb/gemrb/commits?path=<file>&since=<date>"`.
