---
type: decision
title: "Click interaction model"
description: "BG2-style click: talk, else USE, else LOOK; use-item-on via item then target; no new UI modes."
status: draft
tags: [interaction, click, decision]
generated:
  by: okf-backfill/0.12.0
  at: 2026-11-24T08:00:00Z
sources:
  - id: git-b2d90a8571082e81dd9874820cad78d59b14f9af
    resource: git:b2d90a8571082e81dd9874820cad78d59b14f9af
    last_modified: 2026-11-24T04:08:20Z
  - id: git-6afee7b2250c8266b2fab070780236fca2cd3374
    resource: git:6afee7b2250c8266b2fab070780236fca2cd3374
    last_modified: 2026-11-24T04:49:03Z
  - id: session-24741933-6db6-4803-9c9f-581007d2c142.jsonl-4933
    resource: session:24741933-6db6-4803-9c9f-581007d2c142.jsonl:4933
    last_modified: 2026-11-24T05:28:40Z
  - id: session-24741933-6db6-4803-9c9f-581007d2c142.jsonl-4954
    resource: session:24741933-6db6-4803-9c9f-581007d2c142.jsonl:4954
    last_modified: 2026-11-24T05:28:49Z
---

# Click interaction model

GemRB has a single click while DS had separate USE and LOOK commands. The user chose the "BG2-style click":

- Creature click order: talk handler, else USE, else LOOK. Creatures with USE/LOOK and no talk handler get those handlers as their dialog ([Creature dialogue](/gameplay/creature-dialogue.md)); the 7 creatures with a talk handler keep it.
- Non-actor objects: ARE info point; USE if set, else LOOK ([Object triggers](/translation/object-triggers.md)).
- Use-item-on: pick the item, then click the target; USEWITH handlers are meant to become item-gated dialogue replies ([Dialog translation](/translation/dialog-translation.md)).
- No new UI modes.

Verified by scenarios `click_look` and `click_use_creature` ([Play-test harness](/testing/play-test-harness.md)). Hit testing uses the feet circle ([GemRB script execution](/engine/gemrb-script-execution.md)).
