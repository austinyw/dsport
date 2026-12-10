---
type: task
title: 'DS1 default party: PSP maximum 39 52 31 37'
description: 'Once the PSP pool exists, give DS1''s default party the captured PSI maxima (parties.txt party 6 `psp`) and check them in ds1_default_party.'
status: draft
task_state: done
parent: ds1-starting-party-vs-captures
priority: 6
size: S
depends_on: [/tasks/psionics-psp-pool.md]
touches: [tools/pregens.py, gemrb/pregens/parties.txt, tests/scenarios/ds1_default_party.json]
tags: [ds1, psionics]
verify: [ds1_default_party, psionics_psp_pool]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-06T00:00:00Z
---

# DS1 default party: PSP

**Opened (agent, 2026-12-06):** follow-up of [ds1-starting-party-vs-captures](/tasks/ds1-starting-party-vs-captures.md). The captures show PSI 39/39, 52/52, 31/31, 37/37 (Gerakis, K'Ratchek, Cermak, Cilla); party 6 carries them as `psp` (unused). The SEGOBJEX records store 27 52 20 30: DS1 adds a level part to all but K'Ratchek (see [psionics](/gameplay/psionics.md): Gerakis 27 = 7 (CON) + 20 (WIS)). Either take the captured values or derive them with the pool's formula, as [ds2-pregen-psp](/tasks/ds2-pregen-psp.md) does for DS2.

## Done when
`ds1_default_party` checks PSP 39 52 31 37.

## Result (2026-12-10)
- **Captured values, not the formula**: DS1's formula (`DSPsionics.MaxPSP`) gives 39 47 43 43 for Gerakis, K'Ratchek, Cermak, Cilla (printed at creation: Con/Int/Wis 22/13/15, 19/16/19, 19/18/17, 17/18/18; levels psi 0/other 3, psi 2, other 3, other 3); only Gerakis matches the captures. So party 6's `psp` is the maximum: `pregens.compile` writes it to a new dspregen.2da `PSP` column (DS1 only; 0 = none; DS2 is [ds2-pregen-psp](/tasks/ds2-pregen-psp.md)'s, note added there), `SetupGame.CreateParty` calls `DSPsionics.SetMaxPSP`, which keeps it as an offset from the formula (0 +5 -12 -6) so a later rise still adds.
- **Packing changed**: the offset needs room in `IE_XPVALUE`; a value with bit 30 set came back as `0x3B......` (GemRB keeps a stat under 1e9), so the pool now packs `(offset + 128) << 21 | 1 << 20 | max << 10 | current` (under 2^29; PSP up to 1023). A pool without a stored maximum writes offset 0 (bias) — the first try left those bits 0 = -128 and broke `psionics_psp_pool`.
- **Proof**: `ds1_default_party` checks `GetPSP` (39,39) (52,52) (31,31) (37,37): `--prove` main's game FAIL, this build PASS. `psionics_psp_pool` PASS on this build (it failed with the -128 bug, main PASS).
- Docs: psionics.md "Port pool" (storage, stored maximum), character-rules.md pregen bullet. Follow-up: [ds1-psp-max-vs-formula](/tasks/ds1-psp-max-vs-formula.md) (proposed).

## Finish

### Finish refusal 1 (2026-12-10)

Reason: REFUSED conflict .okf/gameplay/character-rules.md REFUSED conflict .okf/tasks/index.md ds1-default-party-psp: merge conflict in .okf/gameplay/character-rules.md, .okf/tasks/index.md: aborted. In the worktree run `git merge main`, resolve, retest, commit, then finish again. Auto-merging .okf/gameplay/character-rules.md CONFLICT (content): Merge conflict in .okf/gameplay/character-rules.md Auto-merging .okf/tasks/index.md CONFLICT (content): Merge conflict in .okf/tasks/index.md Automatic merge failed; fix conflicts and then commit the result.

Merged main after refusal 1 (character-rules.md: kept main's DS2 portrait text and this task's PSP line; board regenerated).

Result: DS1 default party gets PSP maxima 39 52 31 37 via parties.txt `psp` -> dspregen.2da -> DSPsionics.SetMaxPSP; `ds1_default_party` proves it.
