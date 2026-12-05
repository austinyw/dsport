---
type: task
title: 'Offer the rest-dream null check to GemRB upstream'
description: 'Game::RestParty dereferences GetResourceStream("drmtxt2") without a null check (and leaks the stream), so any rest with a dream crashes a game type without drmtxt2.2da. The port works around it with an empty override/drmtxt2.2da.'
status: draft
task_state: done
priority: 7
size: S
depends_on: []
touches: [.okf/tasks/drmtxt2-upstream-mr.md, .okf/tasks/drmtxt2-override-remove.md, .okf/reference/gemrb-upstream-mrs.md, tools/gemrb_rest_dream_test.py]
tags: [gemrb, upstream, rest, claude-only]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-01T00:30:00Z
---

# Offer the rest-dream null check to GemRB upstream

**Upstream workflow (user decision, 2026-12-01):** do the change, test it, and commit it on `pr-<slug>` ready to push to `origin` (`austinyw/gemrb`), with the adversarial self-review in [GemRB upstream MR conventions](/reference/gemrb-upstream-mrs.md) ("Perfect commits"). Then set `needs-user`: the user pushes and opens the PR.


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

## Result (2026-12-01, needs-user)
- **Branch** `pr-drmtxt2-upstream-mr` in `D:\Downloads\gemrb\gemrb-wt\pr-drmtxt2-upstream-mr`, one signed commit on `upstream/master` 1900789bd: `722f3aaf5 Game::RestParty: don't crash on rest without drmtxt2.2da` (+6/-3 in `Game.cpp`). The `else if` becomes an `else` holding the stream in `std::unique_ptr<DataStream>` and checking `textDreams && textDreams->Size() > 0`; a present table behaves as before, a missing one skips the text dream, and the stream is no longer leaked. (GemRB is C++14, so no `if` with initializer.)
- **Test** (`tools/gemrb_rest_dream_test.py <install> <name>`, log in `build/resttest/<name>/run.log`): the demo has no `drmtxt2.2da`; the runner adds `106 RestParty()` to its `action.ids` and two blocks to `ar0100.bcs` (rest once, then `DayNight` if the script continues). Unfixed master (`pr-next-trigger-object-install`, master + an unrelated change): gemrb.exe dies right after `Action: 106 restparty()`. Fixed (`pr-drmtxt2-upstream-mr-install`): `DayNight` runs and gemrb.exe is alive after 15 s.
- **Checks:** clang-format 17 on the changed lines: no replacements. `git diff --check` clean, LF, subject 56 chars. ctest not run (known broken locally, [gemrb-ctest-local](/tasks/gemrb-ctest-local.md)); no Dark Sun 0.9.5 backport run (the port's empty `drmtxt2.2da` already avoids the crash, and Dark Sun crashes on master builds, [ds-on-gemrb-master](/tasks/ds-on-gemrb-master.md)).
- **Review owed:** the upstream workflow asks for an adversarial `/code-review medium`; unattended workers may not run it. One self-review pass was done: no behaviour change for games with the table (BG1/IWD leftovers non-empty, as before) or with `player1d.bcs` (BG2, first branch untouched); the comment above the `else` still describes this branch; no new includes needed (`Game.h` already uses `std::unique_ptr`, `DataStream.h` is included); brace-init matches `std::unique_ptr<DataStream> { str }` in `GameData.cpp`.
- Follow-up filed: [drmtxt2-override-remove](/tasks/drmtxt2-override-remove.md).

### For the user
1. Run `/code-review medium` on `pr-drmtxt2-upstream-mr` (or accept the single self-review).
2. Push `pr-drmtxt2-upstream-mr` to `origin` (austinyw/gemrb) and open the PR with the text below.

### PR text draft
```
## Description
Game::RestParty dereferenced the drmtxt2 stream without a null check, so resting with a dream crashed in any game data without drmtxt2.2da (the bundled demo crashes on RestParty()). The stream is now checked and also freed; it used to leak on every rest. Games that have the table behave as before.

Tested on the demo game with RestParty() added to ar0100.bcs: master crashes in Game::RestParty, with this change the rest completes and the script goes on.

I used Claude (an AI assistant) to write this change and the test; I have reviewed and understand it.

## Checklist
- [x] Code is formatted with clang-format
- [x] Tested in-game (demo)
```
(Check the checklist against the current `.github/PULL_REQUEST_TEMPLATE.md`.)

## Reshaped (2026-12-02): open work task
Per the two-task shape in [GemRB upstream MR conventions](/reference/gemrb-upstream-mrs.md) ("Who does what", user decision 2026-12-02): this task does everything Claude can do, including the owed `/code-review medium` (unattended workers may now run it, at medium only); the push and PR are [drmtxt2-upstream-mr-submit](/tasks/drmtxt2-upstream-mr-submit.md). Any "for the user" steps above that are review or checks now belong here.
- The test runner is `tools/gemrb_rest_dream_test.py`.
- rebase `pr-drmtxt2-upstream-mr` on current `upstream/master` (it is on 1900789bd or a6e366082), rebuild with `tools/gemrb_build.py`, rerun the test above; clang-format 17 on the changed lines (`D:\Downloads\gemrb\tools-cf17\clang_format\data\bin\clang-format.exe`, see the conventions); `/code-review medium` on the branch (commit first) and fix the real findings; `tools/upstream_check.py lint` exit 0; search open upstream issues/PRs for the same fix (`gh`); write the issue and PR texts to `D:\Downloads\gemrb\pr-text\issue-drmtxt2-rest-dream.md` / `pr-drmtxt2-rest-dream.md` (from the draft below, if any); then set this task `done`.

## Result (2026-12-04, work task)
- **Rebased** `pr-drmtxt2-upstream-mr` onto `upstream/master` 722720dd5: one signed commit `04fe2d2df` (same diff, +6/-3 in `Game.cpp`); `git diff --stat upstream/master` lists only `gemrb/core/Game.cpp`.
- **Build** `tools/gemrb_build.py` -> `gemrb-build/pr-drmtxt2-upstream-mr-install` (SDL2, `OPENGL_BACKEND=OpenGL`). **Test** `tools/gemrb_rest_dream_test.py <install> fixed`: `restparty()` then `daynight(...)` run, gemrb.exe alive after 15 s. The unfixed crash was shown on 2026-12-01 (above); not rerun on the new base, whose `Game.cpp` line is unchanged (the rebase applied cleanly).
- **Checks:** clang-format 17 on lines 1977-1983: 0 replacements. `tools/upstream_check.py lint`: 0 findings. `gh search` for `drmtxt2` / `RestParty` in gemrb/gemrb: no open issue or PR on it. Unit tests (`-DUSE_TESTS=ON`) not run: the change has no unit-testable surface.
- **Texts:** `D:\Downloads\gemrb\pr-text\issue-drmtxt2-rest-dream.md` (ends `A fix is ready: PR #<number>.`) and `pr-drmtxt2-rest-dream.md` (`Fixes #<issue>`).
- **Review** (`/code-review medium` on `04fe2d2df`): the fix is correct, nothing to change. Two remarks, neither for this PR: a pre-existing unchecked `GetPC(0, false)` in `TextDream` (filed as proposed [upstream-textdream-null-pc](/tasks/upstream-textdream-null-pc.md)), and a nit that the table probe could be cached once per session (not done: the old code made the same lookup on every rest, and the PR stays the smallest fix). Branch reread as a maintainer: one commit, no `.okf/`, no narration comments.
- Done: the branch and texts are ready; the push and PR are [drmtxt2-upstream-mr-submit](/tasks/drmtxt2-upstream-mr-submit.md).
