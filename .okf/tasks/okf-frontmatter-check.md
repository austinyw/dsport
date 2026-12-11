---
type: task
title: 'OKF: catch task frontmatter that is not valid YAML before it is committed'
description: 'Task files are written by hand and nine values broke YAML (unquoted ": " in verify_none, unescaped apostrophe in single-quoted titles); add a cheap check so the bundle stays conformant.'
status: draft
task_state: proposed
parent: okf-task-frontmatter-yaml
priority: 7
size: S
depends_on: []
touches: [tools/okf_tasks.py]
tags: [okf, tooling]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-11T00:00:00Z
---

# OKF: catch task frontmatter that is not valid YAML before it is committed

**Found** (okf-task-frontmatter-yaml, 2026-12-11): eight task files had frontmatter PyYAML rejects, so
`okf_validate.py .okf` was non-conformant and hid new errors. All were hand-written lines: a plain scalar holding
`": "` (`verify_none: harness infrastructure: verified by ...`) or a single-quoted scalar with a bare `'`
(`title: 'Level-up: check DS2's ...'`).

**Why:** the validator runs on every page edit; one bad task file makes every run report errors again.

## Do
1. In `tools/okf_tasks.py` (it already parses frontmatter, no PyYAML in the venv), flag a top-level line whose
   plain value contains `": "` or `" #"`, or whose single-quoted value has an odd `'` inside; print the file and line
   when the board is regenerated (or fail `session.py finish` on a task file the branch changed).
2. Add a selftest case for both shapes.

## Done when
A task file with either shape is reported by the board run, and `okf_validate.py .okf` stays conformant.
