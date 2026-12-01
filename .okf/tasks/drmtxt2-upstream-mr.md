---
type: task
title: 'Offer the rest-dream null check to GemRB upstream'
description: 'Game::RestParty dereferences GetResourceStream("drmtxt2") without a null check (and leaks the stream), so any rest with a dream crashes a game type without drmtxt2.2da. The port works around it with an empty override/drmtxt2.2da.'
status: draft
task_state: needs-user
priority: 7
size: S
depends_on: []
touches: [.okf/tasks/drmtxt2-upstream-mr.md]
tags: [gemrb, upstream, rest]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-01T00:30:00Z
---

# Offer the rest-dream null check to GemRB upstream

**Needs the user (2026-12-01):** every upstream MR/PR task waits for the user (user instruction): the user decides when and whether it is offered to GemRB and submits it. Workers must not take it.


## Goal
Stock GemRB does not crash on rest when a game type has no `drmtxt2.2da`, so the port's empty placeholder can go.

## Context
- Found by [rest-advances-ds-clock](/tasks/rest-advances-ds-clock.md): `RestParty()` (dream 0) and the shipped rest button (`GUICommonWindows`, dream 2) crashed the DS port with an access violation in `Game::RestParty` ([GemRB reference](/reference/gemrb-reference.md), "Rest").
- Upstream master (`..\gemrb`, 5cc50149b, 2026-11-28) `gemrb/core/Game.cpp:1977`: `} else if (gamedata->GetResourceStream("drmtxt2", IE_2DA_CLASS_ID, true)->Size() > 0) {`. The stream is null when the table is missing, and it is never deleted when present.
- Workflow for upstream MRs: [GemRB upstream MRs](/reference/gemrb-upstream-mrs.md). It is outward-facing and goes out under the user's name: confirm with the user before opening it.
- Upstream status: Still unfixed on master, and no open PR touches it (check 2026-12-01, [check-gemrb-prs](/tasks/check-gemrb-prs.md)).

## Approach
- In `..\gemrb`, on a branch: hold the stream in a `std::unique_ptr<DataStream>` (or use `gamedata->Exists("drmtxt2", IE_2DA_CLASS_ID, true)` and then check the size), keep the behaviour for a present, non-empty table.
- Put the user's choice (PR or not) to them; once merged and shipped, remove `gemrb/override/drmtxt2.2da` and rerun `rest_clock`.

## Done when
The fix is staged on a branch in `..\gemrb` and the user has decided about submitting it.

## Depends on
- None
