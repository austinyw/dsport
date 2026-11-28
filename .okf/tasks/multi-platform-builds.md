---
type: task
title: 'Multi-platform builds (Windows, macOS, Linux)'
description: 'Eventually: the install and build tools run on Windows, macOS and Linux, so an end user on any of them can port their own copy of Dark Sun and play it with that platform''s GemRB.'
status: draft
task_state: open
priority: 7
size: L
depends_on: [/tasks/mac-linux-support.md, /tasks/portable-gemrb-layout.md, /tasks/case-insensitive-inputs.md, /tasks/portable-python-env.md]
touches: [tools/install.py, tools/build_game.py, tools/paths.py]
tags: [platform, install, build]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-11-27T17:00:00Z
---

# Multi-platform builds (Windows, macOS, Linux)

## Goal
A user on Windows, macOS or Linux runs the install/build from their own Dark Sun files and gets a game that starts in their platform's GemRB. The steps are documented for each OS.

## Context
- Low priority on purpose (user, 2026-11-27: "eventually"). `priority` normally runs 1 to 3; 7 puts it after everything else.
- [mac-linux-support](/tasks/mac-linux-support.md) does the audit first: which tools are Windows-only, and which ones end users need (install, build) versus only developers (harness).
- GemRB itself builds on all three platforms; the port ships data and GUIScripts plus the conversion tools.

## Approach
1. The audit gaps are their own tasks: [portable-gemrb-layout](/tasks/portable-gemrb-layout.md), [case-insensitive-inputs](/tasks/case-insensitive-inputs.md), [portable-python-env](/tasks/portable-python-env.md) (see [platform-support](/project/platform-support.md)). The harness stays Windows-only.
2. Run install + build on Linux (CI container or WSL) and on macOS, if a Mac is available, against that platform's GemRB.
3. Consider CI that builds on all three platforms (needs the game files, so probably a smoke test on a tiny fixture instead).
4. Write the per-OS install instructions.

## Done when
Install and build succeed on all three platforms, the game reaches the first area on each, and the instructions are in the bundle.

## Depends on
- [mac-linux-support](/tasks/mac-linux-support.md)
