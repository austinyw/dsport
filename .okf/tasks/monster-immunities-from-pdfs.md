---
type: task
title: 'Monster immunities and resistances from the 2e PDFs (backstab, weapons, spells, elements, ...)'
description: 'Read the stat-block pages of the Dark Sun monster books (and the other 2e monster books) for each creature the port has: backstab immunity, "+N weapon to hit", magic resistance, immunities to spells, poison, psionics or elements, regeneration and other special defenses. Write them to a reference concept, mapped to DS1/DS2 creatures, with the GemRB mechanism for each kind.'
status: draft
task_state: done
priority: 4
size: M
depends_on: []
touches: [.okf/reference/2e-dark-sun/monster-defenses.md, .okf/reference/2e-dark-sun/index.md]
tags: [rules, creatures, ds1, ds2, 2e]
verify_none: docs-only reference concept; no game, tool or scenario change
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-07T18:45:00Z
---

# Monster immunities and resistances from the 2e PDFs

**Opened (user, 2026-12-07):** "determine from the pdf texts which monsters are immune to backstab or have other
immunities/resistances, or anything else."

## Goal
One reference concept that says, for each monster the port uses, what the 2e books give it beyond its basic stats:
- backstab immunity, including "no discernible back" or amorphous creatures
- weapon limits: "+1 or better to hit", silver or iron only, blunt or edged only
- magic resistance %
- immunities: sleep, charm, hold, fear, poison, disease, death magic, mind-affecting psionics
- elemental resistance or vulnerability: fire, cold, electricity, acid
- regeneration, invisibility, gaze attacks, level drain, and other "SPECIAL DEFENSES" / "SPECIAL ATTACKS"

Each fact cites a book and PDF page, so a later conversion task applies it without reopening the books.

## Sources
- Per-page text: `work/2e-text/<book>/p####.txt` (main checkout).
- Stat-block page index: [Monster stat-block pages](/reference/2e-dark-sun/monsters.md) (`tools/pdf_index.py
  --monster-list`, task [2e-monsters-reference](/tasks/2e-monsters-reference.md)). The fields to read are
  SPECIAL ATTACKS, SPECIAL DEFENSES and MAGIC RESISTANCE, plus the "Combat:" paragraph that explains them.
- Then the non-Dark-Sun books: Monster Manual II, the 2e archive's Monstrous Manual, and the 4e Creature Catalog
  only as a cross-check, since it is a different edition.

## Do
1. List the port's creatures: the DS1 and DS2 CRE names and kinds in `work/ds1/src/creatures`, `work/ds2/src/...`
   and `names.yaml`. Match each to a 2e monster, and list the ones with no 2e entry.
2. For each matched monster, extract the defenses above with book and page. Keep it to facts, not transcribed
   stat blocks.
3. For each kind of defense, find what GemRB already offers (Prefer GemRB, AGENTS.md). Look it up first
   (`tools/kb.py`, gemrb-facts, the GemRB bundle): CRE resistance stats, magic resistance, effect immunities,
   weapon-enchantment requirements, a backstab protection opcode or flag, if one exists. Note which kinds have
   no mechanism.
4. Compare with what DS1/DS2 actually did, where the original data says (opends decodes, the creature files'
   flags). The port follows DS1/DS2 numbers where they exist and the 2e books where the games are silent
   ([Dark Sun way or GemRB way](/decisions/ds-vs-gemrb.md)).
5. Write `.okf/reference/2e-dark-sun/monster-defenses.md`: a table of creature -> defenses -> source -> GemRB
   mechanism, plus a short list of the defenses with no mechanism.
6. File follow-up tasks to apply the defenses to the CREs, one per mechanism or per game. Leave those out of this
   task: it only gathers.
   The backstab-immunity follow-up has two users (2026-12-08): [thief-stealth-mode](/tasks/thief-stealth-mode.md)
   (no backstab against them) and [combat-flank-backstab](/tasks/combat-flank-backstab.md) (no "busy target" rear
   bonus against a creature with no back). Apply it as one marker both can read (e.g. `0x124 Protection:Backstab`).

## Outcome (2026-12-10)
- [Monster defenses](/reference/2e-dark-sun/monster-defenses.md): DS1 and DS2 tables (creature -> defenses -> book
  page), the GemRB mechanism per defense kind, and the kinds with none.
- Found that DS1 already has the data: the parsed `special_atk` byte is the creature type (combat +0x16) that indexes
  DSUN.EXE's ability masks and resistance rows (decoded in yuan-ti's `dsun-exe-reference.md`, `CreatureRules.cs`);
  DS1 magic resistance is character record +0x29 (12 monsters, listed). `special_def` is 0 on all 269 DS1 records.
- DS2's +0xF special-defense byte groups creatures like the books but is not decoded (follow-up).
- Backstab: no game marks immunity; the 2e rule is PHB p87-88 (humanoid, definable back).
- Follow-ups (proposed): [monster-backstab-immunity](/tasks/monster-backstab-immunity.md),
  [monster-defenses-ds1-tables](/tasks/monster-defenses-ds1-tables.md),
  [ds2-special-defense-decode](/tasks/ds2-special-defense-decode.md),
  [monster-defenses-ds2](/tasks/monster-defenses-ds2.md).

- Verifier fail 1 fixed (2026-12-10): Otyugh added to the DS1 table (archive MM p1773-1775: grab, disease, never
  surprised, MR nil; DS1 type 0, MR 0; backstab no). Re-checked: all 30 classless DS1 records are in the table;
  DS2 records of non-player races read by name, the non-monsters listed as named NPCs.

**Result:** monster-defenses concept covers every DS1/DS2 monster with book pages, GemRB mechanism per kind, and
four proposed follow-ups to apply them.

## Done when
The concept lists every port creature with a 2e match and its defenses (with pages), the unmatched creatures, and
the GemRB mechanism or "none" per defense kind, and the follow-up tasks to apply them are filed.

## Verifier

### Verifier fail 1 (2026-12-10)

Reasons: The concept `.okf/reference/2e-dark-sun/monster-defenses.md` does not list every port creature: the DS1 Otyugh (D1C00178, race 12, special_atk 0, spawned by D1RG2A.baf and DS1203.baf) has a Monstrous Manual entry in the 2e archive (p1773-1775: grab, disease; read its defenses and magic resistance there) but is in neither the DS1 table nor the no-2e-entry list; add it with its DS1 data, book page, backstab judgement and GemRB mechanism (disease and so on), then re-check the remaining DS1/DS2 monster names (not named NPCs) against monsters.json so no other creature is missing.

- check-done-when: fail - The DS1 monster Otyugh (D1C00178, spawned in D1RG2A.baf and DS1203.baf, with a 2e stat block at archive p1773, "Special Attacks: Grab, disease") is in neither the matched table nor the unmatched list; the cited pages I checked (MC2 p69 mastyrial, BS p289 MR 90%) and the fresh dump ("269 0" special_def) match the concept.
- check-scenarios: n/a - `git diff main...HEAD --stat` shows no files under tests/scenarios/.
- check-loosened: n/a - `git diff main...HEAD -- tests/` is empty.
- check-todo-delta: n/a - This is a docs-only research task with no translator or script-patch changes.
- check-followups: pass - The four new tasks (monster-backstab-immunity, monster-defenses-ds1-tables, ds2-special-defense-decode, monster-defenses-ds2) are proposed children that apply or decode defenses, which is outside this task's gather-only "Done when".
