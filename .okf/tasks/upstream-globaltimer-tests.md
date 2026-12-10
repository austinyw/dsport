---
type: task
title: 'Upstream #2653 review: a GlobalTimer test suite (fades, shakes, frame hitches)'
description: 'lynx (2026-12-07, PR #2653) asks for a systematic GlobalTimer test suite like the VFS one, on LiveGameFixture or a dedicated fixture. Write it upstream-ready: it must fail on master where #2653 fixes a bug and pass on the branch.'
status: draft
task_state: in-progress
priority: 3
size: M
depends_on: []
touches: [gemrb-wt/pr-globaltimer-tests, D:/Downloads/gemrb/pr-text]
tags: [gemrb, upstream, tests, claude-only]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-10T12:00:00Z
---

# Upstream #2653 review: a GlobalTimer test suite

PR https://github.com/gemrb/gemrb/pull/2653 (issue #2652), branch `pr-fadefromcolor-underflow` (`D:\Downloads\gemrb\gemrb-wt\pr-fadefromcolor-underflow`, head `3100e2517`), first work task [upstream-fadefromcolor-underflow](/tasks/upstream-fadefromcolor-underflow.md).

**Port reason:** #2653 fixes the freeze behind [ds2-d2rg43-init-freeze](/tasks/ds2-d2rg43-init-freeze.md) and is cherry-picked onto `ship` ([ship-fadefromcolor-underflow](/tasks/ship-fadefromcolor-underflow.md)); the maintainer wants more testing before merging it, and a merge drops our cherry-pick.

## The review (lynx, 2026-12-07)
> This one is probably fine, but deserves more testing. The release prologue runs will exercise it well enough for other cases, I hope, but in general GlobalTimer is a good candidate for a test suite.

> The best test cases are some cutscenes, since they drove the evolution of this code. Not in bg1 though, those are too simple. Anyway, what I meant was more of a systematic bunch of tests like we have for e.g. VFS. Using LiveGameFixture or a dedicated one if time management needs to be different.

The cutscene runs (the "more testing" half) are done separately and posted as a reply; this task is the test suite.

## Do
- Read `gemrb/core/GlobalTimer.{h,cpp}`, the VFS tests and `gemrb/tests/LiveGameFixture.h` and its users. Decide whether `GlobalTimer` can be driven with an injected clock (no `Interface` needed) or needs a live game; prefer the smallest fixture that drives the real `Update` / `DoFadeStep` / `DoStep` code.
- Cover at least: FadeToColor and FadeFromColor lengths and end state, a hitch longer than the fade (the #2652 freeze), fade-to then fade-from, screen shake length and end, `IsFading()` / `ViewportIsMoving()` during and after, and that `Update` keeps time while fading (the `startTime` commit).
- The suite must fail on upstream/master where #2653 fixes a bug and pass on the branch: record both runs.
- Where it goes: if #2653 is still open, as a commit on `pr-fadefromcolor-underflow` (rebased on current upstream/master), else a new branch `pr-globaltimer-tests`. Note the choice in the reply.
- Run it as upstream does (`ctest`, `tools/gemrb_build.py --only test`); LiveGameFixture suites need [upstream-live-tests-windows](/tasks/upstream-live-tests-windows.md)'s fix or Linux to run on Windows, so a fixture without a live game is better.
- clang-format clean, `tools/upstream_check.py lint` exit 0, `/code-review medium <branch>`, then the reply and updated PR text in `D:\Downloads\gemrb\pr-text\`, and fill in [upstream-globaltimer-tests-submit](/tasks/upstream-globaltimer-tests-submit.md).

## Done when
The test commit is ready to push, with the before/after runs recorded here, and the `-submit` task says what the user pushes and posts.

## Progress (2026-12-10)
- #2653 still open: rebased `pr-fadefromcolor-underflow` onto upstream/master `56871aa4a`, added `c1d9c793b` (DoFadeStep: no WindowManager in UseAsLibrary) and `20e7b2d6d` (Test_GlobalTimer, 7 tests on LiveGameTest).
