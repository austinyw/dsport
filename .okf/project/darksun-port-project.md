---
type: architecture
title: "Dark Sun port to GemRB"
description: "The effort to run Dark Sun: Shattered Lands (DS1, then DS2) on the GemRB engine as a custom 'darksun' game type."
status: draft
tags: [project, scope, gemrb]
generated:
  by: okf-backfill/0.12.0
  at: 2026-11-24T08:00:00Z
sources:
  - id: session-a8a6b7a9-76f6-4076-859e-9e21fd04e81d.jsonl-6
    resource: session:a8a6b7a9-76f6-4076-859e-9e21fd04e81d.jsonl:6
    last_modified: 2026-11-23T09:12:07Z
  - id: session-a8a6b7a9-76f6-4076-859e-9e21fd04e81d.jsonl-221
    resource: session:a8a6b7a9-76f6-4076-859e-9e21fd04e81d.jsonl:221
    last_modified: 2026-11-23T09:18:30Z
  - id: session-a49ba506-41a4-45b6-9d9e-f1db036620a7.jsonl-10
    resource: session:a49ba506-41a4-45b6-9d9e-f1db036620a7.jsonl:10
    last_modified: 2026-11-23T18:33:15Z
  - id: git-36a672af2973a26915368f1971f0ea82423d4fef
    resource: git:36a672af2973a26915368f1971f0ea82423d4fef
    last_modified: 2026-11-23T18:35:45Z
  - id: session-24741933-6db6-4803-9c9f-581007d2c142.jsonl-2335
    resource: session:24741933-6db6-4803-9c9f-581007d2c142.jsonl:2335
    last_modified: 2026-11-24T03:02:13Z
  - id: session-24741933-6db6-4803-9c9f-581007d2c142.jsonl-3032
    resource: session:24741933-6db6-4803-9c9f-581007d2c142.jsonl:3032
    last_modified: 2026-11-24T03:27:30Z
  - id: session-24741933-6db6-4803-9c9f-581007d2c142.jsonl-4933
    resource: session:24741933-6db6-4803-9c9f-581007d2c142.jsonl:4933
    last_modified: 2026-11-24T05:28:40Z
---

# Dark Sun port to GemRB

Dark Sun 1 and 2 ran on a custom SSI engine that is not compatible with GemRB, so the port re-expresses their data and scripts as GemRB game files. The work is a local repo (`dsport/`) whose plan lives in `PLAN.md` (see [Project planning docs](/project/project-planning-docs.md)).

## Scope and decisions

- DS1 first, DS2 later. New models and new backgrounds are deferred.
- Combat stays real time with pause, and magic is faked with spells and variables for now ([Combat model](/decisions/combat-model.md)).
- Game scripts and dialogs are translated into GemRB native BCS and DLG ([GPL script translation](/translation/gpl-script-translation.md)), built from plaintext sources ([Plaintext sources pipeline](/pipeline/plaintext-sources-pipeline.md)).
- The game loads through its own GameType ([GemRB custom GameType](/engine/gemrb-custom-gametype.md)).
- Interaction follows the BG2-style click ([Click interaction model](/decisions/click-interaction-model.md)).
- The user's answer 3 in the first decision round was a bare "yes" not tied to a stated question: [UNCLEAR].

## Status (end of session 5, 2026-11-24)

Done: object triggers, script-started dialogs, party position checks (object rectangles), BG2-style clicks for objects and creatures, allegiance/hunt/goxy mapping. Next: items, converted to ITM ([Item conversion](/conversion/item-conversion.md)).

## Working mode

The user has asked the assistant to keep working without stopping until a decision is needed from them, and to commit after each working step.
