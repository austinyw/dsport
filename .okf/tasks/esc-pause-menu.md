---
type: task
title: 'Esc pauses and opens a menu'
description: 'Esc should pause the game and open a menu instead of doing nothing (the crash is fixed).'
status: draft
task_state: done
priority: 2
size: S
depends_on: []
touches: [gemrb/GUIScripts/darksun/DSEscGuard.py]
tags: [ui]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-11-24T07:51:15Z
sources:
  - id: plan-md
    resource: git:77ea09f:PLAN.md
    title: 'PLAN.md (removed; tasks moved here)'
  - id: features-md
    resource: git:77ea09f:FEATURES.md
    title: 'FEATURES.md (removed; ideas moved here)'
---

# Esc pauses and opens a menu

## Goal
Result (2026-11-26): done. `DSPauseMenu.py` (Return / Quit to main menu / Exit), opened and closed by Esc via `DSEscGuard`; harness `key` step (posted WM_KEYDOWN/UP with the scan code); scenario `esc_menu` with screenshot. Details: [Esc guard](/engine/esc-guard.md). Save/load entries belong to [Start menu](/tasks/startup-menu.md).

Esc → pause + options menu ([idea](/ideas/esc-pause-menu.md)); `DSEscGuard._OnEsc` is the hook.

## Done when
A harness key step shows the menu in a screenshot.

## Depends on
- Nothing: this task can start now.
