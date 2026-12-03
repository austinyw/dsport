---
type: task
title: 'PR #2594 review round 2: dlfcn.h check only in CONFIGURE_LINKING'
description: 'lynx asks on #2594 whether the dlfcn.h check can now leave config.cmake. It can: the standalone Apple project it was kept for already fails on master. Move the check to the top of CONFIGURE_LINKING, drop it from config.cmake, amend, retest.'
status: draft
task_state: open
priority: 3
size: S
depends_on: []
touches: [gemrb-wt/pr-efx-configure-order]
tags: [gemrb, upstream, build, claude-only]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-03T20:40:00Z
---

# PR #2594 review round 2: dlfcn.h check only in CONFIGURE_LINKING

**Upstream workflow:** as in [GemRB upstream MR conventions](/reference/gemrb-upstream-mrs.md); the push and the reply are [upstream-efx-configure-order-review2-submit](/tasks/upstream-efx-configure-order-review2-submit.md).

## Context
- PR [#2594](https://github.com/gemrb/gemrb/pull/2594), branch `pr-efx-configure-order` (worktree `D:\Downloads\gemrb\gemrb-wt\pr-efx-configure-order`), pushed head `3fe28db50` (option B from round 1: `INCLUDE(config)` last, checks run with the flags saved before `CONFIGURE_COMPILER`/`CONFIGURE_FOR_SANITIZE`; see [upstream-efx-configure-order](/tasks/upstream-efx-configure-order.md)).
- lynx, inline on `cmake/Helpers.cmake` (the new `CHECK_INCLUDE_FILES("dlfcn.h" HAVE_DLFCN_H)` in `CONFIGURE_LINKING`), 2026-12-03: "Can't this now be removed from config.cmake?"
- Round 1 kept the check in `config.cmake` for `platforms/apple/CMakeLists.txt`, which includes only `config`. But that project already fails on master: `Unknown CMake command "IS_ATTRIBUTE_SUPPORTED"` at `config.cmake` (it never includes `Helpers.cmake`), since `6f2d51b27` (2025-08-15). Checked by configuring `platforms/apple` in WSL on 2026-12-03. So the answer is yes. The Apple breakage itself is [upstream-cmake-apple-project](/tasks/upstream-cmake-apple-project.md), not this PR.

## Steps
1. In `CONFIGURE_LINKING`, run the check at the top of the function, before `IF(STATIC_LINK)`, so `config.h` gets `HAVE_DLFCN_H` with static linking too (round 1 put it inside the `ELSE()`), and drop the cache comment.
2. Remove the `dlfcn.h` line from `config.cmake`.
3. Amend the single commit (no fixup commits) and update its message's "CONFIGURE_LINKING needs HAVE_DLFCN_H" sentence.
4. Retest as round 1 did: fresh configures against master, Windows MSVC (`tools/gemrb_build.py ... --only configure`) and WSL GCC + Clang (stub `SDL2Config.cmake`, OpenAL off): `config.h` and every `HAVE_*`/`PERMITS_*` cache result equal master's except `HAVE_OPENAL_EFX_H`/`BAKE_ICON`. Also one WSL configure with `-DSTATIC_LINK=ON`: `HAVE_DLFCN_H` still set.
5. Update the PR text `D:\Downloads\gemrb\pr-text\pr-efx-configure-order.md` (third bullet, Apple note) and draft the reply to lynx in `D:\Downloads\gemrb\pr-text\review-replies-2594-2596.md` (facts only: the user writes replies in their own words).

## Done when
The amended, signed commit passes the retests, the PR text and reply facts are written; `task_state: done`.
