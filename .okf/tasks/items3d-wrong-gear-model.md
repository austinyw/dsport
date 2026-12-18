---
type: task
title: 'Art 3D: items rendered with the wrong gear model (gloves as maces, picks as swords)'
description: 'Some DS1 items take a gear render that is a different kind of object: two gloves show a mace, picks and an axe show a shortsword, a hook and a rod show a mace.'
status: draft
task_state: done
verify: [items3d_wrong_gear, items3d_icons, ds2_items3d_icons, weapon_break]
parent: items3d-icon-variety
priority: 6
size: S
depends_on: [/tasks/items3d-icons.md]
touches: [tools/items.py, art/items3d/]
tags: [art, items, blender]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-12T00:00:00Z
---

# Art 3D: items rendered with the wrong gear model

**Why:** the survey for [items3d-icon-variety](/tasks/items3d-icon-variety.md) (sheet `work/review/items3d-icon-variety/ds_vs_render.png`, main checkout) found DS1 ITMs whose render is a different object from what DS draws. `items.item_type` picks the type by name fragment (`WEAPON_NAMES`), else MACE for blunt, else SMSWORD, and `gear_look` then takes that type's gear model:
- DI30020 Chameleon Gloves, DI30021 Quicksilver Glove: DS draws gloves, render is a steel mace.
- DI01381 / DI01382 "pick": DS draws a pick, render is a shortsword.
- DI01607 +1 Soulcrusher: DS draws an axe (the same sprite as +3 Great Axe), render is a shortsword.
- DI30039 Wyvern Hook (a crossed hook) and DI30102 Striker (a short rod): render is a mace.
- DI01210 / DI13000 Broken Weapon: render is a whole steel mace.
The in-game type (and so the proficiency and the figure's overlay) may be wrong for some of these too.

## Do
- For each item, check what DS says it is (base type, IT1R damage bits, anim code) and fix `item_type` where it is wrong.
- Items with no fitting model (gloves, broken weapon, hook) keep their DS sprite (`DIB`) instead of a render; a pick or hook model is a choice for the user.

## Done when
None of the listed items shows a render of a different object, a scenario checks the icons of the gloves and Soulcrusher, and the gate passes.

## Result (2026-12-17)
- Soulcrusher (the Axe's base row 22) is an axe with the axe render. Both gloves are hand to hand (FIST 28: always proficient, no overlay) with their DS icon. The picks are axes (proficiency and stand-in overlay) with their DS icon.
- Wyvern Hook (DS's Mace row 20) and Striker (the Club row 18) were typed right: DS icon now, the mace overlay stays as a stand-in in hand. Broken Weapon: DS icon, no overlay.
- The name rules also fix DS2's Pick, Gloves and Broken Weapon. The other weapons' types and looks are unchanged in both games (survey diff).
- Proof: `items3d_wrong_gear` (fails on main's game, passes here), DS2 step in `ds2_items3d_icons`.
- Follow-ups (proposed): [items3d-missing-gear-models](/tasks/items3d-missing-gear-models.md), [items-type-by-base-row](/tasks/items-type-by-base-row.md), [session-low-disk-check](/tasks/session-low-disk-check.md) (D: filled up during the DS2 build).

## Finish

### Finish refusal 1 (2026-12-17)

Reason: REFUSED prove-missing items3d_wrong_gear items3d-wrong-gear-model: merge refused (nothing merged), the suite gate (finish-suite-gate): new scenario items3d_wrong_gear: its prove entry of 2026-12-17 03:46:01 does not say which build and test driver it ran (written by an older harness.py): run `tools/harness.py --prove items3d_wrong_gear` in the worktree (after its build), or, for a scenario of behaviour that already worked, add `"covers_existing": "<reason>"` to it

Fixed (2026-12-17): main merged, DS1 rebuilt, the scenario declares its `base_fails` (icons and types on main's game) and `--prove items3d_wrong_gear` is OK with the current harness.
