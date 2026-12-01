---
type: task
title: 'Create README and bundle asset license'
description: 'Write README.md referencing COPYING (GPL v2, matching GemRB), noting Dark Sun assets belong to their respective owners, and licensing bundled repo assets under CC BY-SA 4.0 with the license text in LICENSES/.'
status: draft
task_state: done
priority: 4
size: S
depends_on: []
touches: [README.md, LICENSES/]
tags: [docs, licensing]
generated:
  by: antigravity/gemini
  at: 2026-11-29T14:46:00Z
---

# Create README and bundle asset license

## Goal
Add a repository `README.md` that explains the project and documents licensing clearly:
- Code is licensed under `COPYING` (GNU GPL v2), matching what GemRB uses.
- Any assets ported from Dark Sun remain the property of their respective owners (not redistributed in this repo; users supply their own game files).
- Any assets bundled with this repo are licensed under CC BY-SA 4.0, with the full license text included under `LICENSES/` (e.g., `LICENSES/CC-BY-SA-4.0.txt`).

**Result:** Added `README.md` (overview, quick start, layout, and all three licensing terms) and the official CC BY-SA 4.0 legal text in `LICENSES/CC-BY-SA-4.0.txt`.

## Context
- `COPYING` at the repo root (GNU GPL v2).
- [Dark Sun port to GemRB](/project/darksun-port-project.md) for project overview and setup context.

## Approach
1. Add the official CC BY-SA 4.0 full legal text to `LICENSES/CC-BY-SA-4.0.txt`.
2. Write `README.md` at the repo root with a concise overview, quick-start/requirements pointer, and a Licensing section referencing `COPYING`, ownership of ported Dark Sun assets, and CC BY-SA 4.0 for bundled assets (linking to `LICENSES/CC-BY-SA-4.0.txt`).

## Done when
`README.md` exists with all three licensing points clearly stated, `LICENSES/` contains the CC BY-SA 4.0 license text, and links to `COPYING` and `LICENSES/` resolve.

## Depends on
- Nothing: this task can start now.
