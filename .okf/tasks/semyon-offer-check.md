---
type: task
title: 'Semyon re-offers to be untied after freeing'
description: 'Bug (user-confirmed): freed Semyon (319) still offers "Should I untie you?/I''ll free you!"; fix the lflag 27/7 translation.'
status: draft
task_state: done
priority: 2
size: S
depends_on: []
touches: []
tags: [dialog, verification]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-11-24T07:51:15Z
sources:
  - id: plan-md
    resource: git:77ea09f:PLAN.md
    title: 'PLAN.md (removed; tasks moved here)'
---

# Check Semyon's offer after freeing

## Goal
Once the prisoner is freed, Semyon (319, dialog G0051982) must no longer offer "Should I untie you?" / "I'll free you!". The translated flags (lflag 27/7) are suspected.

**Result (2026-11-27):** fixed. GPL locals start at 0 on every call, but ours are GLOBALs, so 318's talk left lflags 7/27 set for 319 (same chunk 5). Talk dialogs now start their chunk's locals at 0, both statically and with runtime resets (`DialogBuilder.fresh_locals`, [Translator internals](/translation/translator-internals.md)). prisoner_free has two `no_reply` expects (a new harness step); both failed before the fix and pass now, and 31/31 scenarios pass. The few seconds before 319 can be talked to were not investigated. Script handlers became [script-fresh-locals](/tasks/script-fresh-locals.md).

## Findings (user play-test, 2026-11-24)
- Manual play in our build: talked to the tied prisoner (318) and freed him. The CLONE to 319 happened, but it took a few seconds before he could be talked to again. Talking to 319 then offered to untie him again. The user confirmed this is a bug (DS1 does not do this).
- The delay before 319 can be talked to may be expected (TRANSFORM/CLONE timing) but is worth a look while fixing.
- Repro scenario: tests/scenarios/prisoner_free.json already reaches `talk DS319`; add an expect that the untie replies are absent.

## Done when
prisoner_free.json has an expect that the untie/free replies are not offered by 319 after freeing, and it passes.

## Depends on
- Nothing: this task can start now.

## Note from usewith-dialogue-replies (2026-11-24)
G0051982 (and 318's G00503A3) now start with a generated root `usewith319`/`usewith318` (Pot of Water replies; `bafbuild.write_usewith_dialogs`). It is only true while the party carries DI01095 and the speaker is that object (`Name("DS319",Myself)`), so it does not touch the untie/free replies or flags L005F07/L005F27; a fix in the GPL translation stays compatible as long as the generated root is kept first.
