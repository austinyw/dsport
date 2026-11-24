---
type: pattern
title: "Project planning docs"
description: "Deprecated: PLAN.md, FEATURES.md and NOTES.md were replaced by this bundle on 2026-11-24."
status: deprecated
tags: [planning, handoff, docs]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-11-24T07:51:15Z
sources:
  - id: session-a8a6b7a9-76f6-4076-859e-9e21fd04e81d.jsonl-2565
    resource: session:a8a6b7a9-76f6-4076-859e-9e21fd04e81d.jsonl:2565
    last_modified: 2026-11-23T18:21:50Z
  - id: session-a49ba506-41a4-45b6-9d9e-f1db036620a7.jsonl-10
    resource: session:a49ba506-41a4-45b6-9d9e-f1db036620a7.jsonl:10
    last_modified: 2026-11-23T18:33:15Z
  - id: git-36a672af2973a26915368f1971f0ea82423d4fef
    resource: git:36a672af2973a26915368f1971f0ea82423d4fef
    last_modified: 2026-11-23T18:35:45Z
  - id: git-ff14f47252b9179945d1de45f8ae11662f94117f
    resource: git:ff14f47252b9179945d1de45f8ae11662f94117f
    last_modified: 2026-11-23T18:57:36Z
  - id: session-a49ba506-41a4-45b6-9d9e-f1db036620a7.jsonl-1033
    resource: session:a49ba506-41a4-45b6-9d9e-f1db036620a7.jsonl:1033
    last_modified: 2026-11-23T19:02:56Z
  - id: git-df9ac586bc25f6ecca5b6e53d6a2dde0809cae95
    resource: git:df9ac586bc25f6ecca5b6e53d6a2dde0809cae95
    last_modified: 2026-11-23T19:06:45Z
  - id: session-3e63db86-3ecc-4503-96aa-b3372f5e25a6.jsonl-10
    resource: session:3e63db86-3ecc-4503-96aa-b3372f5e25a6.jsonl:10
    last_modified: 2026-11-23T21:21:36Z
  - id: git-b46b2d5cb305b941a6084e5bb65e59fa6d906347
    resource: git:b46b2d5cb305b941a6084e5bb65e59fa6d906347
    last_modified: 2026-11-23T21:57:24Z
  - id: git-e12aaa1b63942bd753783414ed1ffeb8124188c3
    resource: git:e12aaa1b63942bd753783414ed1ffeb8124188c3
    last_modified: 2026-11-23T22:04:43Z
  - id: git-fde24901bd74374c685fedaae87362e1698071c3
    resource: git:fde24901bd74374c685fedaae87362e1698071c3
    last_modified: 2026-11-23T22:09:41Z
  - id: git-b6762d7d33b3896a37cdd6eb36f423920079d7d5
    resource: git:b6762d7d33b3896a37cdd6eb36f423920079d7d5
    last_modified: 2026-11-23T22:21:00Z
  - id: session-24741933-6db6-4803-9c9f-581007d2c142.jsonl-10
    resource: session:24741933-6db6-4803-9c9f-581007d2c142.jsonl:10
    last_modified: 2026-11-23T22:21:30Z
  - id: git-3f87f93a6ec0df06bc6b53aee94492e68d0b2a44
    resource: git:3f87f93a6ec0df06bc6b53aee94492e68d0b2a44
    last_modified: 2026-11-23T22:28:49Z
  - id: git-b8b91448ae8f336a1bcd543a6db8b7be14ce0e6b
    resource: git:b8b91448ae8f336a1bcd543a6db8b7be14ce0e6b
    last_modified: 2026-11-23T22:34:42Z
  - id: git-453df361bf72e2af82b4735cab6907e156275675
    resource: git:453df361bf72e2af82b4735cab6907e156275675
    last_modified: 2026-11-24T02:39:37Z
  - id: git-fa22e60f895f403270db61a4e5cccd0b94f53281
    resource: git:fa22e60f895f403270db61a4e5cccd0b94f53281
    last_modified: 2026-11-24T03:54:53Z
  - id: git-841ddc15a907cf6cb32c00f4fc173ba775c5c456
    resource: git:841ddc15a907cf6cb32c00f4fc173ba775c5c456
    last_modified: 2026-11-24T04:15:17Z
---

# Project planning docs (deprecated)

Superseded on 2026-11-24 by this bundle: plans and checklist → [/tasks/](/tasks/index.md) and [Task workflow](/project/task-workflow.md); decisions → [Port decisions](/decisions/port-decisions.md); ideas → [/ideas/](/ideas/index.md) and the [ideas inbox](/ideas/inbox.md); lessons → [GPL semantics](/translation/gpl-semantics.md), [GemRB practicalities](/engine/gemrb-practicalities.md), [Working rules](/project/working-rules.md); notes and docs → [/reference/](/reference/index.md). The files were deleted (recoverable from git at 77ea09f).

## History
- 2026-11-23 to 2026-11-24: the port was run through plain files. **PLAN.md** held scope, user decisions, tool layout, open bugs, lessons and a numbered checklist whose first open item was the "Next" pointer; it was rewritten at the end of each session with "Start here" steps. **FEATURES.md** was the user's ideas file, read at every session start. **NOTES.md** listed the reference games' install locations. A bash escape corruption (five times) and a Write-tool file loss are why `dsport` is kept under git.
