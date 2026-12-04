---
type: pattern
title: "Storage region teleports"
description: "TELEPORT into DS region 255 (storage) becomes DestroySelf when the object never returns."
status: draft
tags: [translator, teleport, storage]
generated:
  by: okf-backfill/0.12.0
  at: 2026-11-24T08:00:00Z
sources:
  - id: git-7db525ea6010c1b3bdfe8126aded98f52b4ab5ad
    resource: git:7db525ea6010c1b3bdfe8126aded98f52b4ab5ad
    last_modified: 2026-11-24T04:21:13Z
---

# Storage region teleports

**GemRB side:** bundle `D:/Downloads/gemrb/gemrb/.okf/subsystems/gamescript.md`; source `D:/Downloads/gemrb/gemrb-wt/ship/gemrb/core/GameScript/` ([map](/engine/index.md#gemrb-side-map)).

Region 255 is DS's out-of-play storage. A TELEPORT of a non-player object into it becomes `DestroySelf()` unless some TELEPORT elsewhere brings that object back (`core.scan_returning`, kept in `driver.Ctx.returning`); returning objects keep a TODO because the sender is translated without seeing the later return. 235 of the 252 objects sent there never come back. Teleport TODOs fell from 531 to 47. See [GPL script translation](/translation/gpl-script-translation.md).
