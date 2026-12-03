---
type: task
title: 'Upstream PR: MapReverb ignores STONEROOM rows and has an off-by-one row check'
description: 'Map::MapReverb::loadProperties only maps ARENA/AUDITORIUM/CITY/FOREST/ROOM, so reverb.2da''s STONEROOM rows get no reverb; and `reverbIdx > GetRowCount()` should be `>=`, so an index equal to the row count reads past the table and skips the environment fallback.'
status: draft
task_state: open
priority: 9
size: S
depends_on: [/tasks/upstream-openal-sticky-reverb-error.md]
touches: [gemrb-wt/pr-mapreverb-profile-gaps]
tags: [gemrb, upstream, audio, claude-only]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-02T23:30:00Z
---

# Upstream PR: MapReverb profile gaps

**Upstream workflow (user decision, 2026-12-01):** as in [GemRB upstream MR conventions](/reference/gemrb-upstream-mrs.md): change, test, commit on `pr-<slug>`, `/code-review medium`, `tools/upstream_check.py lint` exit 0, issue + PR text in `D:\Downloads\gemrb\pr-text\`, then `needs-user`.

## Goal
Every `reverb.2da` row gets the reverb it names, and out-of-range profile IDs use the environment fallback.

## Context
- Found by `/code-review medium` of [upstream-openal-sticky-reverb-error](/tasks/upstream-openal-sticky-reverb-error.md) (2026-12-02), master a6e366082, `gemrb/core/MapReverb.cpp`:
  - `loadProperties`: the name chain lacks `STONEROOM` (rows Small/Med/Large_Stone_Rm), which keeps the constructor's disabled GENERIC properties: no reverb. `EFX_REVERB_STONEROOM` exists in `MapReverb.h`. Check how many areas map to profiles 9-11 in `unhardcoded/*/reverbs.2da` (and IWD/PST ARE reverb IDs) for the issue text.
  - `if (reverbIdx > reverbs->GetRowCount())` should be `>=` (shared `reverb.2da` has 19 rows, 0-18; `EFX_MAX_REVERB_PROFILE_INDEX` is 19, so `obtainProfile` already filters 19+, but ARE reverb IDs are not filtered).
- Two separate commits (one logical change each). Adding STONEROOM changes how those areas sound: say so and compare with the original games if possible.
- Depends on the source task because both touch `MapReverb.cpp::loadProperties`.

## Done when
Commits on `pr-mapreverb-profile-gaps` are ready to push; `task_state: needs-user`.
