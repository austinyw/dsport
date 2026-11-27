---
type: task
title: 'Freed prisoner (319) can be talked to only after a delay'
description: 'Bug (user-confirmed twice): after freeing the prisoner, the CLONEd 319 cannot be talked to for a few seconds.'
status: draft
task_state: needs-user
priority: 2
size: S
depends_on: []
touches: []
tags: [dialog, scripts, verification]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-11-27T01:30:00Z
---

# Freed prisoner can be talked to only after a delay

## Goal
Right after "I'll free you!" (318, G00503A3), the post-dialog code TRANSFORMs 318 into the post (2603) and CLONEs Semyon (319). In our build, 319 cannot be talked to for a few seconds (user, 2026-11-24 and an earlier run). In DS1 he can be talked to at once.

## Context
- [semyon-offer-check](/tasks/semyon-offer-check.md) (same scene), [Translator internals](/translation/translator-internals.md).
- Scenario tests/scenarios/prisoner_free.json waits `until Exists("DS319")` (3 s timeout) before talking.

## Findings (2026-11-27, not reproduced)
- Mechanism: 318's free exit (G00503A3) runs `CreateCreatureObjectOffset("D1C00319",Myself,[0.0])`, then `ActionOverride("DS319",SetDialog("G0051982"))`, then 3× `OpenDoor` and `DestroySelf()`. A cloned CRE has no dialog of its own (`build_game.py` assigns dialogs only to placed actors), so 319 is mute until that SetDialog runs. Its CRE is neutral (EA 128) and has a normal animation (0x711d).
- Probes (harness, current build), measured from the free dialog closing:
  - 319 exists and 318 is gone within 0.8 s.
  - A scripted talk (`StartDialogNoSet`) opens G0051982 about 0.25 s after the close.
  - A mouse click on 319 talks on the first try, about 2.4 s after the close; the click step itself takes about 2 s.
- GemRB: a click-talk is `NIDSpecial1` with `BD_INTERRUPT`, so the "target busy" check doesn't apply. It needs a neutral EA, a selection circle and a dialog. `DialogHandler::EndDialog` adds no cooldown, though it does scroll the view back (`MoveViewportTo`).
- The user's manual logs from 11-24 (build/playlogs/20261124-1*.log) show no "busy" message and no failed talk. Only about three DS319 script rounds pass between the clone and the next BeginDialog.

## Question for the user (needs-user)
What exactly happened in the few seconds: did a click on 319 do nothing, did the cursor not change to talk, did the party walk without talking, or did a message appear? Was the Pot of Water (DI01095) in the party? With it, G0051982 first shows `[Use Pot of Water]/[Talk]/[Leave]`, and `[Talk]`/`[Leave]` set a 3 s timer (DW319) that hides that menu.

## Done when
The cause is known. If it's ours, it is fixed, and prisoner_free talks to 319 straight after the free without waiting.

## Depends on
- Nothing: this task can start now.
