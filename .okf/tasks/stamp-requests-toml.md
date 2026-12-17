---
type: task
title: 'Put requests.toml in the build stamp'
description: 'translate/actions.py reads the git-ignored ref/opends requests.toml at import, but no build stamp records it, so two checkouts can write different TODO texts and both read as fresh.'
status: draft
task_state: done
parent: translation-incremental-cache-design
priority: 3
size: S
depends_on: []
touches: [tools/translate/actions.py, .okf/pipeline/translation-cache-design.md, .okf/reference/ds2-request-codes.md]
verify_none: 'no game behaviour changes: Stage A output is byte-identical for both games, built with an empty ref/ (see Result)'
tags: [build, translation, cache]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-17T00:00:00Z
---

# Put requests.toml in the build stamp

**Justification:** found while listing cache key inputs. It changes TODO wording only as far as the code read shows, and a release has no `ref/`.

## Approach
Either commit the code-to-name table the translator needs, or record the file's hash in the Stage A stamp (as `demo` is).

## Done when
A changed or missing `requests.toml` either cannot change Stage A output or makes `buildstamp.py` report STALE.

## Result
2026-12-17: the 20 names and effect texts are now a table in `translate/actions.py` (`_REQ`, with the MIT source named); nothing in Stage A reads `requests.toml` any more, so a changed or missing copy cannot change the output. An edit to the table is an edit to `actions.py`, which the stamp already records.
- Proof: both games built `ab` with `DS_REF` set to an empty folder. DS1: all 5998 files of `work/ds1/src` have the same SHA-1 as main's Stage A that seeded the worktree. DS2: `diff -rq` against main's Stage A of c8f86679 finds no difference; the two stamps differ only in `actions.py`. (The DS2 seed, 0e40bcef, was older than the fork and does differ, from translator changes already on main.)
- Site totals (`todo_summary.py`): DS1 951 before and after; DS2 3520 in both compared trees (3522 in the older seed).
