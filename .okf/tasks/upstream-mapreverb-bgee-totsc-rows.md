---
type: task
title: 'Upstream: keep reverb for BG:EE''s TotSC areas in the bgee table PR'
description: 'If the user picks option 2 in upstream-mapreverb-bgee-table: add the 47 old bgee rows that BG1''s table lacks (TotSC areas) to the pr-mapreverb-bgee-table commit, re-verify one TotSC area keeps reverb, update the texts.'
status: draft
task_state: rejected
priority: 7
size: S
parent: upstream-mapreverb-bgee-table
depends_on: [/tasks/upstream-mapreverb-bgee-table.md]
touches: [gemrb-wt/pr-mapreverb-bgee-table]
tags: [gemrb, upstream, audio, claude-only]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-06T12:00:00Z
---

# Upstream: keep TotSC reverb rows in the BG:EE table

**Dropped (user, 2026-12-06)** with [upstream-mapreverb-bgee-table](/tasks/upstream-mapreverb-bgee-table.md): not related to the port.

Waits for the user's choice in [upstream-mapreverb-bgee-table](/tasks/upstream-mapreverb-bgee-table.md) ("For the user: choose one"). Only for option 2.

## Work
- In `D:\Downloads\gemrb\gemrb-wt\pr-mapreverb-bgee-table`, make `bgee/reverbs.2da` = `bg1/reverbs.2da` plus the rows of master's bgee table whose names BG1's table lacks and that exist in BG:EE (47: AR0500-AR0516, AR1000-AR1010, AR1500-AR1505, AR1901, AR2000-AR2003, AR2006-AR2012, AR2400; list with `tools/ie_area_reverb_scan.py`). Amend the one commit; say in the message and PR text that these keep their previous (BG2-namesake) values for lack of a reference.
- Re-run `tools/gemrb_reverb_bg2ee_test.py <install> <name> AR0503 "<BG:EE dir>" bgee` before/after: reverb in both. AR0111 result unchanged.
- Update `D:\Downloads\gemrb\pr-text\pr-mapreverb-bgee-table.md`.

## Done when
Amended commit verified, texts updated, `upstream-mapreverb-bgee-table-submit` unchanged and still needs-user.
