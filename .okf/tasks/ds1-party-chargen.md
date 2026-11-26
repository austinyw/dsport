---
type: task
title: 'DS1 party creation (pregens)'
description: 'Replace the demo protagonist with a DS1 party of pre-generated characters (about five, a varied mix of DS races and classes).'
status: draft
task_state: open
priority: 2
size: M
depends_on: [/tasks/ds-rule-tables.md, /tasks/ds-proficiencies-skills.md, /tasks/ds-portraits.md]
touches: [gemrb/GUIScripts/darksun/, gemrb/override/*.cre, tools/]
tags: [chargen, rules]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-11-26T14:00:00Z
sources:
  - id: plan-md
    resource: git:77ea09f:PLAN.md
    title: 'PLAN.md (removed; tasks moved here)'
---

# DS1 party creation (pregens)

## Goal
A new game starts with a DS party ([idea](/ideas/four-character-party.md)) built from pre-generated characters. User answers (2026-11-26, see [Port decisions](/decisions/port-decisions.md)):
1. Pre-generated characters first: about five, a good mix of races and classes. A full chargen comes later ([DS chargen screens](/tasks/ds-chargen-ui.md)).
2. Rules: DS1 options built the BG2 way ([DS rule tables](/tasks/ds-rule-tables.md)).
3. Psionics: choosable at chargen; the pregens carry a discipline/wild talent even if the effect is stubbed.
4. Skills: thief skills plus weapon proficiencies ([Proficiencies and thief skills](/tasks/ds-proficiencies-skills.md)).
5. Portraits: DS1 and DS2 sets ([Portraits](/tasks/ds-portraits.md)).

## Approach
- Build the pregens as plaintext sources compiled to CRE (plaintext pipeline), using the rule tables, legal proficiency/thief skill spreads and DS portraits.
- Open question for later: five pregens with the party limit at four means either the player picks four, or all five join. Default: the player picks up to four from a simple list (demo widgets); ask when the screen exists.
- Start the new game in the arena pen with that party.

## Done when
New game → pregen party → the arena pen; a scenario checks the party's races, classes and portraits.

## Depends on
- [DS rule tables](/tasks/ds-rule-tables.md), [Proficiencies and thief skills](/tasks/ds-proficiencies-skills.md), [Portraits](/tasks/ds-portraits.md).
