---
type: task
title: 'Freed prisoner (319) can be talked to only after a delay'
description: 'Bug (user-confirmed twice): after freeing the prisoner, the CLONEd 319 cannot be talked to for a few seconds.'
status: draft
task_state: done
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

## Round 2 (2026-11-27): cause found
- User: no Pot of Water; clicking 319 did nothing at all.
- Reproduced: a click about 0.9–1.7 s after the free leaves Player1 idle and no dialog starts. Screenshots show 319 created right on top of the party member (Jora, at the scenario's start point (2100,1060); 318 is at (2142,996)). The hover tooltip at 319's feet says "Jora the Seeker", so the click selects the PC instead of talking. In manual play it presumably clears once the actors separate or the PC moves.
- GemRB: `CreateCreatureObjectOffset` = `CC_OBJECT|CC_CHECK_IMPASSABLE|CC_CHECK_OVERLAP|CC_PLAY_ANIM` → `Map::AdjustPosition` searches outward, with a random X/Y order, for a PASSABLE tile; actor tiles are not passable (`GetBlockedTile`). 318 is still there (DestroySelf runs last), and post 2603 is created first, so 319 lands further out, apparently on the PC.
- Fix ideas (not tried): create 319 before 2603, or at a fixed free point; or destroy 318 before creating the replacements (e.g. run the TRANSFORM/CLONE from a script after the dialog). Then make prisoner_free talk to 319 with a `click` right after the free.

## Result (2026-11-27)
- Fix (tools/translate/actions.py): a TRANSFORM of Myself marks the response (`env['_transformed_self']`); a later CLONE at Myself's cell then emits `CreateCreatureImpassableAllowOverlap(cre,[-1.-1],0)`. [-1.-1] means the sender's feet (GemRB `CreateCreatureCore` default case), and no CC_CHECK_IMPASSABLE means no adjusting. So 319 takes 318's exact spot, which is free once 318's DestroySelf runs. The same applies to 280 (G00503A3) and 1258 (G0050304).
- Verified by the user in game (manual start next to 318, past the arena intro): clicking 319 straight after the free starts his dialog.
- prisoner_free talks to 319 straight after the free (no 1 s wait). It still uses the `talk` step, not `click`: the harness click on 319 never works here, even with no dialog and with 319 moved into open ground. EndDialog pans the view back (DialogHandler.cpp:188) and undoes MoveViewObject, and even later the window centre doesn't land on 319's feet. The round-2 probes used the same click, so they showed the overlap in screenshots but not the cause of the failed click.
- GemRB picks the actor under the mouse as the first in `Map::actors` whose feet ellipse covers the point (`Map::GetActor`). Created actors are appended, so an overlapping party member or an earlier-created creature (like post 2603) wins the click.
- prisoner_free is flaky: G00503A3's greeting branch is random, and sometimes "Where can I get water?" ends the dialog before "I'll free you!" is offered. That was true before this fix too. Mechanism (post-merge run, 2026-11-27, 3 failures in a row then a pass): the greeting root is picked by RandomNum, and the harness guesses the state on its own. When the two differ ("trace var mismatch"), the harness picks replies by index in the wrong state. Once that took s115's first transition, the GF026=1 branch, which creates 280 instead of 319 although GF026 was 0. Another time "Goodbye" led to 319's "Unnhh." page, and the steps ended still in dialog. Fix idea: have the harness read the engine's state (the DT trace var) instead of guessing, or seed the random roots in the scenario.

## Question for the user (answered in round 2)
What exactly happened in the few seconds: did a click on 319 do nothing, did the cursor not change to talk, did the party walk without talking, or did a message appear? Was the Pot of Water (DI01095) in the party? With it, G0051982 first shows `[Use Pot of Water]/[Talk]/[Leave]`, and `[Talk]`/`[Leave]` set a 3 s timer (DW319) that hides that menu.

## Done when
The cause is known. If it's ours, it is fixed, and prisoner_free talks to 319 straight after the free without waiting.

## Depends on
- Nothing: this task can start now.
