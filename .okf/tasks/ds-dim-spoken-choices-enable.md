---
type: task
title: 'Turn on dimmed dialog replies in the port'
description: 'With #2675 on ship (ship-dim-spoken-choices), add bit 128 to the GUIEnhancements value build_game.write_cfgs writes and a TA_LB_SPOKEN tint row to our override colors.2da, with a scenario.'
status: draft
task_state: done
parent: upstream-dim-spoken-dialog-choices
priority: 4
size: S
depends_on: [/tasks/ship-dim-spoken-choices.md]
touches: [tools/build_game.py, gemrb/override/colors.2da, tools/harness.py, gemrb/GUIScripts/darksun/DSHarness.py, tests/scenarios/dialog_spoken_reply_dim.json]
verify: [dialog_spoken_reply_dim, big_dialog, dialog_call_loop, ds2_click_warrior_talk]
tags: [dialog, gemrb]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-10T12:00:00Z
---

# Turn on dimmed dialog replies in the port

## Goal
Dark Sun players see the dialog replies they already picked dimmed in "ask another question" loops.

## Why
The user wants this feature (2026-12-10) and decided the port turns it on in its own cfg. The upstream work is in
[upstream-dim-spoken-dialog-choices](/tasks/upstream-dim-spoken-dialog-choices.md): off by default upstream, bit 128.

## Steps
- Needs [ship-dim-spoken-choices](/tasks/ship-dim-spoken-choices.md) first (the change on `ship-install`). On a released GemRB without it (0.9.5) both edits do nothing: bit 128 is unused and an extra `colors.2da` row is never looked up. Players get it once a GemRB release has #2675.
- `build_game.write_cfgs`: add 128 to the `GUIEnhancements` value it writes (31 today).
- `gemrb/override/colors.2da` ends at `EMPTYCONTAINER`: GemRB looks GUIColors up by name (`GameData::GetColor`), so without a
  `TA_LB_SPOKEN` row the lookup gives ColorRed, which as a tint turns the dimmed replies red. Append the row: it is a
  multiplier since #2675 round 2 (upstream default 0xb4b4b4ff, about 70%), so start there and check it against the DS
  orange options in a screenshot.
- A scenario: talk to an NPC with a reply loop, pick a looping reply, check the reply is dimmed when the node comes back.

## Blocked (2026-12-11)
Claimed by a worker, but the first step's condition is not met: `gh pr view 2675 -R gemrb/gemrb` says state OPEN, mergedAt null, and the latest GemRB release is v0.9.5 (2026-03-23), which predates the PR. Nothing changed in the port (turning on bit 128 now would do nothing on a released GemRB, and we never ship our own build).

Decided (user, 2026-12-11): it stays parked as needs-user until #2675 is merged and a GemRB release contains it; then set it back to open. Checked the same day: PR still open, no review, latest release v0.9.5.

Reopened (user, 2026-12-11): don't wait for a release; pull the upstream change into `ship` first ([ship-dim-spoken-choices](/tasks/ship-dim-spoken-choices.md)), then do this.

## Result (Claude, 2026-12-12)
Done. Dimmed replies are on in DS1 and DS2 with the ship GemRB (`8171d1e7e`, #2675).
- The task's plan (cfg `GUIEnhancements`) would have done nothing: the cfg key only sets `config.GUIEnhancements`
  (SDL20Video's bit 8). The game variable comes from the game's ini over `defaults.ini`'s 63, so
  `GemRB.GetVar("GUIEnhancements")` was 63 with the cfg's 31 and stayed 63 with 159 in the cfg (checked in a run). So
  `build_game` writes `GUIEnhancements = 191` (63 + 128) into `darksun.ini` `[Program Options]`, and the cfgs are
  unchanged. With it the run log shows 191. Recorded in gemrb-facts ("Startup and files").
- `colors.2da` gets `TA_LB_SPOKEN 0xb4b4b4ff`. Shot of Hesutu's s10 after "Let's change the subject.": that reply's
  880 px go from (254,165,0) to (179,116,0), the other two replies keep (254,165,0). The darker orange is still easy to
  read next to them, so the upstream default stays.
- Without the row (taken out of the built override) the same 880 px are (254,0,0) and the scenario fails 3/5 checks.
- New harness step `shot_pixels` (DSHarness emits, `harness.shot_pixels` counts pixels near a colour in a rect);
  scenario `dialog_spoken_reply_dim` (PASS 5/5).