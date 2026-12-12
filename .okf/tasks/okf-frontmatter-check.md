---
type: task
title: 'OKF: catch task frontmatter that is not valid YAML before it is committed'
description: 'Task files are written by hand and nine values broke YAML (unquoted ": " in verify_none, unescaped apostrophe in single-quoted titles); add a cheap check so the bundle stays conformant.'
status: draft
task_state: done
parent: okf-task-frontmatter-yaml
priority: 7
size: S
depends_on: []
touches: [tools/okf_tasks.py, .okf/tasks/sprite3d-gear-steel-flag-drop.md]
verify_none: "dev tool only (task board lint); checked by okf_tasks.py --selftest, --check and a PyYAML cross-check"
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


## Result
**Result** (2026-12-12, done): `okf_tasks.yaml_issues` flags a top-level plain value with `: ` (or a trailing `:`) or ` #`, and a single-quoted value with a lone `'`; `check()` reports each as `.okf/tasks/<slug>.md:<line>: frontmatter is not valid YAML: ...`, so the board run prints it and `--check` exits 1. `okf_tasks.py --selftest`: ok (11 checks). Cross-checked against PyYAML on all 1189 task files: the only disagreement was `sprite3d-gear-steel-flag-drop` (a plain `verify_none` holding ` #2649`, valid YAML but truncated to a comment), now quoted; `--check` ok, `okf_validate.py .okf` conformant (25 warnings, none new). A temp-dir probe with both shapes printed both with line numbers.
