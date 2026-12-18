---
type: task
title: 'Night encounters: creatures and NPCs that appear only at night'
description: 'Propose, per outdoor area of every game, which creatures emerge at night (and which NPCs move or leave), using GemRB actor schedules; the user approves the list before it is built.'
status: draft
task_state: open
priority: 7
size: M
depends_on: [/tasks/day-night-cycle.md]
touches: [.okf/gameplay/night-encounters.md]
tags: [area, day-night, design]
reads: [.okf/reference/2e-dark-sun/monsters.md]
verify_none: Design proposal; the build is a follow-up task after the user approves.
---

# Night encounters: creatures and NPCs that appear only at night

**Opened (user, 2026-12-18):** with day/night in every game ([day-night-cycle](/tasks/day-night-cycle.md)), the desert should change at night, "maybe even with different enemies emerging". All games: DS1, DS2 and games 3-8.

## Engine facts
- **Schedules:** each actor placed in an ARE has a 24-bit schedule (one bit per hour). Outside its hours the actor is hidden and inactive (`Actor::Schedule`, used in `core/Map.cpp`). Two copies with opposite schedules = an NPC in a different place at night, or a creature present only at night, with no script.
- **Scripts:** `TimeOfDay(DAY|NIGHT|DUSK|DAWN)` and the hour triggers work in any script (`core/GameScript/Triggers.cpp`), e.g. a night-only spawn or an NPC walking home at dusk.
- Check how a scheduled-out hostile behaves mid-fight when the hour turns (does it vanish in front of the party?), and how the port's actor placement (`ab.add_to_area`) writes the schedule today (probably all 24 hours).

## Do
Write `.okf/gameplay/night-encounters.md`: for each outdoor area (from day-night-cycle's list) of DS1 and DS2, a short proposal of night creatures (from the 2e Dark Sun monsters, [monsters](/reference/2e-dark-sun/monsters.md), fitting the area's level and terrain), day creatures that leave at night, and town NPCs that move or go home; plus the rule for games 3-8. Keep the originals' scripted fights and quest actors unchanged. Then set `task_state: needs-user` with the list as the question; the build becomes a follow-up task after approval.

## Done when
The proposal is in the concept and the task is `needs-user` for the user's approval.
