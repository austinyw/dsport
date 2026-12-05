---
type: task
title: 'upstream_check.py lint: constant macros and a stale base'
description: 'SonarCloud failed #2616 and #2620 (and left an issue on #2614): a new #define (cpp:S5028) and old lines counted as new because the branches were based on an older upstream master. The lint now flags both.'
status: draft
task_state: done
priority: 3
size: XS
depends_on: []
touches: [tools/upstream_check.py, .okf/reference/gemrb-upstream-mrs.md]
tags: [gemrb, upstream, workflow]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-04T23:45:00Z
---

# upstream_check.py lint: constant macros and a stale base

## Context
After the 2026-12-04 submit batch, SonarCloud reported (`upstream_check.py sonar`):
- #2620: two `cpp:S5025` raw `delete` in `GameScript::CacheScript`, lines from 2021 the PR did not touch. Upstream master had since moved `CacheScript` to `std::unique_ptr` (#2588 and later); the branch forked from `a6e366082`, so SonarCloud counted the old lines as new.
- #2616: the same two `delete`s, `cpp:S3776` in `GSUtils.cpp` (a function master rewrote since), and `cpp:S5028` for the new `#define TF_NEXT_OBJECT`.
- #2614: `cpp:S3776` in `CreateCreatureCore`, untouched by the PR (gate passed, issue open).
The lint passed all three: it knew no macro rule and never looked at the base.

## Change
- `RULES`: `cpp:S5028` for object-like `#define NAME value` (not function-like macros or include guards).
- `stale_files`: files the branch changes that the base also changed after the merge base; printed as `stale base: ...; rebase onto ... first`, exit 1.
- Selftest extended (macro cases). Conventions step 3b says so.
- Checked: selftest ok; rebased `pr-next-trigger-object` and `pr-bcs-null-response-set` exit 0; the stacked local `pr-next-trigger-object-text` (old macro, old base) and `pr-bcs-truncated-eof` (old base) exit 1 with the expected lines.

## Done when
The lint catches both causes; done 2026-12-04. The PR branches themselves were rebased and fixed in the same session (see [GemRB reference](/reference/gemrb-reference.md)).
