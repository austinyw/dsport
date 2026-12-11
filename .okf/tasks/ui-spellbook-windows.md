---
type: task
title: 'UI mix: spellbook windows for preservers and priests in DS art'
description: 'The wizard and priest spellbook windows (memorise, cast) restyled to DS art, working for DS classes (preserver, cleric, druid, ranger).'
status: draft
task_state: done
priority: 6
size: M
depends_on: [/tasks/ui-mix-layout-choice.md, /tasks/art-ui-panels.md]
touches: [gemrb/GUIScripts/darksun/DSSpellbook.py, tests/scenarios/ui_spellbook_windows.json]
tags: [ui]
verify: [ui_spellbook_windows]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-05T13:00:00Z
---

# UI mix: spellbook windows for preservers and priests in DS art

**Opened (user, 2026-12-05):** split from the epic [phase-4-rules-ui](/tasks/phase-4-rules-ui.md) when the user asked to break every epic into real tasks; priority set by the agent.

## Goal
The wizard and priest spellbook windows (memorise, cast) restyled to DS art, working for DS classes (preserver, cleric, druid, ranger).

## Context
The in-game UI today is mostly the GemRB demo's placeholder ([Dark Sun way or GemRB way](/decisions/ds-vs-gemrb.md), "Overall UI"); the goal is a mix of the original and BG2 ([UI mix](/ideas/ui-mix.md)). DS1 panel art is in RESOURCE.GFF (WIND/BUTN/BMP; `tools/dialogui.py` and `tools/storeui.py` show how to cut it). Build to the layout chosen in [ui-mix-layout](/tasks/ui-mix-layout.md).

## Do
- Memorise and unmemorise through the real buttons.
- Scenario: a preserver memorises a spell and rests; the spell is then castable.

## Done when
The window or bar works through the real buttons in a scenario, a shot shows the DS look, and all scenarios pass.

## Result (2026-12-10)
- `gemrb/GUIScripts/darksun/DSSpellbook.py` (a `DSUIMix.UI_MODULES` module): one DS stone window (`WIN_SPELLBOOK`, 700x650) with a Preserver and a Priest book, level buttons 1-9, the memorised copies (not-ready copies dimmed, free slots as DS1's empty box ICON 11100), the known spells as DS1 spell icons (`DSI<21000 + SPIN - 1>`), an info box (right click) and Done/Esc. Click a known spell = memorise (ready after a rest, as BG2), click a copy = unmemorise. `Install` registers it as `GUIMG` and `GUIPR`; a portrait click while open switches the PC. Casting stays with the action bar ([ui-action-bar](/tasks/ui-action-bar.md)); opening from a menu button is [ui-menu-buttons](/tasks/ui-menu-buttons.md).
- **Spell slots were missing**: no PC had any (GemRB sets them from GUIScripts; DS chargen and pregens never did), so Cilla could not memorise. `SetupSlots` raises base slots from the `clskills.2da` -> `MXSPL*` tables at EnterGame and on open (Cilla: wizard 2, priest 2 at level 1). Proper chargen/level-up wiring is follow-up [pc-spell-slots-chargen-levelup](/tasks/pc-spell-slots-chargen-levelup.md); DS2 icon check [ds2-spellbook-icons](/tasks/ds2-spellbook-icons.md).
- **Proof**: scenario `ui_spellbook_windows` (party 6): real clicks memorise Grease, unmemorise it, memorise again; after `RestParty` the copy is ready and in `Spellbook.GetUsableMemorizedSpells`; the Priest book switches for Cilla, fighters have none. PASS 5/5; `--prove`: main FAIL, this build PASS. Shots `ui_spellbook_memorise` (DS stone window, dimmed copy, Grease description) and `ui_spellbook_rested` (copy ready).

## Finish

### Finish refusal 1 (2026-12-10)

Reason: REFUSED conflict .okf/ideas/ui-mix.md REFUSED conflict .okf/tasks/index.md ui-spellbook-windows: merge conflict in .okf/ideas/ui-mix.md, .okf/tasks/index.md: aborted. In the worktree run `git merge main`, resolve, retest, commit, then finish again. Auto-merging .okf/ideas/ui-mix.md CONFLICT (content): Merge conflict in .okf/ideas/ui-mix.md Auto-merging .okf/tasks/index.md CONFLICT (content): Merge conflict in .okf/tasks/index.md Automatic merge failed; fix conflicts and then commit the result.

Resolved 2026-12-10: merged main (kept both ui-mix.md entries: map window/record and spellbook; board regenerated), re-gated with `session.py gate ui-spellbook-windows --build`.

### Finish refusal 2 (2026-12-10)

Reason: ui-spellbook-windows: ds2: flaky (passed only on rerun): ds2_exit_d2rg01 REFUSED conflict .okf/ideas/ui-mix.md REFUSED conflict .okf/tasks/index.md ui-spellbook-windows: merge conflict in .okf/ideas/ui-mix.md, .okf/tasks/index.md: aborted. In the worktree run `git merge main`, resolve, retest, commit, then finish again. Auto-merging .okf/ideas/ui-mix.md CONFLICT (content): Merge conflict in .okf/ideas/ui-mix.md Auto-merging .okf/tasks/index.md CONFLICT (content): Merge conflict in .okf/tasks/index.md Automatic merge failed; fix conflicts and then commit the result.

Resolved again 2026-12-10: merged main (ui-mix.md: main's portrait column entry with the DS2 note, plus the spellbook entries), board regenerated, re-gated. The ds2_exit_d2rg01 flake is unrelated to this task (DS1 GUIScripts only).
