---
type: task
title: 'Frozen installer: run it on a Windows account that never had Python'
description: 'Run build/release/dsport-installer-windows/install.exe on a clean Windows user account or VM with no Python installed, convert DS1 and DS2 and start both games.'
status: draft
task_state: proposed
priority: 5
size: S
parent: installer-standalone-exe
depends_on: [/tasks/installer-standalone-exe.md]
touches: []
tags: [installer, release, needs-user]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-10T13:10:00Z
---

# Frozen installer: run it on a Windows account that never had Python

**Why:** [installer-standalone-exe](/tasks/installer-standalone-exe.md) checked the frozen installer on the dev PC with every Python, venv and uv folder removed from PATH and `PYTHON*` unset (`sys.path` held only `_internal`), but its "Done when" asks for a machine without Python. Only the user can make a clean account or VM; a worker can't.

## Do
- Build it: `.venv/Scripts/python.exe tools/release/freeze_installer.py` (writes `build/release/dsport-installer-windows/`).
- Copy that folder to a clean account or VM (no Python, no VC++ redistributable installed on purpose, to see whether `_internal` needs one), with the GOG DS1 and DS2 and network access (GemRB fetch).
- Run `install.exe` with no options, then `install.exe --game ds2`; start both games from the shortcuts. Note SmartScreen / antivirus prompts.

## Done when
Both games install and start on that account; any missing DLL or prompt is recorded (and fixed or filed).
