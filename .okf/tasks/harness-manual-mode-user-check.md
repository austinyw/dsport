---
type: task
title: 'Harness manual mode: visible check by the user'
description: 'The user runs harness.py prisoner_free --manual on the visible desktop, frees the prisoner, closes with Alt+F4, and confirms the report shows the recorded play and the archive appears.'
status: draft
task_state: done
priority: 6
size: S
depends_on: [/tasks/harness-manual-mode.md, /tasks/harness-record-play.md]
touches: []
tags: [harness, testing, user-check]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-02T18:30:00Z
sources:
  - id: parent
    resource: /tasks/harness-manual-mode.md
    title: 'Harness: manual mode'
---

# Harness manual mode: visible check by the user

## Goal
Confirm `--manual` on the visible desktop, which agents may not use (`harness.visible_allowed`), and that it records the play ([harness-record-play](/tasks/harness-record-play.md), checked by an agent only as a scripted `--record` run of prisoner_free).

## Context
[Harness: manual mode](/tasks/harness-manual-mode.md) was checked on the hidden desktop only: WM_CLOSE (what Alt+F4 sends) ended the game, and the report came out PASS. A real Alt+F4 in a visible window was not tested. GemRB may handle the close request differently once the window has focus, for example by asking for confirmation.

## User answer (2026-12-03)
The user ran it on the visible desktop: "it looks like it was recorded". Manual mode and its recording work.

## For the user
In a PowerShell window (from `D:\Downloads\gemrb\dsport`):
```
.venv/Scripts/python.exe tools/harness.py prisoner_free --manual
```
1. The game opens in the arena region next to the tied-up prisoner. It stays open after 2+ minutes.
2. Talk to the prisoner, ask about water, then free him ("I'll free you!").
3. Press Alt+F4. The game closes, and the console prints `scenario prisoner_free: PASS ... end: manual, closed by the user` plus `(run archived to ...)`.
4. The report lists `dialog G00503A3 opened`, the pages with `>` on your replies, `var` lines (e.g. `L005F08 0->1`, `TW319 0->1`), and `actor  DS318 removed` / `actor  DS319 created`, in a few dozen lines.
5. Optional (added by [harness-play-to-scenario](/tasks/harness-play-to-scenario.md)): `.venv/Scripts/python.exe tools/play2scenario.py <the archived run folder> --stdout` prints a draft scenario: `talk DS318`, the two `say` steps, `continue`, `until Exists("DS319")`, a `dialog` step for 319 only if you talked to him (a manual click is not recorded; its note says so), and expects such as `L005F08 = 1`, `!Exists("DS318")`. A session can turn that draft into a passing scenario; no need to run it yourself.

Answer: works / what went wrong. If Alt+F4 shows a GemRB quit prompt or the host hangs, file a fix task.

## Done when
The user confirms steps 1-4.

## Depends on
- [harness-manual-mode](/tasks/harness-manual-mode.md)
