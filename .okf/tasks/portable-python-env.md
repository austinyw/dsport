---
type: task
title: 'Tools: requirements.txt, explicit text encodings, OS-neutral run instructions'
description: 'Pin the Python dependencies, give every text-mode open() an encoding and newline so builds are identical on every OS, and stop telling users to run .venv/Scripts/python.exe.'
status: draft
task_state: open
priority: 7
size: S
depends_on: [/tasks/mac-linux-support.md]
touches: [requirements.txt, tools/actors.py, tools/build_game.py, tools/doors.py, tools/items.py, tools/portraits.py, tools/plain/baf.py, tools/translate/driver.py, tools/storeui.py, tools/okf_tasks.py]
tags: [platform, build]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-11-27T18:00:00Z
---

# Tools: requirements.txt, explicit text encodings, OS-neutral run instructions

## Goal
`pip install -r requirements.txt` sets up the tools on any OS, and a build gives the same bytes on Windows and Linux.

## Context
- Audit item 3 in [platform-support](/project/platform-support.md): 27 text-mode `open()` calls without `encoding`/`newline` (list: `grep -rnE "open\(" tools | grep -vE "'rb'|'wb'|encoding"`, harness excluded); the venv has Python 3.13, Pillow 13.0, numpy 2.5.
- Windows writes CRLF today for those files: pinning `newline` to the current Windows output keeps Windows builds byte-identical.

## Approach
1. `requirements.txt` with Pillow and numpy (minimum versions).
2. `encoding='utf-8'` (or `ascii`) and, for writes, `newline='\r\n'` on each call site.
3. Docstrings that say `.venv/Scripts/python.exe` for an end-user tool say `python` instead (dev-only tools may keep it).

## Done when
A Windows build is byte-identical to before and the full scenario suite passes.
