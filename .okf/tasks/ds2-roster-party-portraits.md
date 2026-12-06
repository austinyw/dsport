---
type: task
title: 'DS2 pregens: regroup the parties and set the portraits DS2 shows'
description: 'Apply the DOSBox answer of ds2-roster-dosbox-check to gemrb/pregens/parties_ds2.txt: the party (or parties) DS2 offers and each member''s own D2Pnnn portrait.'
status: draft
task_state: done
priority: 6
size: S
depends_on: [/tasks/ds2-roster-dosbox-check.md]
touches: [gemrb/pregens/parties_ds2.txt, tests/scenarios/ds2_new_game.json]
tags: [ds2]
verify: [ds2_new_game]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-03T00:00:00Z
---

# DS2 pregens: regroup the parties and set the portraits DS2 shows

**Opened (agent, 2026-12-03):** follow-up of [ds2-roster-fidelity](/tasks/ds2-roster-fidelity.md); waits for [ds2-roster-dosbox-check](/tasks/ds2-roster-dosbox-check.md).

**Re-claimed (worker, 2026-12-05):** the work was already merged into main in 8eb95e9 with its verify line, but main still said `open`; this branch only sets `done` (docs-only diff, so no suite receipt is needed).

**Result (2026-12-05):** done. `parties_ds2.txt` now holds one party, DS2's default party (Ar'Anda, Terrannus, Thy'rokh, Gerakis in slots 1-4), as DS2 offers no pre-made parties. Comparing the four with the captures found every alignment wrong: the record's +20 is 1-9 in LG LN LE NG TN NE CG CN CE order (as `actors.ds_alignment`), not LG NG CG...; fixed (CN LG TN CG, and every druid is now TN). Classes, levels, abilities, EXP and max HP match. Portraits stay the port's picks: PORT holds only 72x72 dialog faces and DS2 shows PCs only as figures (the party figures the port already uses, and an inventory full-figure picture): follow-up [ds2-pc-figure-portraits](/tasks/ds2-pc-figure-portraits.md). PSI, AC, Thy'rokh's 47 HP, weapons and gold: [ds2-default-party-start-state](/tasks/ds2-default-party-start-state.md). `ds2_new_game` checks the four's names, order, alignments, levels, EXP, max HP, powers, Ar'Anda's spellbook and Gerakis's saves; `--prove` fails on main and passes here.

## From the DOSBox check (user, 2026-12-03)
Create party starts empty; an empty party at game start gets DS2's default characters. So: an empty created party means the default party, not a choice of three. Find which roster entries are that default party (the DS2 EXE or CHARSAVE.GFF order; if it cannot be read, ask the user for a screenshot of the default party in game: a `needs-user` step) and their portraits.

## From the DS2 captures (user, 2026-12-04)
The default party is **Ar'anda, Terrannus, Thy'rokh, Gerakis**, in that order (party slots 1-4): `ref/captures/ds2-gog-2026-12-04/dsun_007`-`015`, with every sheet value (classes, levels, abilities, EXP, HP, PSI, AC, weapons) in [DS2 screen captures](/reference/ds2-captures.md) "Default party". The party list shows a small standing figure per PC, not a face portrait; the inventory shows a full-figure picture. Match those to the `PORT` resources; no further screenshot is needed.

## Do
- Compare the four default members' values in `parties_ds2.txt` with the captures' table and fix or file every difference.
- Group `parties_ds2.txt` as DS2's new game does (one default party, or keep three parties if DS2 lets the player pick from the ten; say so in the file header).
- Set each member's `portrait` to the `D2Pnnn` the user's screenshots show (the portraits are built by `tools/portraits.py` from RESOURCE.GFF `PORT`).
- Update `ds2_new_game`'s Player1-4 checks.

## Done when
`parties_ds2.txt` lists portraits and grouping as "from DS2" and `ds2_new_game` passes.

## Verifier

### Verifier fail 1 (2026-12-05)

Reasons: the verifier passed it, but session.py finish refused: 2: accepted failures (they fail in main's baseline too): ds2_journal_end ds2-roster-party-portraits: merge refused (nothing merged), the suite gate (finish-suite-gate): ds1: no suite receipt (D:\Downloads\gemrb\dsport\.claude\worktrees\ds2-roster-party-portraits\build\receipt-ds1.json): run `& "D:\Downloads\gemrb\dsport\.venv\Scripts\python.exe" tools/harness.py --all` in the worktree (after its build), commit, then finish again task ds2-roster-party-portraits has no `verify: [scenario, ...]` (the scenarios that prove it) and no `verify_none: <reason>` line: add one to its task file and commit

- check-done-when: pass - `harness.py ds2_new_game` gave "PASS expects 4/4, 13s" with exit 0 and all three `py` asserts ran with no error, and the `parties_ds2.txt` header says its single default party (Ar'Anda, Terrannus, Thy'rokh, Gerakis) comes from DS2 (DOSBox check and captures) and that portraits stay the port's picks because DS2 shows PCs only as figures, which `tools/portraits.py` backs up (all 178 DS2 PORT chunks are 72x72 faces).
- check-scenarios: pass - `ds2_new_game` starts with no area or party, so the game's own new-game path builds the party, and its asserts check names, CN/LG/TN/CG alignments, levels, EXP, max HP and spells that come from `parties_ds2.txt` (and match the captures' "Default party" table), none of them values the scenario set itself.
- check-loosened: pass - `git diff main...HEAD -- tests/` shows the slot checks got wider (names, alignment, level, EXP and HP for all four slots instead of two), the old per-level spell counts became an exact sorted spell list, and no wait, timeout or expect was removed.
- check-todo-delta: n/a - the branch changes no translator (`tools/ds1_*`/`ds2_*`) or script patches, only `pregens` data, one scenario and `.okf` docs.
- check-followups: pass - `ds2-pc-figure-portraits` (find DS2's figure art and let the user decide whether PCs use it) and `ds2-default-party-start-state` (PSI, AC, Thy'rokh's 47 HP, weapons, gold) are new scope outside this task's "Done when", which covers only grouping, portraits as DS2 shows them, and the scenario passing.
