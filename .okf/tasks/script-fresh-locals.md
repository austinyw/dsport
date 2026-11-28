---
type: task
title: 'Fresh GPL locals in script handlers'
description: 'Talk dialogs now start GPL locals at 0 (dlgbuild fresh_locals); check whether bafbuild handlers need the same.'
status: draft
task_state: done
priority: 2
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

A known case (runtime-other-register, 2026-11-27): the steam tank handler GPL 47@0x02fb (D1RG270E.baf). Its random switch sets lflag[1] or lflag[2] and CLONEs; the lflag[1]/lflag[2] blocks after it read `L047F01`/`L047F02` at runtime, so every case also gets a path where the *other* flag is stale (left set by an earlier use). Those impossible paths hold all 55 remaining `FOLLOW(gname[5], gname[8])` TODOs at 47@0x0676 (script dialogs resuming at 47@0x0657 without a CLONE, so OTHER is unknown) and make the switch unit branch past its budget (15 "branch budget" cuts).

**Result (2026-11-28):** handlers start with their chunk's locals at 0 (resets at entry) and cuts carry lflag values into the resume point (not across loops). Steam-tank FOLLOW mentions 121 -> 4, script-dialog TODOs 3,300 -> 2,895; search_flag showed a stale-local greeting and now passes with the corrected flow. Details: translator-internals.

## Approach
- The switch runs in its own unit ('random switch' cut, bafbuild), so the entry's static zeros must reach that unit: carry the static values of the handler chunk's locals across cuts (they are SetGlobal'd, so the runtime value matches), or reset them at the entry and keep them static in resumed units.
- Find bafbuild handlers that read a local before writing it on some path (a static scan like `DialogBuilder.silent_body`); count them first. If there are none, close this task with that result.
- Resumable handlers (`script-resumable-handlers`) span several script passes, so reset only at the handler's entry (resume point 0), never on a resume.

## Done when
Either a scan shows no script handler reads a stale local, or a scenario shows a handler that used to misbehave because of one and now passes.

## Depends on
- Nothing: this task can start now.
