---
type: task
title: 'DS1 party creation (pregens)'
description: 'Replace the demo protagonist with a DS1 party of pre-generated characters (five parties of four, each a different mix of DS races, classes and builds).'
status: draft
task_state: done
priority: 2
size: M
depends_on: [/tasks/ds-rule-tables.md, /tasks/ds-proficiencies-skills.md, /tasks/ds-portraits.md]
touches: [gemrb/GUIScripts/darksun/, gemrb/pregens/, tools/pregens.py, tools/build_game.py, tests/scenarios/]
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
Result (2026-11-28): `gemrb/pregens/parties.txt` holds five parties of four (all eight races, singles, multis up to F/M/T, a human fighter-to-thief dual, two gladiators, three psionicists; DS1 and DS2 portraits; original names). Stage B `tools/pregens.py` checks them against the rule tables and writes DSPGpm.CRE, stub psionic SPLs, dsparty/dspregen.2da; the darksun `Start.py` picker (New game -> Next party / Begin) and `SetupGame.py` start the game in the arena pen with that party. Scenarios `pregen_party` (party 3: races, classes, dual, levels, portraits, psionics, skills, stars) and `pregen_gladiator` (party 1: kit abilities, the picker window) pass. Harness scenarios keep the demo protagonist unless they set `start.party` ([follow-up](/tasks/scenarios-on-pregens.md)). Details: [Character rules](/gameplay/character-rules.md).

A new game starts with a DS party ([idea](/ideas/four-character-party.md)) built from pre-generated characters. User answers (2026-11-26, see [Port decisions](/decisions/port-decisions.md)):
1. Pre-generated parties first: five parties of four characters (clarified 2026-11-26). Mix and match across them: races, stat spreads, single/multi/dual-class combos, equipment. A full chargen comes later ([DS chargen screens](/tasks/ds-chargen-ui.md)).
2. Rules: DS1 options built the BG2 way ([DS rule tables](/tasks/ds-rule-tables.md)).
3. Psionics: choosable at chargen; the pregens carry a discipline/wild talent even if the effect is stubbed.
4. Skills: thief skills plus weapon proficiencies ([Proficiencies and thief skills](/tasks/ds-proficiencies-skills.md)).
5. Portraits: DS1 and DS2 sets ([Portraits](/tasks/ds-portraits.md)).

## Approach
- Build the pregens as plaintext sources compiled to CRE (plaintext pipeline), using the rule tables, legal proficiency/thief skill spreads and DS portraits.
- New game: the player picks one of the five parties from a simple list (demo widgets).
- Equipment comes from converted DS items, so loadouts may start as placeholders until items convert ([Creature equipment](/tasks/creature-equipment.md)).
- Start the new game in the arena pen with that party.
- Proficiency stars: give each pregen its class's starting stars (profs.2da FIRST_LEVEL, profsmax) as opcode-233 effects, fighters may specialise; built monsters get 1 star per carried weapon ([cre-proficiencies](/tasks/cre-proficiencies.md)).

## Done when
New game → pick one of five parties → the arena pen; a scenario checks the party's races, classes and portraits.

## Depends on
- [DS rule tables](/tasks/ds-rule-tables.md), [Proficiencies and thief skills](/tasks/ds-proficiencies-skills.md), [Portraits](/tasks/ds-portraits.md).
