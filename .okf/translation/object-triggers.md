---
type: architecture
title: "Object triggers"
description: "How GPL CREATE_*_TRIGGER registrations and their handlers run in GemRB."
status: draft
tags: [triggers, bafbuild, dispatch]
generated:
  by: okf-backfill/0.12.0
  at: 2026-11-24T08:00:00Z
sources:
  - id: git-c4180e82e4d6d14f89b3f18a337b137081109b88
    resource: git:c4180e82e4d6d14f89b3f18a337b137081109b88
    last_modified: 2026-11-24T01:07:46Z
  - id: git-063e0df07b1d35ca783acaad92e75817828b5b41
    resource: git:063e0df07b1d35ca783acaad92e75817828b5b41
    last_modified: 2026-11-24T02:39:17Z
  - id: git-453df361bf72e2af82b4735cab6907e156275675
    resource: git:453df361bf72e2af82b4735cab6907e156275675
    last_modified: 2026-11-24T02:39:37Z
  - id: git-b2d90a8571082e81dd9874820cad78d59b14f9af
    resource: git:b2d90a8571082e81dd9874820cad78d59b14f9af
    last_modified: 2026-11-24T04:08:20Z
  - id: git-6afee7b2250c8266b2fab070780236fca2cd3374
    resource: git:6afee7b2250c8266b2fab070780236fca2cd3374
    last_modified: 2026-11-24T04:49:03Z
  - id: session-24741933-6db6-4803-9c9f-581007d2c142.jsonl-4933
    resource: session:24741933-6db6-4803-9c9f-581007d2c142.jsonl:4933
    last_modified: 2026-11-24T05:28:40Z
---

# Object triggers

- GPL trigger kinds (N, L, A, K, U, W, P) map to SetGlobal slots, generating `T<k><oid>` globals. The events are NOORDERS, INLOS, NOTINLOS, ATTACK, LOOK, USE, USEWITH and PICKUP. Dispatch blocks live in the `DS<oid>` creature script or the area script (`bafbuild.py`, `actions.ENTITY`) ([Actor conversion](/conversion/actor-conversion.md)). Handlers are split into resumable units ([Script resumable handlers](/translation/script-resumable-handlers.md)).
- Move-tile and move-box triggers become ARE proximity regions with `<AREA><nn>` handler scripts ([Area conversion](/conversion/area-conversion.md)).
- USE/LOOK on non-actor objects become ARE info points over the sprites, run on click (USE if set, else LOOK), with TODOs for failed cases (`object_boxes`, `click_guard`, `CLICK_ORDER`).
- USE/LOOK on creatures with no talk handler become their dialog ([Creature dialogue](/gameplay/creature-dialogue.md)).
- Reported done as of 2026-11-24 ([Dark Sun port to GemRB](/project/darksun-port-project.md)).
