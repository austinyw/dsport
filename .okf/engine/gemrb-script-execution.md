---
type: pattern
title: "GemRB script execution"
description: "GemRB script timing and queue rules that constrain how generated scripts are written."
status: draft
tags: [gemrb, scripts, semantics]
generated:
  by: okf-backfill/0.12.0
  at: 2026-11-24T08:00:00Z
sources:
  - id: git-3f87f93a6ec0df06bc6b53aee94492e68d0b2a44
    resource: git:3f87f93a6ec0df06bc6b53aee94492e68d0b2a44
    last_modified: 2026-11-23T22:28:49Z
  - id: git-6afee7b2250c8266b2fab070780236fca2cd3374
    resource: git:6afee7b2250c8266b2fab070780236fca2cd3374
    last_modified: 2026-11-24T04:49:03Z
---

# GemRB script execution

**GemRB side:** bundle `D:/Downloads/gemrb/gemrb/.okf/subsystems/gamescript.md`, `D:/Downloads/gemrb/gemrb/.okf/architecture/main-loop.md`, `D:/Downloads/gemrb/gemrb/.okf/architecture/scriptable-hierarchy.md`; doc `D:/Downloads/gemrb/gemrb-wt/ship/gemrb/docs/en/Engine/Triggers.txt`; source `D:/Downloads/gemrb/gemrb-wt/ship/gemrb/core/GameScript/` ([map](/engine/index.md#gemrb-side-map)).

Rules recorded from the session notes and code comments (details: [GemRB practicalities](/engine/gemrb-practicalities.md)):

- OnCreation fires for master areas that stay loaded without a party, so it is not a party-entered signal ([Area conversion](/conversion/area-conversion.md)).
- Queued actions run after all blocks in a pass see pre-pass values; maps are IF_NOINT. These govern block ordering.
- One block runs per tick, so long handlers are cut ([Script resumable handlers](/translation/script-resumable-handlers.md)).
- An actor's queue stops at DestroySelf ([GPL script translation](/translation/gpl-script-translation.md)).
- GemRB hit-tests clicks on a creature's feet circle ([Click interaction model](/decisions/click-interaction-model.md)).
