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

### Verifier fail 2 (2026-12-06)

Reasons: the verifier passed it, but session.py finish refused: rge refused (nothing merged), the suite gate (finish-suite-gate): ds2: the suite receipt of 2026-12-06 07:29:02 is stale (the game, tests or harness changed since): run `& "D:\Downloads\gemrb\dsport\.venv\Scripts\python.exe" tools/harness.py --all --ds2` in the worktree (after its build), commit, then finish again new scenario temple_services: its prove entry of 2026-12-06 06:41:34 is stale (the scenario changed since): run `tools/harness.py --prove temple_services` in the worktree (after its build), or, for a scenario of behaviour that already worked, add `"covers_existing": "<reason>"` to it

- check-done-when: pass - `tools/build_game.py` exited 0 and `harness.py temple_services` gave "scenario temple_services: PASS … end: steps done", showing Linara's reply "[6] Can you tend to our wounds and ills?" chosen, then "hp Torvak 2->9/22 (+7)", with the gold and Neutralize Poison assertions passing.
- check-scenarios: pass - `temple_services.json` now reaches the store with `talk` DS118 and `say` "tend to our wounds", and buys by `press` on the rows (controls 13 and 14) and on Heal (control 1); the only `py` steps set up HP, gold and poison or check the results, though the last step calls `CurePressed()` directly after asserting Heal is disabled.
- check-loosened: pass - `git diff main...HEAD -- tests/` shows only the new file `tests/scenarios/temple_services.json`, so no existing expect, wait or timeout changed.
- check-todo-delta: pass - `todo_summary.py ds1` and `todo_summary.py ds1 --main` both print "1895 untranslated GPL sites", a delta of 0, which matches the 1895 → 1895 now in the task's result line.
- check-followups: pass - `neutralize-poison-ds-poison` (the DS Poison spell's delayed kill is not stopped by Neutralize Poison) and `linara-healing-story-gating` (show the healing reply only in fitting story states) are new scope beyond "a healer sells healing and one cure".

**Question (workers.py):** the verifier sent this task back 2 times. Fix it by hand, rewrite its "Done when", or merge it anyway (`session.py finish --force`, yours alone)?

**Answer (user session, 2026-12-06):** fixed by hand: merged main, rebuilt DS1 and DS2, reran `--prove temple_services` and both suites for fresh receipts. The gate then refused again (branch behind main, DS2 failures not in main's baseline), so a worker merged main again (2026-12-06), rebuilt DS1 (`build_game.py ab`) and DS2: `--prove temple_services` main FAIL ("press failed") / this build PASS, DS1 `--all` 148/148, DS2 `--all --ds2` 25/25 (`ds2_death_give`, `ds2_death_clone_loot` flaky in parallel, passed on rerun).
