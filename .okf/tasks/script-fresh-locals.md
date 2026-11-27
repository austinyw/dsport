---
type: task
title: 'Fresh GPL locals in script handlers'
description: 'Talk dialogs now start GPL locals at 0 (dlgbuild fresh_locals); check whether bafbuild handlers need the same.'
status: draft
task_state: open
priority: 3
size: M
depends_on: []
touches: [tools/translate/bafbuild.py]
tags: [translation, scripts]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-11-27T01:20:00Z
---

# Fresh GPL locals in script handlers

## Goal
GPL locals are per-call stack state that start at 0 ([GPL semantics](/translation/gpl-semantics.md)). Talk dialogs honour this since semyon-offer-check (`DialogBuilder.fresh_locals`, [Translator internals](/translation/translator-internals.md)). Script handlers that bafbuild translates (triggers, area entry, resumable handlers) still read the `L<chunk>F/N` GLOBALs left by earlier calls.

## Approach
- Find bafbuild handlers that read a local before writing it on some path (a static scan like `DialogBuilder.silent_body`); count them first. If there are none, close this task with that result.
- Resumable handlers (`script-resumable-handlers`) span several script passes, so reset only at the handler's entry (resume point 0), never on a resume.

## Done when
Either a scan shows no script handler reads a stale local, or a scenario shows a handler that used to misbehave because of one and now passes.

## Depends on
- Nothing: this task can start now.
