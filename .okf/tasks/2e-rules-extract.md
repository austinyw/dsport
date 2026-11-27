---
type: task
title: '2e Dark Sun rules into OKF'
description: 'Read only the indexed pages of the 2e Dark Sun books that answer open rule questions and record the data in OKF concepts (book + page cited), then fix the tables that used stand-in values.'
status: draft
task_state: done
priority: 2
size: M
depends_on: [/tasks/2e-pdf-text-index.md]
touches: [.okf/reference/, .okf/gameplay/character-rules.md, tools/rules.py]
tags: [reference, rules, chargen]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-11-26T20:00:00Z
---

# 2e Dark Sun rules into OKF

## Goal
User request (2026-11-26): pull the rules data the port needs out of the 2e books into OKF nodes, so later tasks read a small concept instead of a book.

Result (2026-11-26): [2e Dark Sun rules](/reference/2e-dark-sun/index.md) (thief skills, races and level limits, gladiator and psionicist rules, cited by page). skillrac gets the mul row (0 -5 0 +5 0, CS Table XX); half-giants and thri-kreen may not be thieves (CS Table V, the exe agrees); skilldex 20-24 from Table XXI instead of +5 per point. Class availability and racial modifiers match the exe (except the known half-giant ones). Psionicist slots and THAC0 match; book psionicist saves differ from SAVEROG (exe kept). Follow-ups: [Gladiator weapon mastery](/tasks/gladiator-weapon-mastery.md), [2e monsters reference](/tasks/2e-monsters-reference.md). 30/30 scenarios pass.

## Questions to answer (in this order; read only the index hits)
1. Thieving-skill racial adjustments for every DS race (mul, half-giant and thri-kreen are 0 stand-ins in `rules.SKILL_RACE`), and whether half-giants/thri-kreen may be thieves at all.
2. Weapon proficiency slots and specialisation for gladiators (Complete Gladiator's Handbook) and psionicists (Will and the Way); DS weapon groups if the books define them.
3. Anything else in [Character rules](/gameplay/character-rules.md) marked unverified or "2e PHB" stand-in: racial level limits, ability ranges, psionicist saves/THAC0, defiler vs preserver.

## Approach
- `grep` `work/2e-text/index.txt`, then read single page files, never whole books. One concept per topic under `/reference/2e-dark-sun/` (e.g. `thief-skills.md`, `proficiencies.md`), each table transcribed compactly with `sources` = book title + page. Note where DS1 (the game, via DSUN.EXE) differs: the exe stays authoritative for what DS1 actually did.
- Then update `tools/rules.py` stand-ins and the notes in character-rules.md; rerun `rule_tables`.
- Split off further topics (monsters from the Monstrous Compendia, spells) as new tasks instead of growing this one.

## Done when
The concepts exist with page citations, `rules.SKILL_RACE` has sourced values for every race (or a cited "may not be a thief"), and all scenarios pass.

## Depends on
- [2e PDFs: text and index](/tasks/2e-pdf-text-index.md)
