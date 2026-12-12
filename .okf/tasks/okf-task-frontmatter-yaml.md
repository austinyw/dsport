---
type: task
title: 'OKF: four task files have frontmatter that is not valid YAML'
description: 'okf_validate.py reports the bundle non-conformant because four task files have unquoted colons in verify/verify_none values; quote them so the bundle validates again.'
status: draft
task_state: done
parent: dso-region-catalogue
priority: 6
size: S
depends_on: []
touches: [.okf/tasks]
verify_none: task-file frontmatter only (no game, tool or scenario change); okf_validate.py .okf now reports conformant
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

## Result
Quoted nine frontmatter values in eight task files (the four listed, plus the same error in
`sprite3d-thrikreen-party-figure` and unescaped `'` inside single-quoted titles/descriptions of
`levelup-ds2-party`, `levelup-portrait-flag`, `levelup-training-powers-spells`). Each new value was checked to load
back to the same text with PyYAML. `py -3 okf_validate.py .okf`: before "non-conformant (8 error(s))", after
"conformant (24 warning(s))". `receipt.task_verify` reads `verify_none` by regex and only tests it is non-empty, and
`okf_tasks._scalar` unescapes `''`, so both still read the quoted values. Do step 2 (writer-side quoting) not done:
these values are written by hand, not by a tool; follow-up `okf-frontmatter-check` proposes a check instead.
