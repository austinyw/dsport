---
type: pattern
title: "Project planning docs"
description: "PLAN.md, FEATURES.md and NOTES.md: the files that carry scope, user ideas and handoff state between sessions."
status: draft
tags: [planning, handoff, docs]
generated:
  by: okf-backfill/0.12.0
  at: 2026-11-24T08:00:00Z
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

# Project planning docs

The port is run through plain files in the repo so that a fresh session can resume.

- **PLAN.md**: scope, user decisions, tool layout, open bug list, lessons, and the numbered checklist in section 7 whose first open item is the "Next" pointer. At the end of a session it is rewritten with the current status and "Start here" steps for the successor session (session 3 handed off the translator-to-BAF work this way). Section 6 holds the plaintext-sources architecture ([Plaintext sources pipeline](/pipeline/plaintext-sources-pipeline.md)).
- **FEATURES.md**: the user's ideas file, read at the start of every session; accepted items move to PLAN.md. Jog as the default movement is recorded done; an Esc pause/menu idea sits under [ui]; a walk/jog toggle is still open ([Movement run mode](/gameplay/movement-run-mode.md)).
- **NOTES.md**: install locations of the reference games, pointed to from PLAN.md.

Lessons recorded in PLAN.md: bash escape corruption happened repeatedly, and a Write-tool file loss is why `dsport` is kept under git.

A 2026-11-24 commit rewrote the whole of PLAN.md with identical-looking added and removed text, probably a line-ending change: [UNCLEAR].
