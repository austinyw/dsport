---
type: task
title: 'GemRB upstream: See(NearestEnemyOf(Myself)) is false for an invisible sender'
description: 'GemRB''s See() resolves its object with GA_NO_HIDDEN and the Myself filter applies it to the sender itself (ValidTarget, no checker), so an invisible creature loses Myself and See(NearestEnemyOf(Myself)) never fires. Check on stock BG2 and offer a fix if it reproduces.'
status: draft
task_state: done
parent: creature-psionic-invisible-stall
priority: 7
size: M
verify_none: 'upstream GemRB fix; its proof is a stock-game repro outside the suite'
touches: [.okf/tasks/upstream-see-myself-invisible.md, .okf/tasks/upstream-see-myself-invisible-submit.md, tools/gemrb_see_myself_test.py, .okf/project/pitfalls.md]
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

## Result
Done 2026-12-11: reproduced on stock GemRB master (009a63434) on stock BG1, BG2, BGEE and BG2EE, fixed on `pr-see-myself-invisible` (head `6ec14ad38`, signed, one line in `core/GameScript/Objects.cpp` `Myself`: strip `GA_NO_HIDDEN` with `GA_NO_UNSCHEDULED`). Issue and PR texts: `D:\Downloads\gemrb\pr-text\upstream-see-myself-invisible.md`. Push and open: [upstream-see-myself-invisible-submit](/tasks/upstream-see-myself-invisible-submit.md).

- **Probe** `tools/gemrb_see_myself_test.py <install> <name> bg1|bg2|bgee|bg2ee|iwd`: CHARBASE PC plus a spawned CHARBASE with EA 255 and a generated BCS (ModPath; the game folder is only read). Phases of 5 s count script rounds: See(NearestEnemyOf(Myself)) visible, then `ForceSpellRES("SPWI206",Myself)`, then the same See invisible, then `Detect(...)` and `See(Player1)` as controls. BG2/BG2EE start in AR0700 (StartAre.2DA override): AR0602's Irenicus cutscene (`csjon`) and AR0015's Belt dialog hold every other script.
- **Before** (`gemrb-build\pr-see-myself-invisible-before-install`): invisible sender (state 0x10) See 0 of 4 on all four games; Detect 4 of 4, See(Player1) 4 of 4 (BG1 3 of 3). Visible See 4 of 4. Same on ship GemRB.
- **After** (`gemrb-build\pr-see-myself-invisible-install`): invisible See 4 of 4 on all four games, controls unchanged.
- Unit tests (`-DUSE_TESTS=ON`): 280 passed. clang-format 17 clean, `upstream_check.py lint` 0 findings.
- Stock BG2 reaches it: the party AI `scripts\mage2.bs` casts Invisibility (2206) and gates 24 blocks on `See(NearestEnemyOf(Myself))`; 254 `NearestEnemyOf(Myself)` objects across the stock party scripts.
- IWD2 not affected (`RULES_3ED`: See passes no `GA_NO_HIDDEN`). IWD: the probe ran (AR1000, stock override copy) but its visible controls were 0 too (See(Player1), Detect), so the setup there is wrong, not a result; not cited in the PR. PST not run (its BCS objects and spells differ; same code path).
- `/code-review medium` on the branch: no bugs. Nits taken into the PR text (burrowed ankheg side effect); no test fixture for creature AI triggers, so no unit test; a pre-existing finding (a true-seeing sender still drops invisible targets in `Targets::AddTarget`, no checker) is outside the port's scope, so no task.
- Original engine not run (BioWare's baldur.exe can't be driven here); `mage2.bs` gating its attacks on this trigger after casting Invisibility is the evidence that BioWare's engine keeps the invisible sender.
