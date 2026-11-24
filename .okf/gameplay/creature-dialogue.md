---
type: pattern
title: "Creature dialogue"
description: "Creature USE/LOOK handlers built as dialogs switched by the creature's script."
status: draft
tags: [creatures, dialog, click]
generated:
  by: okf-backfill/0.12.0
  at: 2026-11-24T08:00:00Z
sources:
  - id: git-6afee7b2250c8266b2fab070780236fca2cd3374
    resource: git:6afee7b2250c8266b2fab070780236fca2cd3374
    last_modified: 2026-11-24T04:49:03Z
---

# Creature dialogue

`bafbuild.translate_inits` (actor branch) builds each USE/LOOK handler as a talk-style dialog: `SetDialog` with a `D<oid>` marker, switched by the creature's script when the `TU`/`TL` handler variables change. `core.scan_talkers` collects objects with a `CREATE_TALKTO_TRIGGER` anywhere in GPL/MAS (`ctx.talkers`); those keep their talk handler and their USE/LOOK become TODOs (7 creatures). Scenario `click_use_creature` clicks mirrors (object 2002) in D1RG0D and expects the USE dialog G006096C. See [Click interaction model](/decisions/click-interaction-model.md).
