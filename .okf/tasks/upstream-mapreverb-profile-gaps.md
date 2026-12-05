---
type: task
title: 'Upstream PR: MapReverb ignores STONEROOM rows and has an off-by-one row check'
description: 'Map::MapReverb::loadProperties only maps ARENA/AUDITORIUM/CITY/FOREST/ROOM, so reverb.2da''s STONEROOM rows get no reverb; and `reverbIdx > GetRowCount()` should be `>=`, so an index equal to the row count reads past the table and skips the environment fallback.'
status: draft
task_state: done
priority: 9
size: S
depends_on: [/tasks/upstream-openal-sticky-reverb-error.md]
touches: [gemrb-wt/pr-mapreverb-profile-gaps, tools/gemrb_reverb_bg2ee_test.py]
tags: [gemrb, upstream, audio, claude-only]
verify_none: upstream GemRB fix tested on BG2:EE; the new tool drives a GemRB build on that install, no dsport scenario covers it
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-02T23:30:00Z
---

# Upstream PR: MapReverb profile gaps

**Upstream workflow (user decision, 2026-12-01):** as in [GemRB upstream MR conventions](/reference/gemrb-upstream-mrs.md): change, test, commit on `pr-<slug>`, `/code-review medium`, `tools/upstream_check.py lint` exit 0, issue + PR text in `D:\Downloads\gemrb\pr-text\`, then `needs-user`.

## Goal
Every `reverb.2da` row gets the reverb it names, and out-of-range profile IDs use the environment fallback.

## Context
- Found by `/code-review medium` of [upstream-openal-sticky-reverb-error](/tasks/upstream-openal-sticky-reverb-error.md) (2026-12-02), master a6e366082, `gemrb/core/MapReverb.cpp`:
  - `loadProperties`: the name chain lacks `STONEROOM` (rows Small/Med/Large_Stone_Rm), which keeps the constructor's disabled GENERIC properties: no reverb. `EFX_REVERB_STONEROOM` exists in `MapReverb.h`. Check how many areas map to profiles 9-11 in `unhardcoded/*/reverbs.2da` (and IWD/PST ARE reverb IDs) for the issue text.
  - `if (reverbIdx > reverbs->GetRowCount())` should be `>=` (shared `reverb.2da` has 19 rows, 0-18; `EFX_MAX_REVERB_PROFILE_INDEX` is 19, so `obtainProfile` already filters 19+, but ARE reverb IDs are not filtered).
- Two separate commits (one logical change each). Adding STONEROOM changes how those areas sound: say so and compare with the original games if possible.
- Depends on the source task because both touch `MapReverb.cpp::loadProperties`.

## Done when
Commits on `pr-mapreverb-profile-gaps` are ready to push, the texts are written and the `-submit` task is filed (work task ends `done`, see "Who does what" in the upstream MR conventions).

## Verified for real (2026-12-05, second session; supersedes the first result below)
- **Branch** `pr-mapreverb-profile-gaps` rebased onto upstream/master e4bb74900, now **one** signed commit fe0f22211 `Map::MapReverb::loadProperties: map STONEROOM to its EFX preset` (message now names the IWD areas and the BG2:EE test). `upstream_check.py lint` exit 0.
- **`>=` commit dropped (cannot be verified):** no stock data reaches it. ARE header reverb IDs scanned in every installed game (`build/arereverb.py`, scratch): IWD and IWD:EE use 0-18 (their `REVERB.2DA` has 19 rows); PST:EE uses 0-5 and 17 plus three garbage values (its own `REVERB.2DA` has 6 rows; 17 and the garbage already exceed the count and take the fallback with `>`); BG2:EE uses 0 everywhere; `reverbs.2da` IDs are capped below 19 by `obtainProfile`. An ID equal to the row count (19, or 6 in PST) appears nowhere, so per "Everything verified for real" it gets no PR. Not filed as a task: it needs a modded area to matter.
- **STONEROOM reproduced and fixed on a stock BG2:EE install** with `tools/gemrb_reverb_bg2ee_test.py` (new, committed): new game, IMOEN moved to AR1008 (reverbs.2da profile 10, Med_Stone_Rm), music/ambient volume 0, footsteps off, `PlaySound("GAM_09")` three times, output recorded by OpenAL Soft 1.22.2's wave writer, EFX on (`HAVE_OPENAL_EFX_H`). Builds: before = upstream/master e4bb74900 (`gemrb-build\pr-mapreverb-profile-gaps-before-install`), after = fe0f22211's tree (`pr-mapreverb-profile-gaps-install`). Time for each sound in the area to fall from -30 to -60 dBFS: 17.5 s: **0.20 s before, 0.64 s after**; 22.3 s: **0.22 s before, 0.62 s after**; before drops to digital silence (-96 dB) right after each sound, after leaves a -85..-90 dB reverb floor between sounds. Sounds before the area change (start area) are the same in both runs.
- Impact (data scan): BG2/BG2:EE/BGEE reverbs.2da 7 areas; IWD and IWD:EE 57 areas by ARE header (20 with profile 9, 27 with 10, 10 with 11); PST not affected (6-row table). IWD areas not run (same function and code path as AR1008 after `SetAmbients`).
- Pitfalls met: GemRB's `-q` disables audio (no wave file); `PlaySound` follows the voice volume, so muting voices mutes the test sound. Texts rewritten for the single commit with these numbers.

## Result (first session, 2026-12-05)
- **Branch** `pr-mapreverb-profile-gaps` in `D:\Downloads\gemrb\gemrb-wt\pr-mapreverb-profile-gaps`, on upstream master 722720dd5 (already has the #2592 decay fix), two signed commits:
  - `Map::MapReverb::loadProperties: reject an index equal to the row count` (`>` to `>=`): ID 19 read a missing row, matched nothing and returned 19 as valid, so the map stayed dry instead of taking the area-type fallback.
  - `Map::MapReverb::loadProperties: map STONEROOM to its EFX preset`: rows 9-11. Areas affected through `reverbs.2da`: BG2 AR0070 (11), AR1008, AR1515, AR1610, AR2009, AR5006, AR5016 (10); `bgee`/`bg2ee` tables are byte copies of BG2's; BG1 and IWD2 tables use none. IWD1/PST ARE header IDs not checked (no game data here).
- **Tested:** build with `-DUSE_TESTS=ON`, `gemrb_build.py --only test`: 280 passed, only the 2 known VFS failures. A scratch `MapTest` case (not committed) calling `map->SetAmbients({}, id)` on the demo's AR0100 (AT_OUTDOOR) and reading `GetReverbProperties()` gave the before/after table in the PR text. A demo audio capture (OpenAL wave writer) was silent on both builds: AR0100's ambients do not play in the first 15 s and music has no EFX send, so it shows nothing; scratch script `build/reverbprobe.py` in the dsport worktree.
- `/code-review medium` on the branch: no bug in the commits; the BGEE claim in the commit message was reworded. Pre-existing findings filed as [upstream-mapreverb-unlisted-maps](/tasks/upstream-mapreverb-unlisted-maps.md) (proposed).
- clang-format 17 clean on the changed lines; `tools/upstream_check.py lint` exit 0.
- **Texts:** `D:\Downloads\gemrb\pr-text\issue-mapreverb-profile-gaps.md` (open first), `pr-mapreverb-profile-gaps.md`. Push and open: [upstream-mapreverb-profile-gaps-submit](/tasks/upstream-mapreverb-profile-gaps-submit.md).

Reopened (user, 2026-12-05): not pushed until the bug and the fix are verified for real, per "Everything verified for real" in [GemRB upstream MR conventions](/reference/gemrb-upstream-mrs.md). Check the evidence above against it: reproduce on a stock setup through the shipped code path with the real trigger, show the fix on that same path (before and after), record both here, rebase onto current upstream/master and rerun `tools/upstream_check.py lint`. If it cannot be verified, set `needs-user` asking for what is missing, or close it.
