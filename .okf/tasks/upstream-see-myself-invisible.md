---
type: task
title: 'GemRB upstream: See(NearestEnemyOf(Myself)) is false for an invisible sender'
description: 'GemRB''s See() resolves its object with GA_NO_HIDDEN and the Myself filter applies it to the sender itself (ValidTarget, no checker), so an invisible creature loses Myself and See(NearestEnemyOf(Myself)) never fires. Check on stock BG2 and offer a fix if it reproduces.'
status: draft
task_state: proposed
parent: creature-psionic-invisible-stall
priority: 7
size: M
verify_none: 'upstream GemRB fix; its proof is a stock-game repro outside the suite'
touches: [.okf/tasks/upstream-see-myself-invisible.md]
tags: [gemrb, upstream, claude-only]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-11T03:00:00Z
---

# GemRB upstream: See(NearestEnemyOf(Myself)) is false for an invisible sender

**Found by** [creature-psionic-invisible-stall](/tasks/creature-psionic-invisible-stall.md) (2026-12-11).

**Justification:** on our ship GemRB, a DS1 Psurlon that made itself invisible stopped all its DSCOMBAT blocks. A probe showed only `See(<filter>(Myself))` going false (`Exists(NearestEnemyOf(Myself))`, `See([PC])`, `Detect(NearestEnemyOf(Myself))` kept firing). If stock BG2 does the same, any BG2 script that casts Invisibility / Improved Invisibility and then tests `See(NearestEnemyOf(Myself))` stalls, which would make this a bug in every game. The port does **not** need it (it uses `Detect`, `tools/dscombat.py` `SEE_ENEMY`); per the port-scope rule the user decides whether it is worth an upstream PR.

## Cause (ship tree)
- `GameScript::See` (`core/GameScript/Triggers.cpp`) calls `SeeCore(Sender, parameters, 4)`, which adds `GA_NO_HIDDEN` to the flags given to `GetScriptableFromObject`.
- `GameScript::Myself` (`core/GameScript/Objects.cpp:43-58`) adds the sender with `ga_flags & ~GA_NO_UNSCHEDULED` ("you are always visible to yourself" strips only that flag), and `Targets::AddTarget` calls `Actor::ValidTarget(flags)` with no checker; `GA_NO_HIDDEN` then runs `IsInvisibleTo(nullptr)`, true for an invisible actor, so the sender is dropped and `XthNearestEnemyOf` has no origin.
- Likely fix: also strip `GA_NO_HIDDEN` in `Myself` (the sender is always visible to itself); same check for other self-based filters (`LastSeenBy(Myself)` etc. go through `Myself`).

## Do
- Reproduce on stock BG2 (not EE first): a hostile mage with Invisibility in its script and a `See(NearestEnemyOf(Myself))` block, through the real game path (memory: verify for real), and check what the original engine does.
- If it reproduces: the upstream-PR workflow in `.okf/reference/gemrb-upstream-mrs.md` (one `/code-review medium <target>`), plus its `-submit` task.

## Done when
Either a ready `pr-<slug>` branch with the stock repro before/after, or a note that stock GemRB on BG2 does not show it (and why the port did).
