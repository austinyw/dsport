---
type: task
title: 'Chargen screens: psionics, portraits (DS1/DS2), name and full party'
description: 'Implement the Psionics picker (wild talent / disciplines), Portrait picker (DS1 and DS2 sets), Name entry, and end-to-end custom-party-of-four scenario.'
status: draft
task_state: open
priority: 3
size: M
depends_on: [/tasks/chargen-abilities-skills.md]
touches: [gemrb/GUIScripts/darksun/DSCharGen.py, gemrb/GUIScripts/darksun/DSCharGenScreens.py, tests/scenarios/custom_party_chargen.json]
tags: [chargen, ui, portraits]
generated:
  by: antigravity/gemini
  at: 2026-11-28T22:05:00Z
---

# Chargen screens: psionics, portraits (DS1/DS2), name and full party

## Goal
Complete Dark Sun character creation with the Psionics picker (wild talent for non-psionicists, 3 powers across disciplines for psionicists), Portrait picker offering both DS1 and DS2 sets, Name input, and an end-to-end scenario building a custom party of four into the arena pen.

## Context
- [DS chargen screens](/tasks/ds-chargen-ui.md)
- [Character rules](/gameplay/character-rules.md)
- [Port decisions](/decisions/port-decisions.md)
- [Chargen screens: abilities, proficiencies and thief skills](/tasks/chargen-abilities-skills.md)

## Approach
- Psionics screen: reads `dspsion.2da`; filterable by discipline (All / Psychokinesis / Psychometabolism / Telepathy). Non-psionicists choose 1 wild talent; psionicists choose 3 powers (taught as stub innate SPLs `DSPS139`..`DSPS172`).
- Portrait & Name screen: reads `pictures.2da` (112 DS1 `D1P*` + 178 DS2 `D2P*`), offers All / DS1 / DS2 set toggle, Prev/Next navigation with Large portrait preview, and an `EditControl` for the character's name.
- End-to-end scenario `custom_party_chargen`: starts from `Start.py` -> Custom party, drives every chargen screen to build a diverse party of 4 (including a Mul Gladiator, a Thri-Kreen Psionicist, a multi-class Thief, and both DS1 and DS2 portraits), starts the game in `D1RG2A`, and asserts every member's race, class, kit, stats, stars, thief skills, psionics, and portraits in-engine. Also closes the umbrella task `ds-chargen-ui`.

## Done when
New game -> custom party of four -> arena pen (`D1RG2A`); scenario `custom_party_chargen` drives all chargen screens and passes with screenshots.

## Depends on
- [Chargen screens: abilities, proficiencies and thief skills](/tasks/chargen-abilities-skills.md).
