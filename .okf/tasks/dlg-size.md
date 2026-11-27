---
type: task
title: 'DLG size'
description: 'DLG files take 117 MB; G1570001.DLG alone is 16 MB.'
status: draft
task_state: open
priority: 3
size: M
depends_on: [/tasks/build-size.md]
touches: [tools/plain/dsrc.py, tools/ie/formats.py]
tags: [build]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-11-27T15:00:00Z
---

# DLG size

## Goal
Find why some DLGs are megabytes (G1570001 16 MB, G2010001 4.8 MB, S0085710 4.2 MB: state or transition explosion in the translation, or duplicated trigger/action strings) and shrink them without changing behaviour.

## Context
- [IE binary formats](/conversion/ie-binary-formats.md), section "TIS tile dedupe" (sizes measured 2026-11-27).

## Done when
Largest DLGs and the DLG total measured before and after; all dialog scenarios pass.

## Depends on
- [Build size](/tasks/build-size.md)
