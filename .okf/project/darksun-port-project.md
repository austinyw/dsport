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

Dark Sun 1 and 2 ran on a custom SSI engine that is not compatible with GemRB, so the port re-expresses their data and scripts as GemRB game files. The work is a local repo (`dsport/`, [Repository layout and commands](/reference/repository-layout.md)); its plan is this bundle: decisions in [Port decisions](/decisions/port-decisions.md), open work in [/tasks/](/tasks/index.md) ([Task workflow](/project/task-workflow.md)), the user's ideas in [/ideas/](/ideas/index.md).

## Scope and decisions

- DS1 and DS2 are ported in parallel (user, 2026-12-03; until then DS1 first): DS2 is the more advanced game, and lessons from it feed back into DS1. New models and new backgrounds are deferred.
- Combat stays real time with pause, and magic is faked with spells and variables for now ([Combat model](/decisions/combat-model.md)).
- Game scripts and dialogs are translated into GemRB native BCS and DLG ([GPL script translation](/translation/gpl-script-translation.md)), built from plaintext sources ([Plaintext sources pipeline](/pipeline/plaintext-sources-pipeline.md)).
- The game loads through its own GameType ([GemRB custom GameType](/engine/gemrb-custom-gametype.md)).
- Interaction follows the BG2-style click ([Click interaction model](/decisions/click-interaction-model.md)).
- The full decision list (art 3x upscale, psionics faked with innate SPLs, DS1 first, …) is in [Port decisions](/decisions/port-decisions.md).

## Status (session 6, 2026-11-24)

Phases: 0 (tools) and 1 (playable areas, [Region conversion results](/conversion/region-conversion-results.md)) done; 3 (GPL → DLG/BCS) in progress; Phase 2 leftovers (items, monsters, sound, party) open; 4 (rules/UI), 5 (DS2), 6 (art) later. Done recently: IE doors (2026-11-26), object triggers, script-started dialogs, party position checks (object rectangles), BG2-style clicks for objects and creatures, allegiance/hunt/goxy mapping. Next: items ([Convert DS items to ITM](/tasks/item-itm-conversion.md)); everything open is on the [task board](/tasks/index.md).

## Working mode

The user has asked the assistant to keep working without stopping until a decision is needed from them, and to commit after each working step.
