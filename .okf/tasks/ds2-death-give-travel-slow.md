---
type: task
title: 'ds2_death_give: move Player2-4 before Player1 on the trip to D2RG44'
description: 'ds2_death_give sends only Player1 to D2RG44 with LeaveAreaLUA. The game stays in D2RG32 for about 157 s before the area changes, against a 20 s until. The harness tick cannot time out while the game is between areas.'
status: draft
task_state: proposed
priority: 3
size: S
parent: ds2-journal-end-temple-quest
depends_on: []
touches: [tests/scenarios/ds2_death_give.json]
tags: [harness, ds2]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-06T03:30:00Z
---

# ds2_death_give: move Player2-4 before Player1 on the trip to D2RG44

## Goal
ds2_death_give reaches D2RG44 within a few seconds, so its 20 s `until` means what it says and the run stays well under its timeout.

## Context
- Found in [ds2-journal-end-temple-quest](/tasks/ds2-journal-end-temple-quest.md), which fixed the same problem in ds2_journal_end (see the pitfall "A PC's cross-area `LeaveAreaLUA` alone takes minutes").
- Main's runs at 2026-12-05 22:47 and 23:05 and 2026-12-06 01:38: about 157 s from the `do LeaveAreaLUA("D2RG44",...)` (t of about 7 s) to the `until AreaCheck("D2RG44")` (t of about 164 s), which still reports ok despite its 20 s timeout.

## Approach
Before Player1's step, add `ActionOverride(Player2..4,LeaveAreaLUA("D2RG44","",[4008.1320],0))` steps (`who` 1), as ds2_journal_end and ds2_intr_first_visit do.

## Done when
In ds2_death_give the trip takes under 20 s, and the scenario passes 3 runs in a row.
