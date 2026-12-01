---
type: task
title: 'Review GemRB MRs and CONTRIBUTING.md for upstream standards'
description: 'Review every MR/PR in the GemRB repo and CONTRIBUTING.md to learn commit style, review comments, descriptions, and what succeeds vs. fails when submitting upstream MRs.'
status: draft
task_state: done
priority: 5
size: M
depends_on: []
touches: [.okf/reference/]
tags: [gemrb, upstream, research, conventions]
generated:
  by: antigravity/gemini
  at: 2026-11-29T14:46:00Z
---

# Review GemRB MRs and CONTRIBUTING.md for upstream standards

## Goal
Review every MR/PR in the GemRB repository (`github.com/gemrb/gemrb` and/or local checkout at `..\gemrb`) together with `CONTRIBUTING.md`, and distill what makes an acceptable upstream GemRB MR — commit style, PR/MR descriptions, review comments, code/formatting expectations, and especially what succeeds (gets merged) vs. what fails (gets rejected or stalls).

**Result:** Reviewed `CONTRIBUTING.md`, `.github/PULL_REQUEST_TEMPLATE.md`, `.clang-format`, CI workflows, commit history, and all 648 PRs in `github.com/gemrb/gemrb` (508 merged, 136 closed-unmerged, 4 open); documented the distilled guide in [GemRB upstream MR conventions](/reference/gemrb-upstream-mrs.md) and linked it from `gemrb-reference.md` and `reference/index.md`.

## Context
- [GemRB reference](/reference/gemrb-reference.md)
- [Offer the buffered BCS read to GemRB upstream](/tasks/bcs-upstream-patch.md) — first concrete upstream contribution candidate.
- [Document the local GemRB repo at ..\gemrb](/tasks/document-gemrb-repo.md) — local repo used to inspect GemRB code and stage MR commits.

## Approach
1. Read `CONTRIBUTING.md` (and any PR/issue templates or clang-format / CI configs) in the GemRB repo.
2. Inspect all MRs/PRs (merged, closed/unmerged, and open) in the GemRB repo — e.g. via `gh` / GitHub API or exported metadata — studying commit messages, descriptions, maintainer review comments, requested changes, and rejection reasons.
3. Capture the distilled guidelines and success/failure patterns in a new OKF reference concept under `.okf/reference/` (e.g., `gemrb-upstream-mrs.md`) and link it from `.okf/reference/gemrb-reference.md` and `.okf/reference/index.md`.

## Done when
Every GemRB MR/PR and `CONTRIBUTING.md` have been reviewed, and a concise, actionable upstream MR guide (covering commit style, descriptions, review feedback patterns, and what succeeds vs. fails) is saved in `.okf/reference/` and linked from `gemrb-reference.md`.

## Depends on
- Nothing: this task can start now.
