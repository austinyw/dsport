---
type: task
title: 'OKF: four task files have frontmatter that is not valid YAML'
description: 'okf_validate.py reports the bundle non-conformant because four task files have unquoted colons in verify/verify_none values; quote them so the bundle validates again.'
status: draft
task_state: proposed
parent: dso-region-catalogue
priority: 6
size: S
depends_on: []
touches: [.okf/tasks]
tags: [okf, tooling]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-10T00:00:00Z
---

# OKF: four task files have frontmatter that is not valid YAML

**Found** (dso-region-catalogue, 2026-12-10): `py -3 <okf plugin>/okf_validate.py .okf` ends "non-conformant (4 error(s))",
all `§11.1 frontmatter is not valid YAML: mapping values are not allowed here`:
- `tasks/harness-dummy-video.md` line 6 (`verify_none: harness infrastructure: verified by ...`)
- `tasks/installer-voice-pack.md` line 6 (`... (session.py gate: no game needs a receipt) ...`)
- `tasks/sprite3d-thrikreen-arms-colour.md` line 6 (`... --video hidden: "PASS expects 1/1" ...`)
- `tasks/sprite3d-thrikreen-model-rework.md` line 11 (`...: "expect ok every stance ..."`)

**Why:** every page edit is checked with the validator, and these four errors hide any new one.

## Do
1. Quote the values (single quotes, doubling inner `'`), keeping the text; check `session.py` still reads the
   `verify:` / `verify_none:` lines of those tasks (it may parse them without YAML).
2. Optionally make `session.py` / the task writer quote such values so new tasks stay valid.

## Done when
`okf_validate.py .okf` reports no errors.
