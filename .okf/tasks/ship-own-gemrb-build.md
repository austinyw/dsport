---
type: task
title: 'Develop against our own GemRB build; delete the downloaded binary'
description: 'dsport development runs our own GemRB build (a ship branch: the shipped commit plus our pending fixes); end users get a released GemRB. Delete the downloaded win32 binary.'
status: draft
task_state: done
priority: 3
size: S
depends_on: [/tasks/gemrb-source-build.md]
touches: [tools/paths.py, tools/install.py, tools/gemrb_build.py]
tags: [gemrb, build]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-01T05:30:00Z
---

# Run our own GemRB build instead of the downloaded binary

## Goal
`DS_GEMRB` defaults to our build (`gemrb-build\ship-install`) and the downloaded binary is gone, so there is one GemRB on disk.

Result (2026-12-01): `tools/paths.py` defaults `GEMRB` to `ROOT\gemrb-build\ship-install`; the generated cfg's `GemRBPath`/`PluginsPath` name it and the full suite passes on it 84/84 (352 s, -j4). `gemrb_build.py` no longer silently needs the root's `SDL2.dll` (exits with a message if `runtime\SDL2.dll` is missing). The delete waits for the user's confirmation: [delete-downloaded-gemrb](/tasks/delete-downloaded-gemrb.md) (needs-user).

## User's decision (2026-12-01)
- Development may carry our fixes on a `ship` branch of the GemRB clone until upstream merges them.
- End users get a released GemRB, never our build. "Our fixes are going upstream or going to be lost": every engine fix is an upstream-PR task, and the port must not depend on a fix upstream has not released.
- Delete the downloaded binary once our build passes the suite (confirm the delete with the user).

## Notes from gemrb-source-build (2026-12-01)
`gemrb-build\ship-install` exists and passes the suite 74/74. It runs on the shipped binary's SDL2.dll (`gemrb-build\runtime\SDL2.dll`, copied before the binary goes); see [Building GemRB from source](/reference/gemrb-source-build.md).

## Done when
Paths default to our install, the suite passes on it, and the binary is deleted (after the user confirms the delete).
