---
type: task
title: 'Buffered BCS read: review and hand over the upstream PR'
description: 'After the user answers bcs-upstream-patch: run the owed /code-review medium on pr-bcs-upstream-patch, fix findings, and hand the branch and PR text over; record the PR link.'
status: draft
task_state: done
priority: 3
size: S
depends_on: [/tasks/bcs-upstream-patch.md]
touches: [gemrb-wt/pr-bcs-upstream-patch, tools/tracy/buffered-bcs.patch, .okf/reference/gemrb-reference.md]
tags: [performance, gemrb, upstream, claude-only]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-01T23:30:00Z
---

# Buffered BCS read: review and hand over the upstream PR

## Goal
The `CacheScript` memory-buffer commit is reviewed, pushed by the user and open as a PR on github.com/gemrb/gemrb.

## Context
- PR branch `pr-bcs-upstream-patch` (worktree `D:\Downloads\gemrb\gemrb-wt\pr-bcs-upstream-patch`), history and PR text draft: [bcs-upstream-patch](/tasks/bcs-upstream-patch.md). The 0.9.5 backport `b01734ee5` on `test-bcs-upstream-patch` is the pre-review version (no read check).
- Conventions: [GemRB upstream MR conventions](/reference/gemrb-upstream-mrs.md). The `/code-review medium` needs an interactive (non-worker) session.

## Status (2026-12-02): reviewed, fixed, ready to push
- **Rebased** onto upstream/master `a6e366082` (7 new commits, none in `GameScript/`, no conflicts). Commit now `20d22c8e9`, SSH-signed (`G`).
- **`/code-review medium`** (typed by the user; 4 findings):
  1. important: the `Read` result was ignored, so a short or failed read parsed uninitialised memory. **Fixed.**
  2. nit: `malloc` unchecked (NULL into `Read`). **Fixed** by the same guard: `if (!data || stream->Read(data, size) != static_cast<strret_t>(size))` logs an error, frees, deletes the stream, returns `nullptr`. On an empty file where `malloc(0)` returns NULL this error now replaces "Not a Compiled Script file"; both return `nullptr`.
  3. nit: small biffed scripts were copied twice (`SliceStream` already returns a `MemoryStream` for <= 16 KB). **Fixed:** the buffering is skipped when `dynamic_cast<MemoryStream*>(stream)` succeeds (core already uses `dynamic_cast` in 6 places).
  4. pre-existing: `SliceStream` ignores its own `Seek`/`Read` results. Not in this PR.
  The commit message gained one sentence on 2 and 3. `<cstdlib>` stays transitive, as in `SlicedStream.cpp`.
- **Tests:** built with `tools/gemrb_build.py` (`gemrb-build\pr-bcs-upstream-patch-install`); demo probe exit 0; `Test_gemrb_core` run by hand with the source `gemrb\` folder as working directory: 193 pass, only the known `VFSTest.MakeDirectories` / `RemoveDirectoryW` fail ([gemrb-ctest-local](/tasks/gemrb-ctest-local.md), same on master).
- `tools/tracy/buffered-bcs.patch` regenerated from `20d22c8e9` (master diff).
- Pre-existing, outside this PR, from the first (cancelled) review run, unverified: a truncated script makes `ReadResponse` loop forever; unbounded `%[^"]` in the action parser's `sscanf`; the script cache is keyed by resref only, so `.bs` and `.bcs` of one name collide.

## Done (2026-12-02)
The user pushed `pr-bcs-upstream-patch` (author e-mail left as it was), opened issue https://github.com/gemrb/gemrb/issues/2587 (bug-report template, text by Claude) and PR https://github.com/gemrb/gemrb/pull/2588. Links recorded in [GemRB reference](/reference/gemrb-reference.md). Follow-up review comments on the PR: a new task.

## Hand-over steps (kept for the next upstream PR)
1. Author e-mail: the commit's author is "kalak" with the user's private e-mail, public once pushed; offer the GitHub no-reply address before the push.
2. Push `pr-bcs-upstream-patch` to `origin` (austinyw/gemrb) and open the PR: `https://github.com/gemrb/gemrb/compare/master...austinyw:gemrb:pr-bcs-upstream-patch?expand=1`. Body: the draft in [bcs-upstream-patch](/tasks/bcs-upstream-patch.md) inside GemRB's `PULL_REQUEST_TEMPLATE.md` (Description + checklist), plus "I used Claude (an AI assistant) to write this change and the test; I have reviewed and understand it."
3. Then record the PR link in [GemRB reference](/reference/gemrb-reference.md).

## Done when
The PR link is recorded in GemRB reference.
