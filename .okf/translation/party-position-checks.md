---
type: pattern
title: "Party position checks"
description: "GETXY and GETPARTY position tests translated into object-rectangle checks."
status: draft
tags: [translator, position, rectangles]
generated:
  by: okf-backfill/0.12.0
  at: 2026-11-24T08:00:00Z
sources:
  - id: git-fa22e60f895f403270db61a4e5cccd0b94f53281
    resource: git:fa22e60f895f403270db61a4e5cccd0b94f53281
    last_modified: 2026-11-24T03:54:53Z
  - id: session-24741933-6db6-4803-9c9f-581007d2c142.jsonl-4933
    resource: session:24741933-6db6-4803-9c9f-581007d2c142.jsonl:4933
    last_modified: 2026-11-24T05:28:40Z
---

# Party position checks

**GemRB side:** bundle `D:/Downloads/gemrb/gemrb/.okf/subsystems/gamescript.md`, `D:/Downloads/gemrb/gemrb/.okf/architecture/scriptable-hierarchy.md`; doc `D:/Downloads/gemrb/gemrb-wt/ship/gemrb/docs/en/Engine/Triggers.txt`; source `D:/Downloads/gemrb/gemrb-wt/ship/gemrb/core/GameScript/` ([map](/engine/index.md#gemrb-side-map)).

DS tests read the party's cell with GETXY; GemRB can check an object's area rectangle. `core._pos_cmp` and `in_boxes` map cell tests to `Exists(<obj>[l.t.r.b])` (cell to area pixels, clamped to the crop) via `ADDITIONAL_RECT`, and `InitBuilder.party_scan` recognises the GETPARTY "anyone in this box" loop idiom whole and emits `Exists([PC][rect])`. Syntax support: [BAF compiler](/pipeline/baf-compiler.md); used by [Arena opening](/gameplay/arena-opening.md).
