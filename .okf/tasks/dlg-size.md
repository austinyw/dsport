---
type: task
title: 'DLG size'
description: 'DLG files take 117 MB; G1570001.DLG alone is 16 MB.'
status: draft
task_state: done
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

**Result (2026-11-27):** two causes. (1) Forks that change nothing: the S008 dialogs had 8,192 identical transitions; `dsrc.merge_transitions` merges adjacent transitions that differ only in `X`/`!X` (S0085710 4.2 MB → 433 bytes). (2) Repeated strings: `write_dlg` stores each trigger/action string once. DLG total (1,179 files, traced) 117.8 → 83.6 MB; untraced about 108.5 → 33 MB. 1,122 DLGs identical, 57 differ only by merges; 41/41 scenarios pass. G1570001 (9.5 MB) is a real explosion in the translator: [follow-up](/tasks/g1570001-forks.md). Details in [IE binary formats](/conversion/ie-binary-formats.md) and [Translator internals](/translation/translator-internals.md).

## Context
- [IE binary formats](/conversion/ie-binary-formats.md), section "TIS tile dedupe" (sizes measured 2026-11-27).

## Done when
Largest DLGs and the DLG total measured before and after; all dialog scenarios pass.

## Depends on
- [Build size](/tasks/build-size.md)
