---
type: task
title: 'Temples: healing and other cleric spells for money (BG2 temple screen)'
description: 'A temple screen where the party pays for healing, cure disease and other cleric spells.'
status: draft
task_state: done
priority: 5
size: M
depends_on: [/tasks/store-service-screens.md]
touches: [gemrb/GUIScripts/darksun/DSStore.py, tools/ie/formats.py, tools/plain/storesrc.py, tools/spells.py, tools/translate/stores.py, tests/scenarios/temple_services.json]
verify: [temple_services]
tags: [shops, ui, spells]
generated:
  by: claude-code/claude-fable-5-2
  at: 2026-12-02T08:00:00Z
---

# Temples: healing and other cleric spells for money (BG2 temple screen)

## Goal
At a temple (or healer) the party buys healing, cure disease and other cleric spells, as in BG2 (`bg2temple.PNG`), in Dark Sun look.

**Result (2026-12-06):** No DS1 character sells healing and Athas has no temples; the one who heals for others is Linara (oid 118, Gedron D1RG03), "the healer for this village" who "uses my powers to aid the villagers" (@238/@242), so the BG2 temple screen is hers. `translate/stores.HEALERS` gives her a cures-only store ST000118 (`plain/storesrc.py` keys `cures:` and `cures_only:`, `formats.write_sto(cures=...)` writes the STO cure table, flag `STO_CURE`) and adds the reply "Can you tend to our wounds and ills?" to her "What do you say?" menu (82 states of G0680001). It sells five DS1 cleric cures that `tools/spells.py` now builds (DSSP072 Cure Light Wounds 15, DSSP097 Cure Disease 40, DSSP095 Cure Blindness 50, DSSP119 Neutralize Poison 60, DSSP113 Cure Serious Wounds 75; HIT_FX from DSUN.EXE, catalogue descriptions). DSStore's Healing screen lists the cures left (name, price), shows the selected spell's description and the patient (the selected character, named above the panel) right, and Heal pays and casts it (`ApplySpell(pc, res, pc)`). Scenario `temple_services` plays it as a player does (verifier fail 1 fix): `talk` to DS118 (s59 -> s335 "What do you say?"), `say` "tend to our wounds" opens the store; CLW (row selected by default) and `press` Heal for a PC at max-20 HP took 15 gold and healed (2 -> 7 HP); `press` on the Neutralize Poison row (control 13), then Heal, took 60 and cleared `STATE_POISONED`; `press` on the Cure Serious Wounds row with 10 gold leaves Heal disabled and takes nothing. The test helper `HarnessCure` is gone. `todo_summary.py ds1`: 1895 before (`--main`) -> 1895 after, delta 0. Screenshot checked: the long SPIN name "Cure Blindness or Deafness" wrapped over its price, so the SPL is named "Cure Blindness". `harness.py --prove temple_services`: main's game FAIL, this build PASS. DS1 `--all` 138/138. DS2 `--all --ds2` 19/21: `ds2_allegiance` (timeout) and `ds2_death_give` (no done event) failed, also alone; this build's DS2 override is byte-identical to main's (`diff -rq`), main's own game fails `ds2_allegiance` the same way (`--prove ds2_allegiance --ds2`), with 8 other GemRB instances running: the open [ds2-d2rg44-load-hang](/tasks/ds2-d2rg44-load-hang.md). Follow-ups: [neutralize-poison-ds-poison](/tasks/neutralize-poison-ds-poison.md), [linara-healing-story-gating](/tasks/linara-healing-story-gating.md).

## Context
- User instruction (2026-12-02) and the BG2 reference shots in `D:\Downloads\gemrb\dsport\ref\captures\` (main checkout, gitignored): [BG2-style shops](/ideas/bg2-style-shops.md). "These all should be used in the port, and should be useable like BG2 with the visual font of Dark Sun."
- The spells offered must be DS spells the port has as SPL; Dark Sun clerics are elemental, so pick the list from DS1's cleric spells, not BG2's.

## Setting note (user, 2026-12-03)
Dark Sun has no temples, its druids are ornery, and magic is technically outlawed (said for [identify-service-ds1-stores](/tasks/identify-service-ds1-stores.md); it applies here too). Before building a "temple" screen, find who in DS1 could plausibly sell healing (a healer, a herbalist, a templar for a price, a druid only where DS1 shows one willing) and use the BG2 temple screen for them under a fitting name. If no place fits, write why and ask the user.

## Approach
1. Survey DS1 for temples and healers (dialogs that heal for money today) and move them to a store with cures.
2. Temple screen in `DSStore` (spell list, price, description, the character it is cast on).
3. Scenario: buy a healing spell for a wounded PC, HP rise, gold drops.

## Done when
A DS1 temple or healer sells at least healing and one cure, scenarios pass.

## Verifier

### Verifier fail 1 (2026-12-06)

Reasons: Make `temple_services` reach Linara's store the way a player does: `talk` to Linara (oid 118 in D1RG03) and choose "Can you tend to our wounds and ills?" instead of calling `GemRB.EnterStore`. Buy Neutralize Poison by clicking the row and Heal (`press` on the store window) instead of using `GUISTORE.HarnessCure`. Also add the before/after `tools/todo_summary.py ds1` totals (1895 → 1895, delta 0) to the task's result line, as AGENTS.md requires for a change under `tools/translate/`.

- check-done-when: pass - My build (`tools/build_game.py`, exit 0) has `G0680001.DLG` with 82 `StartStore("ST000118",…)` replies, the reply string in dialog.tlk and the cure SPLs in the override; `harness.py temple_services` gave "PASS … end: steps done" with "hp Torvak 2->4/22 (+2)".
- check-scenarios: fail - `temple_services.json` opens the store with a raw `GemRB.EnterStore('ST000118')` instead of a `talk` to Linara (unlike `algernon_identify`), so the new dialog reply is never used, and Neutralize Poison goes through the `GUISTORE.HarnessCure` test helper; only the first Heal is a real `press`.
- check-loosened: pass - `git diff main...HEAD -- tests/` shows only the new file `tests/scenarios/temple_services.json`, so no existing expect, wait or timeout was changed.
- check-todo-delta: fail - The branch changes `tools/translate/stores.py`, but the task's result line has no `todo_summary.py` before/after totals as AGENTS.md line 13 requires; my own run gives 1895 sites on both the branch and main (`--main`), a delta of 0.
- check-followups: pass - `neutralize-poison-ds-poison` (DS Poison's delayed kill not cured by opcode 11) and `linara-healing-story-gating` (gate the reply by story state) are new scope beyond "a healer sells healing and one cure".
