---
type: task
title: 'Put requests.toml in the build stamp'
description: 'translate/actions.py reads the git-ignored ref/opends requests.toml at import, but no build stamp records it, so two checkouts can write different TODO texts and both read as fresh.'
status: draft
task_state: proposed
parent: translation-incremental-cache-design
priority: 3
size: S
depends_on: []
touches: [tools/buildstamp.py, tools/translate/actions.py]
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
