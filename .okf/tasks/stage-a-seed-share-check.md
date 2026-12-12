---
type: task
title: 'Check the Stage A seed share after a day of workers'
description: 'After stage-a-last-good-seed merges, count SEEDED lines in work/worker-logs against tasks that change no Stage A input, and look for false fails from an older seeded Stage A.'
status: draft
task_state: done
parent: stage-a-last-good-seed
priority: 3
size: S
depends_on: []
touches: [.okf/tasks/stage-a-last-good-seed.md, .okf/project/pitfalls.md]
tags: [build, workers]
verify_none: 'measurement and docs only: no build input, scenario or run tool'
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-12T12:00:00Z
---

# Stage A seed share after a day of workers

## Approach
1. After a day of workers on the merged change, count `SEEDED work/` lines vs "not copied"/"the first build is ... ab" notes in main's `work/worker-logs` (before: 70 of 351 seeded, 2026-12-10..12), and the share of those sessions' tasks that change a Stage A input (`buildstamp.build_modules`).
2. Grep gate failures in worktrees with a `fork` in their SEEDED line for fails that pass on main's next baseline (a false fail from an older seeded Stage A, the risk the parent accepted in its approach step 4); add a pitfall if any, and propose tightening `buildstamp.stale()` if they are frequent.

## Justification
The parent proved the mechanism on one run before its merge (seed under a held `.build.lock`, first build `b`); whether it pays off across real workers, and whether seeding an older Stage A causes false gate fails, shows only in a day of worker logs after the merge. The false-fail check is new scope: the parent does not cover it.

## Done when
- Seeded share and Stage-A-changing share reported with counts (the parent's post-merge measurement); any stale-Stage-A false fail recorded in pitfalls.md.

## Result
**Result (2026-12-12):** done, with the measurement window cut short. The parent merged at 05:50 (89c66f49), and this covers the worker logs from 05:50 to 14:55, about 9 h rather than a full day. 82 `w*` logs, 38 of them with a `session.py start` output (excluding this session).
- **Seeded share:** all 30 fresh claims seeded both games (60 of 60 `SEEDED` lines; 0 "not copied", 0 "the first build is ... ab"), against 70 of 351 before. The 8 adopted resumes (gap-toggle-state-rest, ds2-haste-any-side x2, ui-journal-tabs-polish, transform-queue-order, baseline-regression-2026-12-12-1, psionics-power-ranks, difficulty-smarter-enemies-more-build) print no SEEDED line because their worktree already has `work/`. This is by design.
- **Stage-A-changing share:** 23 of the 30 seeded sessions have merged so far. For each merge commit M, `git diff --name-only M^1 M` was checked against `buildstamp.build_modules()` at main c5477473. 12 of 23 changed a Stage A input and needed `ab` after their own change. The other 11 of 23 (48%) never needed one: bafbuild-side-if-instant-writes, difficulty-voice-cues, difficulty-voice-cues-apply, ds-party-death-screen, ds1-joining-npc-weapon-cache, psionics-use-ui, sprite3d-image-to-mesh, sprite3d-sd-textures, baseline-regression-2026-12-12-1, psionics-share-strength-drop and gemrb-live-usage-review. So the seed now reaches every fresh claim, not only the no-Stage-A share.
- **Seed lag:** seeds trail the fork by 1-15 first-parent merges (median 4; DS2 lags more, because main's DS2 rebuild is `ab`, about 25 min). In 49 of 58 seeded games, at least one merge in `<stamp>..<fork>` changed both a Stage A input and a scenario, which is a possible false fail.
- **False fails:** 1 confirmed. baseline-regression-2026-12-12-1 (DS2 seed bb3e9bce, fork ee67d513) failed `ds2_money_debt_repay` in finish's gate (`REFUSED gate-failed`, Finish refusal 1 in its task file) and in its 07:30 verifier, which called it "a separate regression". The cause was c2ea69db (ds2-talk-locals-persist), which changed `tools/translate/dlgbuild.py`, `tools/plain/areasrc.py` and that scenario, and is in the fork but not in the seed. After main was merged into the branch, `stale()` asked for `ab`, and the 10:47 verifier passed it. The other at-risk scenarios that ran in seeded worktrees all passed (ui_record_window_ds2, register_owner_dialog, ds2_new_game, ds2_spell_conditions, ds2_loot_bone_frame). The remaining suite fails (ds2_exit_d2rg01, creature_spell_area_fallback, creature_psionic_psurlon, scroll_spell_summons) are a main regression or known flakes (`work/flaky.log`). None of them is seed-related. Recorded in pitfalls.md. One case in about 30 sessions is not frequent, but it cost a finish refusal and led a verifier to the wrong conclusion. So a light tightening is proposed instead of changing `stale()`, because making `stale()` strict against the fork would undo most seeds: stage-a-seed-gap-fail-hint.
- **"Pass on main's next baseline" could not be checked:** main has made no baseline since 07:15 (DS2 704e3e81, DS1 bb3e9bce). Since 14:27, main's rebuilt game has been waiting to swap in because the user's game runs from main's build (`session.py status`: waiting-for-game). The false fail above was confirmed by its own later pass on the branch instead.
- Method: throwaway scripts in this worktree's `build/` (`seedshare.py`, `stalegap.py`, `riskhits.py`), not committed.
