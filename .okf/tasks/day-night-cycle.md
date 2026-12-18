---
type: task
title: 'Day/night: outdoor areas darken on the GemRB clock, rest rules unchanged'
description: 'Mark the outdoor areas of every game (DS1, DS2, games 3-8) outdoor + day/night so GemRB tints them at dusk and night. The outdoor bit opens the Rest button in GemRB, so the port must refuse it itself: resting stays where it is today (fire rings, inns).'
status: draft
task_state: open
priority: 5
size: M
depends_on: []
touches: [tools/build_game.py, tools/build_ds2.py, tools/ie/formats.py, gemrb/GUIScripts/darksun/DSMenuButtons.py, .okf/decisions/ds-vs-gemrb.md, tests/scenarios]
tags: [area, day-night, rest, ds2]
reads: [.okf/tasks/rest-fire-rings-healing.md]
verify_none: Filed before the work; the worker names its scenarios in verify.
---

# Day/night: outdoor areas darken on the GemRB clock, rest rules unchanged

**Opened (user, 2026-12-18):** the originals are always day; the port should use GemRB's clock and darken at night, **in every game** (DS1, DS2 and games 3-8): "the desert should look different at night". **The party must not be able to rest anywhere** because of it. This changes the originals' look on purpose: record it in [DS way vs GemRB way](/decisions/ds-vs-gemrb.md) as a user decision.

## Engine facts (master; check v0.9.5 the same way)
- **Tint:** `Game::GetGlobalTint` (`core/Game.cpp`) tints the whole map when the area type has `AT_OUTDOOR | AT_DAYNIGHT` (0x1 | 0x2) and not `AT_EXTENDED_NIGHT` (0x40): night 23:00-01:59 = `NightTint (0x80,0x80,0xe0,0x40)` dark blue, dusk/dawn 21:00-22:59 and 02:00-03:59 = `DuskTint (0xe0,0x80,0x80,0x40)` dark red. Fixed in the engine; no night tilesets needed.
- **Today** every port area is `AT_CITY | AT_CAN_REST_INDOORS` (`tools/ie/formats.py:172`) and DS1 clears `AT_CAN_REST_INDOORS` (`tools/build_game.py:207`), so no area is outdoor and nothing is tinted.
- **The outdoor bit opens resting:** `Game::CanPartyRest` (`core/Game.cpp:1846-1849`) lets the Rest button rest in an `AT_OUTDOOR` area unless the game has `AreaVisitedVar` (the port's `gemrb/override/gemrb.ini:74` has `AreaVisitedVar = 0`). The port's Rest button (`DSMenuButtons.py`, `GemRB.RestParty(REST_CHECKS, ...)`) relies on that area check, so it would start allowing rests outdoors.
- Other effects of `AT_OUTDOOR` to check: doors become transparent to fog of war (`AREImporter.cpp:845`, `Map.cpp:3046` except `AT_CITY`), spells with `SF_NOT_INDOORS` start working, outdoor reverb profile (`MapReverb.cpp`), red infravision tint on actors at night (`Actor.cpp:8806`).
- Area music: at night `Map::PlayAreaSong` picks the night slot. Point every night slot at the day song (or `-2`) so music does not change, unless a game's music plan says otherwise ([music-combat-segments-games3plus](/tasks/music-combat-segments-games3plus.md) for games 3+).

## Approach (suggested)
1. Classify each DS1 and DS2 region as outdoor (open desert, city streets, oases) or indoor (buildings, dungeons, caves, tunnels). Write the list and how it was decided (region data, art, names) into the concept; ask the user only about real borderline cases (e.g. a walled courtyard).
2. Set `AT_OUTDOOR | AT_DAYNIGHT` on the outdoor ones in both builds, keeping `AT_CITY` where it is today; set the night song slots.
3. Make the Rest button refuse outdoor areas itself (same "You may not rest here" message), so resting stays exactly as now: fire rings (`bafbuild.rest_ring_block`) and inns (`DSStore`). Check no other path (a script `Rest()`, `RestParty()` action) is opened by the bit.
4. Check the side effects above on a few areas (fog through doors, `SF_NOT_INDOORS` spells, reverb) and record what changed.
5. Games 3-8: write the rule (outdoor areas get outdoor + day/night) where their area authoring is planned.

## Done when
DS1 and DS2 scenarios show: an outdoor area at 00:00 has the night tint and the same area at 12:00 has none (`GetGlobalTint`, or the area's `Day/Night: Yes` dump plus a screenshot pixel check); an indoor area has no tint at 00:00; the Rest button in an outdoor area away from a fire ring says "You may not rest here" and does not pass time; a fire-ring rest still works; the area's music does not change at night.
