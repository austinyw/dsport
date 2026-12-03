---
type: task
title: 'DS2 build: the DS2 level cap in the DS2 rule tables'
description: 'build_ds2.extract writes the rule tables from DS2''s DSUN.EXE and RESOURCE.GFF DATA 1001, which give the same tables as DS1, so xpcap.2da keeps DS1''s level 9 (rules.LEVEL_CAP). DS2 caps at 15: find the cap in the DS2 EXE and write it for the DS2 game.'
status: draft
task_state: done
priority: 6
size: S
depends_on: [/tasks/ds2-ui-art-rules.md]
touches: [tools/rules.py, tools/build_ds2.py]
tags: [ds2, rules]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-03T00:00:00Z
---

# DS2 build: the DS2 level cap in the DS2 rule tables

**Result (2026-12-03):** DS2's cap compare is exe file 0x959a5 (`cmp level, 0Fh; jb`); `rules.level_cap(exe)` gives 9 (DS1) or 15 (DS2) and `rules.tables` sizes XPLEVEL/XPCAP/WSPATCK/CLABGLAD by it. DS1 dry-run output is byte-identical; DS2 xpcap.2da now holds the level-15 thresholds (fighter 1750000). Other DS2 rule differences (spell levels, psionics) not checked here. Recorded in [Character rules](/gameplay/character-rules.md).

**Opened (agent, 2026-12-03):** split from [ds2-ui-art-rules](/tasks/ds2-ui-art-rules.md).

## Context
- `rules.write(ovr, strref, DS2_DATA/DSUN.EXE)` reads the race x class grid from DS2's RESOURCE.GFF DATA 1001 and the STR tables at DS1's offsets + 0x4710 (`rules.DS2_STR_SHIFT`); the 55 tables equal DS1's byte for byte ([Character rules](/gameplay/character-rules.md)).
- `rules.LEVEL_CAP = 9` is DS1's cap (exe 0x87be6, user decision 2026-11-26); DS2's is 15 (the XP rows already keep 20 levels). A DS1 party imported into DS2 keeps its levels.
- Other DS2 rule differences (spell levels, psionics) are not checked yet: list any found here.

## Do
- Find the cap compare in the DS2 EXE (near DS1's 0x87be6 pattern), let `rules.write` take the cap per game, and write xpcap.2da (and whatever else reads LEVEL_CAP) with 15 for DS2.

## Done when
The DS2 build's xpcap.2da caps at DS2's level, the DS1 build's tables are unchanged, and the cap's source is in the rules concept.
