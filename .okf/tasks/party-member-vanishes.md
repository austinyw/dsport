---
type: task
title: 'A party member vanishes after a dialog and comes back later'
description: 'User play-test (2026-12-01): when the opening dialog ended, one party member disappeared and reappeared later. Find which script or dialog action hides or moves them and fix it.'
status: draft
task_state: open
priority: 1
size: M
depends_on: []
touches: [tools/translate/, tests/scenarios/party_member_vanishes.json]
tags: [dialog, party, bug]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-01T06:00:00Z
---

# A party member vanishes after a dialog and comes back later

## Goal
Party members stay visible and in place through and after dialogs, unless DS itself moves them.

## Context
- User, 2026-12-01, fresh build, fullscreen 5120x1440, new game in the arena pen (D1RG2A): "when i did so [moved] or when i finished the dialogue, one of my party members vanished and later came back."
- Unknown so far: which member, and whether it is the opening dialog's actions or a script. Candidates: a translated GPL action that hides or teleports an actor (a TELEPORT/REQUEST or a party-wide action applied to the wrong actor), an actor-state flag, or GemRB moving a member that is blocked (search map) when the party arrives.
- First step: reproduce with the harness from a new game (`arena_opening`-style start), watching every party member's position, area and visibility per step, plus a screenshot.

## Done when
Cause found and fixed, and a scenario checks that all party members stay present after the opening dialog.
