---
type: task
title: 'DS2: Haste hits any side in its area (book rule), and the AI never casts it'
description: 'DS2 DSSP030 Haste explodes through DSPA160, an allies-only circle; the book (PHB p307) hastes 1 creature/level in the area, any side. Needs a new circle shape (everyone, caster included) and dscombat aiming that does not haste the enemy.'
status: draft
task_state: done
parent: ds2-spell-target-filters
priority: 4
size: S
touches: [tools/spells.py, tools/dscombat.py]
tags: [rules, spells, ds2, ai]
verify: [ds2_haste_any_side, ds2_haste_ai_never, ds2_spell_conditions]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-11T00:00:00Z
---

# DS2: Haste hits any side in its area (book rule)

## Context
[ds2-spell-target-filters](/tasks/ds2-spell-target-filters.md) built Charm Person's person rule and left Haste. DS2's Haste 30 is `DS2_AREA` `('A', 160)`: PRO area flags `PAF_ALLIES` 0xC0, caster included (no `PSF_IGNORE_CENTER`). PHB p307: 1 creature/level in a 40-ft cube, closest to the centre first, any side. Slow 37 is already `('B', 160)` (everyone but the caster), which is the book's any side; neither 1/level cap nor closest-first exists in GemRB's area projectiles.

## Why
User decision 2026-12-11 (ds1-spell-target-filters): spells follow the books' target rules.

## Approach
1. `spells.pro`: a new shape (e.g. 'O': everyone, caster included: `0x0c` = 0, area flags 0) and Haste 30 on it.
2. `dscombat.area_reach` / the aim rules treat 'A' as never aimed at an enemy. An any-side buff must be aimed where no enemy of the caster is within reach (the opposite of the burst rule), or the AI hastes the party. Decide that aim rule (user question if the book plus the AI cost is unclear: an AI caster in melee would haste its foes).
3. Update `ds2_spell_conditions` (it checks Haste through DSPA160) and the `selftest`.

## Done when
A DS2 scenario shows Haste hasting a hostile standing in the area, and the AI cast still hastes only its own side in an ordinary fight.

## Work (2026-12-11)
- `spells.DS2_AREA` 30: `('O', 160)`, a new shape: `pro('O', ...)` writes `0x0c` = 0 (caster included) and area flags 0 (everyone in sight). PRO `DSPO160`; the spells selftest checks it. The book's 1 creature/level, closest first, is still not ported.
- Aim rule (decided here, no user question needed: no DS2 creature set holds Haste, `30 in dscombat.order('ds2')` is False, so no live AI casts it): `dscombat.buff_reach` gives an 'O' spell's reach (30 Range units, 480 px); `area_reach` returns None for it as for 'A'. In `baf`, its roll blocks need `!Range(NearestEnemyOf(Myself),30)` and the cast is `SpellRES(...,Myself)`, never at an enemy. Cost: a caster in melee never casts it. The dscombat selftest adds Haste to a copy of the DS2 pick and checks the one cast line is at Myself and both roll blocks carry the gate. The generated DS2 BAF is unchanged.
- Scenario `ds2_haste_any_side` (new): a hostile Draxan near Player1 is hasted by Player1's DSSP030 at Player2, with Player1 and Player2. `ds2_spell_conditions` text names DSPO160 now.
- 2026-12-12: the scenario flaked (2 of 5): the hostile Draxan's own script (set 7 holds Dispel Magic 151) stripped the party's Haste; the scenario now clears its scripts (6 of 6 pass). `--prove`: main FAIL (Draxan not hasted), this build PASS. Pitfall added.

- 2026-12-12, after verifier fail 1: the `buff_reach` aim rule could never fire. Its roll needs `!Range(NearestEnemyOf(Myself),30)`, but the pick only starts on `Detect(NearestEnemyOf(Myself))`, and a creature's sight is `VISUAL_RANGE` 28 Range units (448 px), inside the 480 px circle (Range 30). So every enemy the caster can see stands in its Haste circle, and no aim can haste only its own side. Also, DSUN.EXE's DS2 SpellWeight for Haste is 0 (`ds2_exe_weights()[30]`, read 2026-12-12; the exe AI never casts it). Decided here (exe-faithful, the cost the Approach asked about): the AI never casts an any-side buff. `dscombat.any_side_buff` replaces `buff_reach`, and `castable()` drops 'O' spells even if they get a port weight (the selftest checks this). The DS2 BAF is still byte-identical to main (`dscombat.py --check`).
- Scenarios: `ds2_haste_any_side` now casts through the player path (Player1 memorises DSSP030; `GemRB.SpellCast`, the action bar's call; a click on the hostile Draxan). New `ds2_haste_ai_never`: a hostile Draxan whose set-7 DSCOMBAT is running, with a ready Haste in its book, rolls its set spells over three rounds but never casts Haste, and nobody gets hasted (`covers_existing`: main never cast it either).
- Done when, AI half: "hastes only its own side" is now met as "never casts Haste" (see above). A real any-side aim rule (for example, cast at an ally far from every enemy) is proposed as `ds2-ai-any-side-buff-aim`.

## Result
Done 2026-12-12: DS2 Haste uses the any-side circle DSPO160 (caster included); the AI never casts an any-side buff (DSUN.EXE weight 0, and its circle is wider than a creature's sight). Scenario `ds2_haste_any_side` (player cast) is proven; `ds2_haste_ai_never` (real DSCOMBAT) and `ds2_spell_conditions` pass.

## Finish

### Finish refusal 1 (2026-12-12)

Reason: REFUSED conflict .okf/project/pitfalls.md ds2-haste-any-side: merge conflict in .okf/project/pitfalls.md: aborted. In the worktree run `git merge main`, resolve, retest, commit, then finish again. Auto-merging .okf/project/pitfalls.md CONFLICT (content): Merge conflict in .okf/project/pitfalls.md Automatic merge failed; fix conflicts and then commit the result.

Resolved 2026-12-12: merged main, kept both pitfall entries (doc-only conflict), re-gated with `session.py gate ds2-haste-any-side --build`.

## Verifier

### Verifier fail 1 (2026-12-12)

Reasons: The "Done when" line asks to show that "the AI cast still hastes only its own side in an ordinary fight", and nothing has run that. The only evidence is a selftest that temporarily adds Haste to the DS2 spell order and reads the generated BAF text; no game ever runs that script. Add a DS2 scenario in the style of `creature_spell_pick` / `creature_spell_area_aim`: give a creature a spell set that holds Haste, using its real generated combat script, and show two things in a running fight. First, it casts Haste on itself with no enemy in reach, so only its own side gets hasted and the party does not. Second, it does not cast Haste while an enemy is within 30 Range units. Also change `ds2_haste_any_side` so the cast goes through a player or game path instead of the raw `do` of `ForceSpellRES` (for example, that creature's own script casting next to a party member standing in the circle). Then run `--prove` again for the new or changed scenarios.

- check-done-when: fail - `harness.py --all --ds2 ds2_haste_any_side ds2_spell_conditions` printed "2/2 passed in 25s" and both selftests printed ok, so the hostile Draxan does get hasted, but the AI half is only a `dscombat --selftest` check of generated BAF text (no DS2 creature holds Haste), not a run of an AI cast in a fight.
- check-scenarios: fail - `ds2_haste_any_side` casts with a raw `{"do": "ForceSpellRES(\"DSSP030\",Player2)", "who": 1}` instead of a player's spellbook cast or a creature script firing, and no scenario covers the new AI aim rule (`buff_reach`, the `!Range(NearestEnemyOf(Myself),30)` gate, `SpellRES(...,Myself)`).
- check-loosened: pass - `git diff main...HEAD --word-diff -- tests/scenarios/ds2_spell_conditions.json` shows only text changes (allies-only→any-side, DSPA160→DSPO160, labels); no expect, wait or timeout was loosened or removed.
- check-todo-delta: n/a - the branch changes `tools/spells.py` and `tools/dscombat.py` (the spell and AI generators), not `tools/ds1_*` / `tools/ds2_*` translation or script patches.
- check-followups: pass - `git diff main...HEAD --name-status -- .okf/tasks` lists only `M .okf/tasks/ds2-haste-any-side.md`, so the branch files no new tasks.
