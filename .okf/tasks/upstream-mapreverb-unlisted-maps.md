---
type: task
title: 'Upstream: maps missing from reverbs.2da get no reverb instead of the area-type fallback'
description: 'Map::MapReverb::obtainProfile returns 0 (NO_REVERB, reverb off) for a map that reverbs.2da does not list, but EFX_PROFILE_REVERB_INVALID (area-type fallback) when the table is missing; AREImporter says 0 should mean "use an area-type heuristic".'
status: draft
task_state: done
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

## Result (2026-12-05): no PR, closed
Checked against stock data with `tools/ie_area_reverb_scan.py` (new, committed; reads chitin.key/BIFs/override, ARE header reverb from songs offset + 0x50, WED name at 0x08, area type at 0x48; GemRB tables from master e4bb74900).
- **Who would change if unlisted maps took the area-type fallback?** BG2:EE: 35 areas (388 of 423 listed): AR0201, AR1404 and 33 EE-only `OH*` areas (fallback would give 18 OUTSIDE, 9 DUNGEON, 8 DEFAULT). IWD2: 5 (AR3002, AR4000, AR6701-AR6703). BGEE: 388 of 520, but that is the wrong-table bug below, not this one. IWD/IWD:EE/PST:EE have no `reverbs.2da` (the ARE header ID is used; header 0 already takes the fallback: 8 IWD areas, 1 PST:EE area).
- **No original-engine reference, so no "verified for real" PR:** the GemRB tables are the originals' hardcoded lists and list dry areas explicitly (rows with 0: BG1 13, BG2 8, IWD2 1), so for the classic games every shipped area but the 2+5 above has an entry. The EE executables (BG2:EE/BGEE `Baldur.exe`, IWD:EE `Icewind.exe`) contain the REVERB.2DA column names but no EFX names (`alEffecti`, `AL_EFFECT`, `ALC_EXT_EFX`, `alGetProcAddress` absent): so the EE engines most likely play no reverb at all (not checked by ear), and the OH areas have no reference to match. Classic BG2/IWD2 lookup defaults would need disassembly. Changing the default would be a guess that changes how EE-only areas sound.
- **Unknown ENVIRONMENT names (second bullet):** no stock trigger. Every `reverb.2da`/`REVERB.2DA` (GemRB shared, IWD GOG, PST:EE; IWD:EE has none in its KEY) uses only GENERIC (row 0, never loaded: ID 0 disables reverb first) plus the six mapped names. No PR.
- **BGEE table (third bullet): a real bug,** filed as [upstream-mapreverb-bgee-table](/tasks/upstream-mapreverb-bgee-table.md).
