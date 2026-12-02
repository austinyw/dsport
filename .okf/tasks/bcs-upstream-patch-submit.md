---
type: task
title: 'Buffered BCS read: review and hand over the upstream PR'
description: 'After the user answers bcs-upstream-patch: run the owed /code-review medium on pr-bcs-upstream-patch, fix findings, and hand the branch and PR text over; record the PR link.'
status: draft
task_state: needs-user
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
- Commit `75ffdbe86` on `pr-bcs-upstream-patch`, backport `b01734ee5` on `test-bcs-upstream-patch`, PR text draft and own one-pass review: [bcs-upstream-patch](/tasks/bcs-upstream-patch.md).
- Conventions: [GemRB upstream MR conventions](/reference/gemrb-upstream-mrs.md). The `/code-review medium` needs an interactive (non-worker) session.

## State on 2026-12-02 (interactive session with the user)
- The user wants the `/code-review medium`. A first run in the dsport session (`/code-review medium D:\Downloads\gemrb\gemrb-wt\pr-bcs-upstream-patch`) was cancelled by accident after about 7 minutes, before any reviewer reported. The branch is untouched: one commit `75ffdbe86`, clean worktree, `upstream/master` still `1900789bd` (checked with `ls-remote`).
- [bcs-upstream-patch](/tasks/bcs-upstream-patch.md) stays `needs-user` on purpose, so that no unattended worker takes this task: claim it by name in an interactive session (`session.py start --task bcs-upstream-patch-submit`).
- The user was walked through push and PR opening. PR body to use: the draft in bcs-upstream-patch inside GemRB's `PULL_REQUEST_TEMPLATE.md` (Description + checklist), plus the line "I used Claude (an AI assistant) to write this change and the test; I have reviewed and understand it." Compare link: `https://github.com/gemrb/gemrb/compare/master...austinyw:gemrb:pr-bcs-upstream-patch?expand=1`.
- Told to the user, no answer yet: the commit's author is "kalak" with the user's private e-mail, public once pushed; offer a GitHub no-reply address before the push.

## Leads from the cancelled review (unverified working notes of six reviewers, recovered from their transcripts)
About the change:
1. **`malloc` unchecked**: on failure the following `Read` writes into NULL. The old code allocated nothing, so this is a new failure path. Three reviewers; one sketched a guard (free, delete the stream, return).
2. **`Read` return unchecked**: a short or failed read (truncated BIF entry whose recorded size runs past the archive, short `FileStream::Read`) leaves the buffer tail uninitialised and it is parsed anyway; the old per-byte reads delivered every byte that existed. Rated plausible, low impact; `SliceStream` and most of the code base ignore `Read`'s result too.
3. **Garbage size**: if `GetFileSizeEx` (Windows) or `ftell` (POSIX) fails, `Size()` may be garbage and feed `malloc`. Raised, not confirmed.
4. **`malloc` without `<cstdlib>`** in `GameScript.cpp`: relies on a transitive include (as `SlicedStream.cpp` does). Two reviewers were checking, unfinished.
5. **Redundant copy for biffed scripts**: they are already memory-backed (`SliceStream` over a mapped BIF), only loose files gain. Cost judged negligible; a `dynamic_cast` to skip the copy was mentioned as optional.
6. **`originalfile` for biffed scripts** becomes the BIF's base name instead of the resource name. Nothing in the parser reads it today.
Claude's proposal (not yet agreed by the user): one guard for 1 and 2, `if (!data || stream->Read(data, size) != size)` then free, delete, `return NULL` like the existing error path; settle 4 by looking; mention 5 only if a reviewer asks.

Pre-existing, outside this PR (do not fix here; file upstream tasks if they hold up): a truncated script makes `ReadResponse` loop forever (`ReadLine` fails without changing `line`, "RE" never comes); unbounded `%[^"]` in the action parser's `sscanf`; the script cache is keyed by resref only, so `.bs` and `.bcs` of one name collide and a failed load's `DecRef` may erase the other's entry.

Cleared by single reviewers: encrypted scripts still parse; no leak on the early return; stream ownership and virtual destructors; file handle now closes earlier (good); one clean commit.
## Approach
1. Rebase on current `upstream/master` if it moved; rebuild (`tools/gemrb_build.py`).
2. `/code-review medium` on the branch; fix findings (e.g. check the `Read` return value), amend, keep it signed; regenerate `tools/tracy/buffered-bcs.patch`.
3. `needs-user`: the user pushes and opens the PR. Record the link in [GemRB reference](/reference/gemrb-reference.md).

## Done when
The PR link is recorded in GemRB reference.

## Waiting on the user (2026-12-02)
The user set every upstream MR task to needs-user: they take these up themselves. Workers leave it alone; reopen only when the user says so.
