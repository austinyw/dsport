---
type: task
title: 'Buffered BCS read: fix the SonarCloud quality gate on PR #2588'
description: 'SonarCloud failed #2588 on new-code maintainability (malloc/free, new/delete); rework CacheScript to map loose scripts with MappedFileMemoryStream and a unique_ptr, add tools/upstream_check.py to catch this before handing a PR branch over.'
status: draft
task_state: done
priority: 3
size: S
depends_on: [/tasks/bcs-upstream-patch-submit.md]
touches: [gemrb-wt/pr-bcs-upstream-patch, tools/tracy/buffered-bcs.patch, tools/upstream_check.py, .okf/reference/gemrb-upstream-mrs.md]
tags: [performance, gemrb, upstream, claude-only]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-02T20:00:00Z
---

# Buffered BCS read: fix the SonarCloud quality gate on PR #2588

## Goal
PR https://github.com/gemrb/gemrb/pull/2588 passes SonarCloud's quality gate, and later upstream PRs are checked for the same before the user pushes them.

## What SonarCloud reported (2026-12-02, on `20d22c8e9`)
Quality gate ERROR: `new_maintainability_rating` C (needs A). Five critical maintainability findings, all in `CacheScript`: `cpp:S1231` on `malloc` and `free`, `cpp:S5025` on `delete` (x2) and `new MemoryStream`. Reliability, security, duplication and hotspots were fine. PRs #2579-#2585 all pass the gate.

## Fix: `41d4b966d` on `pr-bcs-upstream-patch` (SSH-signed)
- No copy any more: where `SUPPORTS_MEMSTREAM` is defined (every platform but the exotic ones), a script that comes as a `FileStream` (a loose file) is reopened as a `MappedFileMemoryStream`, as BIF files already are; if mapping fails, the `FileStream` is kept (old behaviour). Biffed scripts are memory-backed already and stay as they are.
- The stream is held in a `std::unique_ptr<DataStream>`: the old `delete stream` lines are gone, `ReadResponseBlock(stream.get())`.
- No `malloc`/`free`/`new`/`delete` in the change; the read-failure path of `20d22c8e9` disappears with the copy.
- Encryption: `CacheScript` never calls `CheckEncrypted` (only the 2DA and IDS importers do), so a mapped stream reads the same bytes as the `FileStream` did.
- Commit title is now "GameScript::CacheScript: parse loose scripts from a mapped file".
- Checked: Windows opens the mapping while the `FileStream` still holds the file (`fopen` shares reads): a temporary log line showed the demo mapping `DPLAYER3`, `AR0100`, `RANDWALK`, `RANDWLKC`, no fallback, no parse warning (removed before the commit). Demo probe exit 0; `Test_gemrb_core` 193 pass, only the known `VFSTest.MakeDirectories`/`RemoveDirectoryW` fail ([gemrb-ctest-local](/tasks/gemrb-ctest-local.md)); clang-format 17 clean on the changed lines; `tools/upstream_check.py lint` 0 findings.
- Not re-measured with Tracy: the parser still reads from a `MemoryStream` (the mapping is one), which is what the 14 ms figure measured.
- `tools/tracy/buffered-bcs.patch` regenerated from `41d4b966d`.

## Avoiding it next time
- `tools/upstream_check.py lint <gemrb worktree>`: flags added C/C++ lines that SonarCloud rejects (`cpp:S1231`, `cpp:S5025`, `cpp:S4962` NULL); reproduces the five #2588 findings line for line on `20d22c8e9`. `upstream_check.py sonar <PR>` reads the gate, issues and hotspots after a push. `--selftest` covers the lint.
- [GemRB upstream MR conventions](/reference/gemrb-upstream-mrs.md): quality-gate notes, checklist step 3b (lint before `needs-user`), step 5 (`sonar` after each push), and "Perfect commits" (modern C++ in new lines even where the file is old-style).
- All other pending `pr-*` branches lint clean (2026-12-02).

## Done (2026-12-02)
- The user force-pushed `41d4b966d`. A plain `--force-with-lease` was refused as "stale info" because the clone had no `origin/pr-bcs-upstream-patch` tracking ref; the explicit lease `--force-with-lease=pr-bcs-upstream-patch:<old sha>` (old sha read with `git ls-remote origin pr-bcs-upstream-patch`) worked.
- SonarCloud re-analysed `41d4b966d`: quality gate passed, 0 issues, 0 hotspots; `upstream_check.py sonar 2588` exit 0. PR mergeable, description updated (fixes #2587).
- Still open on the PR, nothing for us to do: GitHub Actions (Builders, Style checks) are `action_required` (first-time contributor: a maintainer must approve the runs); AppVeyor was queued. The user was asked to rename the PR title to the commit title.
- Review comments from maintainers on #2588: a new task.

## Done when
`upstream_check.py sonar 2588` exits 0.
