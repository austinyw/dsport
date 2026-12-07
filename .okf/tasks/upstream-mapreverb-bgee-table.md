---
type: task
title: 'Upstream: BGEE uses BG2''s reverbs.2da instead of BG1''s area mapping'
description: 'gemrb/unhardcoded/bgee/reverbs.2da is a byte copy of BG2''s table; BGEE''s areas are BG1''s, so 314 BG1 areas with a profile play dry and 62 shared names get a BG2 area''s profile.'
status: draft
task_state: rejected
priority: 7
size: S
parent: upstream-mapreverb-unlisted-maps
touches: [gemrb-wt/pr-mapreverb-bgee-table, tools/gemrb_reverb_bg2ee_test.py]
verify_none: upstream GemRB data fix tested on stock BG:EE; the tool change only adds a GameType argument to a GemRB-run test tool no dsport scenario uses
tags: [gemrb, upstream, audio, claude-only]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-05T13:00:00Z
---

# Upstream: BGEE reverb table

**Dropped (user, 2026-12-06):** "I only want to fix things related to this port, not random other things I find, unless they're critical." BG:EE's reverb table does not affect the Dark Sun port. The branch `pr-mapreverb-bgee-table` stays local, unsubmitted. See "Scope" in [GemRB upstream MR conventions](/reference/gemrb-upstream-mrs.md).

**Upstream workflow:** as in [GemRB upstream MR conventions](/reference/gemrb-upstream-mrs.md) (verify for real before and after, `/code-review medium`, lint, texts, `-submit` task).

## Context
Found by [upstream-mapreverb-unlisted-maps](/tasks/upstream-mapreverb-unlisted-maps.md) (2026-12-05, GemRB master e4bb74900):
- `unhardcoded/bgee/reverbs.2da` (and `bg2ee`) are byte copies of `bg2/reverbs.2da` (MD5 76463493...); `bg1/reverbs.2da` has its own 441 rows.
- `tools/ie_area_reverb_scan.py "<BGEE dir>" <table>` on the stock BGEE install: with the bgee table 132 of 520 areas listed; with the bg1 table 443 listed. Of BG1's 441 rows, 326 are missing from the bgee table (314 with a nonzero profile, so those areas play dry), and 115 share a name with a BG2 row, 62 with a different value (AR0011: BG1 1, BG2 18; AR0012: 1 vs 2; AR0020: 1 vs 4).
- Fix candidate: make `bgee/reverbs.2da` a copy of BG1's (check whether GemRB's bgee falls back to `unhardcoded/bg1` so deleting the copy would do it, and what SoD `BD*` areas need; this install has none). The EE engine plays no reverb, so the reference is the classic BG1 table itself.
- Verify for real on stock BGEE with the reverb wave-capture method of `tools/gemrb_reverb_bg2ee_test.py`: a BG1 area that the bg1 table gives a room/dungeon profile and the bgee table lacks, dry before, reverb after.

## Done when
Commits on `pr-mapreverb-bgee-table` verified before/after, texts written, `-submit` task filed.

## Result (2026-12-06)
- **Branch** `pr-mapreverb-bgee-table` (`D:\Downloads\gemrb\gemrb-wt\pr-mapreverb-bgee-table`), one signed commit `d3718126f` on upstream/master `7ebfa5f18`: `bgee/reverbs.2da` becomes a byte copy of `bg1/reverbs.2da` (MD5 2e642990...). GemRB has no bgee -> bg1 fallback for `unhardcoded/` (`Interface.cpp` adds only `unhardcoded/<GameType>` and `unhardcoded/shared`), so deleting the file would not work. `bg2ee` keeps BG2's table (its areas are BG2's).
- **Coverage** (`tools/ie_area_reverb_scan.py` on stock BG:EE, 520 areas): 443 listed with the new table. 47 areas that only the BG2 table listed (AR05xx, AR10xx, AR15xx, AR20xx, AR1901, AR2400) now take the area-type fallback, as in bg1; the other unlisted ones are EE additions (OH* 9, TU* 4, PH0001), unlisted before too. No SoD `BD*` areas on this install.
- **Verified for real** with `tools/gemrb_reverb_bg2ee_test.py <install> <name> AR0111 "<BG:EE dir>" bgee` (new GameType argument; bgee runs GUIScripts/bg2, `GUIScript.cpp`). AR0111 = BG1 profile 5 (DUNGEON), absent from the old table. Before = the same build with master's table copied in (MD5 76463493..., `gemrb-build\pr-mapreverb-bgee-table-before-install`; the commit changes only that data file), after = `pr-mapreverb-bgee-table-install`. -30 to -60 dBFS decay per sound in the area: 0.10 s before, 0.22 s after; 200 ms RMS level at 10.8/11.3/12.0 s (second sound ends ~10.5 s): before -96/-96/-96 dBFS (digital silence), after -65/-78/-92.
- **Tests:** `-DUSE_TESTS=ON`, `gemrb_build.py --only test`: 283 passed, 0 failures. `upstream_check.py lint`: 0 findings.
- **Texts:** `D:\Downloads\gemrb\pr-text\issue-mapreverb-bgee-table.md`, `pr-mapreverb-bgee-table.md`. Submit task: [upstream-mapreverb-bgee-table-submit](/tasks/upstream-mapreverb-bgee-table-submit.md).

## Review (`/code-review medium`, 2026-12-06) and the open question
- **Important (confirmed in `MapReverb.cpp`):** an area with no `reverbs.2da` row gets profile 0 from `obtainProfile` (`configValue = 0`), i.e. reverb off; the area-type fallback only runs for INVALID. So the 47 BG:EE areas listed only in the old (BG2) table, which are BG1's Tales of the Sword Coast areas (Durlag's Tower AR0500-AR0516, Ulgoth's Beard AR1000-AR1010, Balduran's Isle AR1500-AR1505, AR1901, AR2000-AR2012, AR2400; ARE reverb field 0), go from the BG2 namesake's profile (e.g. AR0503 13 Small_Cave, AR1008 10) to **dry**. `bg1/reverbs.2da` lacks them too (so classic bg1 + TotSC is dry there already): the table looks taken from the vanilla BG1 executable. No reference for TotSC values is installed (the BG:EE `Baldur.exe` holds no area names; classic BG1/TotSC not installed). The PR text was corrected (it had said they take the area-type fallback).
- Nits not acted on: duplicate rows AR0705, AR3000 (inherited from bg1, same values); AR4015/AR6101 rows with no BG:EE area. Pre-existing, already covered by the parent's analysis: unlisted areas get no area-type fallback; `loadProperties` `>` bound (dropped in profile-gaps).

### For the user: choose one
1. **Pure BG1 copy (branch as is, `d3718126f`):** 314 BG1 areas gain their reverb, 62 get BG1's value, the 47 TotSC areas become dry (matching bg1). Texts are ready for this.
2. **BG1 rows + keep the 47 old rows (recommended):** no area loses reverb; TotSC keeps BG2-namesake values (status quo, not reference values), said so in the PR. A worker adds a second commit / amends and re-runs the capture.
3. Hold the PR until unlisted maps take the area-type fallback (parent task found no reference for that change).
Then set `upstream-mapreverb-bgee-table-submit` going (it stays needs-user).
