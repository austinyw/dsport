---
type: task
title: 'Upstream: maps missing from reverbs.2da get no reverb instead of the area-type fallback'
description: 'Map::MapReverb::obtainProfile returns 0 (NO_REVERB, reverb off) for a map that reverbs.2da does not list, but EFX_PROFILE_REVERB_INVALID (area-type fallback) when the table is missing; AREImporter says 0 should mean "use an area-type heuristic".'
status: draft
task_state: proposed
priority: 8
size: S
parent: upstream-mapreverb-profile-gaps
depends_on: [/tasks/upstream-mapreverb-profile-gaps.md]
touches: [gemrb-wt/pr-mapreverb-unlisted-maps]
tags: [gemrb, upstream, audio, claude-only]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-05T12:00:00Z
---

# Upstream: unlisted maps get no reverb

Found by `/code-review medium` of [upstream-mapreverb-profile-gaps](/tasks/upstream-mapreverb-profile-gaps.md) (2026-12-05, master 722720dd5, `gemrb/core/MapReverb.cpp`):
- `obtainProfile` starts `configValue` at 0 and returns it when the map has no `reverbs.2da` row (or its ID is 19+). The constructor treats 0 as "reverb disabled", so e.g. a BG2 dungeon with no row and a 0 ARE reverb field is dry instead of getting `EFX_PROFILE_DUNGEON`. With no `reverbs.2da` at all it returns INVALID and the fallback runs: the two cases disagree.
- Possible fix: start at `EFX_PROFILE_REVERB_INVALID`. Check first whether the original engines play unlisted areas dry (BG1/BG2 `reverbs.2da` are meant to be complete?) and count the areas each game would change; this changes how they sound, so the PR must say which areas.
- Same file: unknown ENVIRONMENT names in `reverb.2da` (any `EFX_REVERB_*` preset besides the six mapped) also leave reverb off while returning a valid profile; consider mapping the rest or returning INVALID. Separate commit or separate PR.
- Separate question: `unhardcoded/bgee/reverbs.2da` is a byte copy of BG2's table, while BG1 has its own; BGEE probably should use BG1's area mapping. Check against BGEE's own data before proposing.
