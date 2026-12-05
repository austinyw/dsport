---
type: task
title: 'Upstream: HaveAnySpells() is always false'
description: 'GemRB HaveAnySpells calls Spellbook::HaveSpell("", 0), which compares every memorised spell with an empty resref, so the trigger never fires; check and file upstream.'
status: draft
task_state: done
priority: 3
size: S
depends_on: []
touches: [tools/gemrb_haveanyspells_test.py]
verify_none: upstream GemRB engine fix; proven by the demo-game driver tools/gemrb_haveanyspells_test.py, not a dsport scenario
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

## Verified for real (2026-12-05, second pass)
- Rebased `pr-haveanyspells` onto upstream/master `e4bb74900`: signed `9ce907053` (same diff; old `456b4bf40` was never pushed). `upstream_check.py lint`: 0 findings; clang-format 17.0.6 `--dry-run` on the changed lines: clean.
- Stock setup, shipped path: GemRB's own demo game, a real compiled BCS with the real trigger (0x4032 in `trigger.ids`), Player1 = the demo's `protagon.cre` with one memorised level 1 wizard spell in its CRE spell tables (no innate patch, no AddSpecialAbility; this is how any caster creature in the IE games holds spells). The spell reaches the trigger through the normal CRE load. Committed driver: `tools/gemrb_haveanyspells_test.py <install> <name> [--nospell]`.
- Same build dir and install (`gemrb-build\pr-haveanyspells`), 15 s each, DebugMode=24:
  - master `e4bb74900`, with spell: `haveanyspells()` evaluated 22x, `Wait` 168x, `DayNight` never (bug).
  - master, stock CRE: `Wait` 181x, `DayNight` never.
  - fix `9ce907053`, with spell: `DayNight` 12x, `Wait` never.
  - fix, stock CRE: `Wait` 182x, `DayNight` never.
- Unit tests on the rebased build (`Test_gemrb_core` run from its own directory, others via ctest): only the two known `VFSTest.MakeDirectories` / `RemoveDirectoryW` failures. ctest's own run of `Test_gemrb_core` fails with "cannot find the file" (the closed ctest-multiconfig issue, this PC's shell setting), not the change.
- Texts updated: issue steps now use the CRE spell table instead of an innate; PR text has the new counts and base.
- Result: done; the push is [upstream-haveanyspells-submit](/tasks/upstream-haveanyspells-submit.md).

## Verifier

### Verifier fail 1 (2026-12-05)

Reasons: the verifier passed it, but session.py finish refused: \build\receipt-ds1.json): run `& "D:\Downloads\gemrb\dsport\.venv\Scripts\python.exe" tools/harness.py --all` in the worktree (after its build), commit, then finish again ds2: no suite receipt (D:\Downloads\gemrb\dsport\.claude\worktrees\upstream-haveanyspells\build\receipt-ds2.json): run `& "D:\Downloads\gemrb\dsport\.venv\Scripts\python.exe" tools/harness.py --all --ds2` in the worktree (after its build), commit, then finish again task upstream-haveanyspells has no `verify: [scenario, ...]` (the scenarios that prove it) and no `verify_none: <reason>` line: add one to its task file and commit

- check-done-when: pass - I ran `tools/gemrb_haveanyspells_test.py` on the demo game: the unfixed build gave `Wait` 167x and never `DayNight` with the spell; the fixed build gave `DayNight` 12x and never `Wait` with the spell, and `Wait` 181x without it; the fix commit `9ce907053` is signed and based on upstream/master `e4bb74900`, lint reports 0 findings, and the issue/PR texts exist.
- check-scenarios: n/a - the branch adds no file under tests/scenarios/ (`git diff main...HEAD -- tests/` is empty); the reproduction is the committed demo-game driver, which fires the real compiled trigger from an override BCS.
- check-loosened: n/a - `git diff main...HEAD -- tests/` is empty, so no expect, wait or timeout changed.
- check-todo-delta: n/a - this is an upstream GemRB engine fix, not a translator task.
- check-followups: pass - the branch files no new task; it only adds a note to the existing `upstream-haveanyspells-submit.md` and updates the index.

Fixed (2026-12-05): added `verify_none` (upstream engine fix, proven by the demo-game driver). Merged main (its `ds2_death_give` fix postdated this branch's base). Suites on the merged commit: ds1 135/135; ds2 17/18, only `ds2_journal_end`, which fails in main's baseline too. `receipt.check` reports no problems.
- Re-claimed 2026-12-05 after the merge (0ea07a4) left `task_state: open`; nothing left to do, set to done. The push is upstream-haveanyspells-submit.
