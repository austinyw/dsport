---
type: task
title: 'Upstream: HaveAnySpells() is always false'
description: 'GemRB HaveAnySpells calls Spellbook::HaveSpell("", 0), which compares every memorised spell with an empty resref, so the trigger never fires; check and file upstream.'
status: draft
task_state: open
priority: 3
size: S
depends_on: []
touches: []
tags: [upstream, gemrb, scripting, claude-only]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-03T00:00:00Z
---

# Upstream: HaveAnySpells() is always false

## Goal
Confirm and report (or fix upstream) GemRB's `HaveAnySpells()` trigger, which never matches.

## Context
- Found in creature-spell-weights (2026-12-03): DSCOMBAT's round roll block gated on `HaveAnySpells()` never fired for Celgor, who has 15 memorised spells. GemRB `Triggers.cpp` `HaveAnySpells` returns `actor->spellbook.HaveSpell("", 0)`, and `Spellbook::HaveSpell(const ResRef&, flags)` `continue`s on every memorised spell whose resref differs from the given one, so an empty resref never matches. DSCOMBAT uses `ForceMarkedSpell(1)` + `OR(n) HaveSpellRES(...)` instead (`tools/dscombat.py`).
- Original IE: true if the creature has any memorised spell left (BG2 trigger 0x4032).
- Related: [upstream-havespellres-marked](/tasks/upstream-havespellres-marked.md) (HaveSpellRES needs a marked spell). Upstream workflow: [GemRB upstream MRs](/reference/gemrb-upstream-mrs.md).

## Done when
A one-line fix (treat an empty resref as "any") with a GemRB test or a minimal reproduction, ready for an upstream issue + PR (split into a needs-user `-submit` task as usual).

## Findings (2026-12-05)
- Cause: eaeba62f2 (2021, "Spellbook: HaveSpell should take a ResRef") dropped the `resref[0] &&` check from `Spellbook::HaveSpell(const ResRef&, flags)`, so `HaveSpell("", 0)` never matches. Same in 0.9.5.
- Fix in the trigger, not in HaveSpell: FXOpcodes calls `HaveSpell(fx->Resource, HS_DEPLETE)` (forget spell, case 1 loops), and an empty resref matching "any" would deplete arbitrary spells. `HaveAnySpells` now returns 1 if `GetMemorizedSpellsCount(type, true)` is non-zero for any book type; the stale comment on HaveSpell is removed. Commit 456b4bf40 on `pr-haveanyspells` (`D:\Downloads\gemrb\gemrb-wt\pr-haveanyspells`, from upstream/master 722720dd5), signed; lint and clang-format clean; unit tests 280 pass, 2 known VFS failures.
- Demo test (Player1 given DSSP019 as innate + override script: `HaveAnySpells()` -> DayNight, `!HaveAnySpells()` -> Wait; throwaway `build/has_test.py`, a copy of `tools/gemrb_havespellres_test.py`, not committed): unfixed (`pr-ctest-multiconfig-install`) Wait 178x, DayNight never; fixed: DayNight 11x, Wait never; fixed without the spell: Wait only.
- Texts: `D:\Downloads\gemrb\pr-text\issue-haveanyspells.md`, `pr-haveanyspells.md`; submit task [upstream-haveanyspells-submit](/tasks/upstream-haveanyspells-submit.md).
- `/code-review medium` (2026-12-05): 1 important, 2 nits, no code change. (1) innate/song/shape books now count: that is what the pre-eaeba62f2 `HaveSpell("")` loop did (all `NUM_BOOK_TYPES`), so it restores GemRB's old behaviour; said so in the PR text (original IE behaviour for innates unknown). (2) a `Spellbook::HaveAnySpell()` helper and (3) an empty-resref guard in HaveSpell: scope creep, left out.

Reopened (user, 2026-12-05): not pushed until the bug and the fix are verified for real, per "Everything verified for real" in [GemRB upstream MR conventions](/reference/gemrb-upstream-mrs.md). Check the evidence above against it: reproduce on a stock setup through the shipped code path with the real trigger, show the fix on that same path (before and after), record both here, rebase onto current upstream/master and rerun `tools/upstream_check.py lint`. If it cannot be verified, set `needs-user` asking for what is missing, or close it.
