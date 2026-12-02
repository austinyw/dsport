---
type: task
title: 'Drop the empty drmtxt2.2da once GemRB ships the rest-dream null check'
description: 'The port ships an empty gemrb/override/drmtxt2.2da only so Game::RestParty does not crash; once the upstream fix is in the GemRB the port ships, remove it and rerun rest_clock.'
status: draft
task_state: open
priority: 3
size: S
depends_on: [/tasks/drmtxt2-upstream-mr.md]
touches: [gemrb/override/drmtxt2.2da]
tags: [gemrb, upstream, rest]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-01T12:00:00Z
---

# Drop the empty drmtxt2.2da once GemRB ships the rest-dream null check

## Goal
The port carries no placeholder table that only works around an engine crash.

## Context
- [drmtxt2-upstream-mr](/tasks/drmtxt2-upstream-mr.md) staged the fix (`Game::RestParty` checks the `drmtxt2` stream for null and frees it) on `pr-drmtxt2-upstream-mr` for the user to submit.
- The workaround came from [rest-advances-ds-clock](/tasks/rest-advances-ds-clock.md).

## Approach
- Wait until the fix is merged upstream and the GemRB build the port ships contains it (or the port backports it into its own build).
- Delete `gemrb/override/drmtxt2.2da`, rebuild the game, rerun the `rest_clock` scenario and the rest button.

## Done when
`drmtxt2.2da` is gone from the override and resting (script `RestParty()` and the rest button) still works.

## Depends on
- [drmtxt2-upstream-mr](/tasks/drmtxt2-upstream-mr.md)
