---
type: pattern
title: "Prisoner freeing"
description: "The arena prisoner conversation and release sequence in region 2A, covered by the prisoner_free scenario."
status: draft
tags: [arena, prisoner, scenario]
generated:
  by: okf-backfill/0.12.0
  at: 2026-11-24T08:00:00Z
sources:
  - id: git-e12aaa1b63942bd753783414ed1ffeb8124188c3
    resource: git:e12aaa1b63942bd753783414ed1ffeb8124188c3
    last_modified: 2026-11-23T22:04:43Z
  - id: git-b8b91448ae8f336a1bcd543a6db8b7be14ce0e6b
    resource: git:b8b91448ae8f336a1bcd543a6db8b7be14ce0e6b
    last_modified: 2026-11-23T22:34:42Z
---

# Prisoner freeing

The tied-up prisoner (object 318) is talked to, asked the water question, and freed; the scenario expects global `L005F08` = 1. The release uses TRANSFORM/CLONE ([GPL script translation](/translation/gpl-script-translation.md)): DS319 and DS2603 are created, DS318 is removed, and a player's click on DS319 straight after the free (aimed at his screen position, view left as the dialog's end put it) must start his dialog G0051982. The scenario passes in game ([Play-test harness](/testing/play-test-harness.md)).

## History

- 2026-11-23 (session 3): open problems were that DS319 and DS280 were placed in no region (so ActionOverride failed) and that CHARNAME was shown literally. The placement was fixed by mapping TRANSFORM and CLONE and building CREs for script-created creatures ([Actor conversion](/conversion/actor-conversion.md)). The literal CHARNAME was fixed on 2026-11-27 ([charname-reply-token](/tasks/charname-reply-token.md)): his "I... who are you?" greeting (RandomNum branch 3) now offers the PC's name as a reply. The earlier prisoner-dialog bug (continue button off screen) is covered in [Dialog continue window](/engine/dialog-continue-window.md).
