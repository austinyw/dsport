---
type: task
title: 'Upstream: BGEE uses BG2''s reverbs.2da instead of BG1''s area mapping'
description: 'gemrb/unhardcoded/bgee/reverbs.2da is a byte copy of BG2''s table; BGEE''s areas are BG1''s, so 314 BG1 areas with a profile play dry and 62 shared names get a BG2 area''s profile.'
status: draft
task_state: proposed
priority: 7
size: S
parent: upstream-mapreverb-unlisted-maps
touches: [gemrb-wt/pr-mapreverb-bgee-table]
tags: [gemrb, upstream, audio, claude-only]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-05T13:00:00Z
---

# Upstream: BGEE reverb table

**Upstream workflow:** as in [GemRB upstream MR conventions](/reference/gemrb-upstream-mrs.md) (verify for real before and after, `/code-review medium`, lint, texts, `-submit` task).

## Context
Found by [upstream-mapreverb-unlisted-maps](/tasks/upstream-mapreverb-unlisted-maps.md) (2026-12-05, GemRB master e4bb74900):
- `unhardcoded/bgee/reverbs.2da` (and `bg2ee`) are byte copies of `bg2/reverbs.2da` (MD5 76463493...); `bg1/reverbs.2da` has its own 441 rows.
- `tools/ie_area_reverb_scan.py "<BGEE dir>" <table>` on the stock BGEE install: with the bgee table 132 of 520 areas listed; with the bg1 table 443 listed. Of BG1's 441 rows, 326 are missing from the bgee table (314 with a nonzero profile, so those areas play dry), and 115 share a name with a BG2 row, 62 with a different value (AR0011: BG1 1, BG2 18; AR0012: 1 vs 2; AR0020: 1 vs 4).
- Fix candidate: make `bgee/reverbs.2da` a copy of BG1's (check whether GemRB's bgee falls back to `unhardcoded/bg1` so deleting the copy would do it, and what SoD `BD*` areas need; this install has none). The EE engine plays no reverb, so the reference is the classic BG1 table itself.
- Verify for real on stock BGEE with the reverb wave-capture method of `tools/gemrb_reverb_bg2ee_test.py`: a BG1 area that the bg1 table gives a room/dungeon profile and the bgee table lacks, dry before, reverb after.

## Done when
Commits on `pr-mapreverb-bgee-table` verified before/after, texts written, `-submit` task filed.
