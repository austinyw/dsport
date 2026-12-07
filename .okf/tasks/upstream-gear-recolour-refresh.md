---
type: task
title: 'Check why a GUIScript opcode 7 on the gear bytes did not change the BG:EE gear colours'
description: 'In the BG:EE gear colour check, GemRB.ApplyEffect(1, "Color:SetPalette", 13, 0x10..0x36) set the gear bytes to 0x0d (stats confirm) yet the sword, shield and helmet looked the same as before it, with the gear fix applied; find out whether gradient 13 just looks alike or the palette is not rebuilt.'
status: draft
task_state: done
forced: 'session.py finish --force by the user, 2026-12-07: verifier passed twice; only a standalone BG:EE test tool changed (no game input or scenario); the DS2 suite failures are the known D2RG44 hangs and load timeouts'
parent: upstream-gear-palette-shift
priority: 7
size: S
depends_on: []
touches: [tools/gemrb_gear_colour_bgee_test.py]
tags: [upstream, gemrb, sprites, claude-only]
verify_none: investigation of stock GemRB on BG:EE with a standalone tool, no DS1/DS2 game input or scenario changed
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-05T00:00:00Z
---

# Check why a GUIScript opcode 7 on the gear bytes did not change the BG:EE gear colours

## Context
- `tools/gemrb_gear_colour_bgee_test.py <install> <name> [<BG:EE dir> [<gradient>]]` takes shot2 after `ApplyEffect` of opcode 7 on locations 0x10-0x16, 0x20-0x26, 0x30-0x36. With the fix from [upstream-gear-palette-shift](/tasks/upstream-gear-palette-shift.md) the stats read `0d0d0d1b ...`, but shot2 looks like shot1 (steel gear).
- Either gradient 13 resembles the items' gradients, or the part palettes are not rebuilt when the colour stats change after the first draw (a second GemRB bug).

## Done when
A rerun with a gradient far from steel (try several) shows whether the gear colours follow; if they do not, a minimal repro and a proposed upstream task.

## Result (2026-12-06)
- Not the gradient: the palette is never rebuilt after a `GemRB.ApplyEffect` opcode 7, for the body as much as the gear. Runs of `tools/gemrb_gear_colour_bgee_test.py` (now with modes `early`, `body`, `base`; gradient is decimal) on the fix build `gemrb-build/pr-gear-palette-shift-install` (d8e700aa6), stock BG:EE, Khalid with SW1H01/SHLD05/HELM01, crops of the actor diffed shot1 vs shot2:
  - Gear bytes, gradients 13, 30, 50 and 1 (1 is the brown/gold master drew): stats change (`0d0d0d1b`, `1e1e1e1b`, `3232321b`, `0101011b`), the actor's colour set stays the same; the only changed pixels follow the idle frames over the whole body (g13 0/2600 pixels, g30 175, g50 190), the sword, shield and helmet stay steel. With `early` (effects applied right after equipping, before the gear is first drawn) also steel for 30, 50 and 1.
  - Control `body` (opcode 7 on location 0x00-0x06, gradient 1, game unpaused): stats `...01` in every byte 0, skin and hair unchanged on screen.
  - Control `base` (`GemRB.SetPlayerStat` on the base colour stats): the skin turns brown at once.
  - The tool now also logs the base stats (`GetPlayerStat(1, 208+i, 1)`): base `1c1c1c1c 18181818 08080808 0c0c0c0c 5e5e5e5e 1b1b1b1b 04040404` (the CRE's colours fill all four bytes) against modified `0ed7631b ca181818 ...` after the items' equip effects; both opcode 7 runs leave the base stats alone.
- Cause: `Interface::ApplyEffectQueue` applies effects directly, outside `Actor::RefreshEffects` (upstream FIXME `core/Interface.cpp:3694-3696`, also on upstream/master 2ef491df3: "pcf functions may not be executed when the effect is first applied"). `fx_set_color_gradient` -> `Actor::SetColor` writes `Modified[IE_COLORS+i]`; the next `RefreshEffects` has the same value in `previous`, so `pcf_color` (the only caller of `CharAnimations::SetColors` besides `SetAnimationID`/`UnlockPalette`) never runs and the part palettes keep the old gradients. `SetPlayerStat` goes through the pcf, hence the control works. Not explained yet: `early` stays steel too, though the gear palettes are made at the gear's first draw, after the effects. Likely reason (from reading, not checked): `Actor::SetAnimationID` calls `anims->SetColors(&BaseStats[IE_COLORS])`, so until a `pcf_color` runs the part palettes read the base stats, not `Modified`; then the stock items' equip effects in the parent's check may not be what coloured the gear either.
- The gear fix ([upstream-gear-palette-shift](/tasks/upstream-gear-palette-shift.md)) still shows on screen (master gold vs fix steel, same setup), but if the point above holds, its gear bytes came from the CRE's base colours, not from the items' opcode 7; the follow-up checks this before the PR text claims "the items' equip effects".
- Follow-up: [upstream-fx-colour-pcf](/tasks/upstream-fx-colour-pcf.md) (proposed): check which colour array the part palettes read (base vs modified) and find a stock trigger (a spell or mid-game equip with opcode 7) that shows the missed repaint, then decide whether it is worth an upstream issue.
- Suite gate on 8cea45f4 (builds `build_game.py b` / `build_ds2.py b` exit 0): DS1 137/137 passed. DS2 17/21 (-j4) and 18/21 (-j2) with ~16 GemRB instances from other workers running; still failing after reruns: `ds2_allegiance` (timeout during load), `ds2_death_give` and `ds2_journal_end` ("no done event" on the D2RG44 trip), the known load pitfalls ([harness-ds2-load-timeout](/tasks/harness-ds2-load-timeout.md), [ds2-temple-creature-script-size](/tasks/ds2-temple-creature-script-size.md)); main's DS2 receipt is 21/21. The branch changes no DS2 input (only the standalone BG:EE tool and `.okf/`); a verifier on a quieter machine should rerun `harness.py --all --ds2`.

## Verifier

### Verifier fail 1 (2026-12-06)

Reasons: the verifier passed it, but session.py finish refused: upstream-gear-recolour-refresh: ds2: accepted failures (they fail in main's baseline too): ds2_allegiance, ds2_death_give, ds2_journal_end upstream-gear-recolour-refresh: merge refused (nothing merged), the suite gate (finish-suite-gate): task upstream-gear-recolour-refresh has no `verify: [scenario, ...]` (the scenarios that prove it) and no `verify_none: <reason>` line: add one to its task file and commit

- check-done-when: pass - I reran `tools/gemrb_gear_colour_bgee_test.py` on the `pr-gear-palette-shift-install` build with stock BG:EE: with gradient 50 the stats changed (`3232321b ...`) but the sword, shield and helmet stayed steel in the actor crops (face mean colour [112,91,88] → [111,95,95]); the `base` control darkened the face ([112,91,88] → [96,85,82]); the `body` control changed the stats to `...01` but not the colours; the tool modes are the minimal repro, `upstream-fx-colour-pcf` is the proposed task, and I confirmed the FIXME at `core/Interface.cpp:3694-3696`.
- check-scenarios: n/a - `git diff main...HEAD --stat -- tests/` is empty, so no scenario was added or changed.
- check-loosened: n/a - the branch makes no change under `tests/`, so no expect, wait or timeout was touched.
- check-todo-delta: n/a - this is not a translator task: the diff changes no `tools/ds1_*` or `tools/ds2_*` files, only the standalone BG:EE tool and `.okf/`.
- check-followups: pass - the new `.okf/tasks/upstream-fx-colour-pcf.md` covers new scope (which colour array the part palettes read, and a stock trigger through the real path), not this task's own rerun and repro.

### Verifier fail 2 (2026-12-06)

Reasons: the verifier passed it, but session.py finish refused:  not failing in main's baseline: ds2_allegiance, ds2_death_give, ds2_journal_end; this branch has not merged main, which changed 19 build input/test file(s) since it forked (gemrb/GUIScripts/darksun/DSCharGenRules.py, gemrb/GUIScripts/darksun/DSHarness.py, gemrb/GUIScripts/darksun/Game.py, gemrb/pregens/parties_ds2.txt, tests/scenarios/dialog_trace_stale.json, ...), so main may have fixed them: run `git merge main` in the worktree, rebuild, then run `& "D:\Downloads\gemrb\dsport\.venv\Scripts\python.exe" tools/harness.py --all --ds2` in the worktree (after its build), commit, then finish again

- check-done-when: pass - Run with stock BG:EE (path given explicitly) on `pr-gear-palette-shift-install`, `gemrb_gear_colour_bgee_test.py … vrf_g30 … 30` changed the stats to `1e1e1e1b 1e1e1e18 …` with base stats untouched (`1c1c1c1c …`), yet the sword, shield and helmet in the side-by-side crop (`build/vrf_side.png`) look the same steel in shot1 and shot2; the `base` control (base stats `1e1e1e1e`) visibly recoloured the body; the FIXME is at `gemrb/core/Interface.cpp:3694-3696` and `upstream-fx-colour-pcf.md` is the proposed task, so the repro and follow-up exist.
- check-scenarios: n/a - `git diff main...HEAD --stat -- tests/` printed nothing, so no scenario was added or changed.
- check-loosened: n/a - The branch changes nothing under `tests/` (empty diff stat), so no expect, wait or timeout was touched.
- check-todo-delta: n/a - Not a translator task: the diff changes only `tools/gemrb_gear_colour_bgee_test.py` and `.okf/`, no `tools/ds1_*` or `tools/ds2_*` files.
- check-followups: pass - The "Done when" of `.okf/tasks/upstream-fx-colour-pcf.md` asks which colour array the part palettes read and for a stock spell or equip trigger through the real path, which is new scope beyond this task's gradient rerun and repro.

**Question (workers.py):** the verifier sent this task back 2 times. Fix it by hand, rewrite its "Done when", or merge it anyway (`session.py finish --force`, yours alone)?
