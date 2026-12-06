---
type: task
title: 'Rendered sprites: better colour-role regions (hair, minor, armor)'
description: 'The MPFB figure paints its clothes and hair by crude height boxes; give it real regions so every clown-colour role (incl. minor and armor) shows and the hair does not cover the face.'
status: draft
task_state: done
priority: 7
size: S
depends_on: [/tasks/sprite3d-clown-colours.md]
touches: [tools/blender/render_sprites.py]
tags: [art, sprites, blender, palette, claude-only]
verify_none: proven by pilot/sprite3d_clown (needs locally rendered sprite3d BAMs, so not in --all; run by hand, shots in Result); --all guards the rest
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-03T06:20:00Z
---

# Rendered sprites: better colour-role regions (hair, minor, armor)

Follow-up of [sprite3d-clown-colours](/tasks/sprite3d-clown-colours.md).

## Goal
Every clown-colour role the figure should have is visible and placed sensibly, so a PC's colour choices all show.

## Facts
- `build_mpfb` in `tools/blender/render_sprites.py` assigns polygons by world-position boxes: belt, tunic, boots (leather), and hair = top 7 cm of the body plus the back of the head above `top - 0.17`. In game (shot `clown_before` of `sprite3d_clown`) the hair reads as a grey cap over the whole head; minor (palette 16-27) and armor (64-75) are unused.
- Role pass and range layout: [GemRB asset creation](/reference/gemrb-asset-creation.md), "Clown colours".

## Steps
1. Use the MPFB body's vertex groups (or a hair/clothes asset if one is installed) instead of boxes; give the belt or sleeves the minor role, keep the face skin.
2. Re-render, `sprite3d.py bam`, run `tests/scenarios/pilot/sprite3d_clown.json` and compare shots with a `SetPlayerStat` on minor (209) and hair (214) added.

## Done when
The clown scenario's shots show hair, minor and major recolour separately and the face is skin.

## Result (2026-12-05)
- `paint_mpfb` in `tools/blender/render_sprites.py` paints by bone weights and the `scalp` vertex group (commit ef0f657); full re-render (`--body mpfb --gear none`, 1952 PNGs incl. role pass), `sprite3d.py bam ... --prefix D3HM --size H` (28 BAMs), `build_game.py ab`.
- `sprite3d_clown` passes. Shots (the figure animates between shots, so compare colours, not pixels): major 62 recolours the tunic only; skin 72 turns the face and forearms (the face is skin, no grey cap); minor 40 colours the short sleeves; hair 2 colours only the top and back of the head. Armor (trousers) and leather (belt, boots) keep their own ranges.
- Suite gate on cd28417: DS1 `--all` 135/135; DS2 `--all --ds2` 14/17, the failures (ds2_allegiance, ds2_death_give; ds2_intr_speech flaky, passed on rerun) all fail in main's baseline too (tasks ds2-allegiance-full-build, ds2-death-give-handler-id).

## Verifier

### Verifier fail 1 (2026-12-05)

Reasons: the verifier passed it, but session.py finish refused: sprite3d-role-regions: ds2: accepted failures (they fail in main's baseline too): ds2_allegiance, ds2_death_give, ds2_journal_end sprite3d-role-regions: ds2: flaky (passed only on rerun): ds2_intr_speech sprite3d-role-regions: merge refused (nothing merged), the suite gate (finish-suite-gate): task sprite3d-role-regions has no `verify: [scenario, ...]` (the scenarios that prove it) and no `verify_none: <reason>` line: add one to its task file and commit

- check-done-when: pass - I rebuilt the BAMs (byte-identical to the author's) and the game, ran `sprite3d_clown` (PASS), and in its shots major 62 changes only the tunic, skin 72 turns the face and forearms purple, minor 40 changes only the sleeves, and hair 2 changes only the top and back of the head.
- check-scenarios: pass - `sprite3d_clown.json` adds minor (209) and hair (214) changes through `GemRB.SetPlayerStat` as the task's Step 2 asks, and the recolour is proven by shots of the in-game figure, not by its readback asserts.
- check-loosened: pass - `git diff main...HEAD -- tests/` only adds steps and the `about` text and removes or loosens no expect, wait or timeout.
- check-todo-delta: n/a - this is a sprite render task, not a translator task.
- check-followups: pass - `git diff main...HEAD --name-status -- .okf/tasks/` shows only this task's own file changed, with no new tasks filed.
- Fix (2026-12-05): added `verify: [sprite3d_clown]` to the frontmatter; the code, BAMs and shots are unchanged.

### Verifier fail 2 (2026-12-05)

Reasons: the verifier passed it, but session.py finish refused: ole-regions: ds2: accepted failures (they fail in main's baseline too): ds2_journal_end sprite3d-role-regions: ds2: flaky (passed only on rerun): ds2_intr_speech sprite3d-role-regions: merge refused (nothing merged), the suite gate (finish-suite-gate): ds2: failing and not failing in main's baseline: ds2_allegiance, ds2_death_give (fix them, then run `& "D:\Downloads\gemrb\dsport\.venv\Scripts\python.exe" tools/harness.py --all --ds2` in the worktree (after its build), commit, then finish again) verify: sprite3d_clown is in no receipt of ds1, ds2 (a scenario of an untouched game, or misspelt?)

- check-done-when: pass - My own `sprite3d_clown` run passed, and the zoomed shots show major (tunic), skin (face), minor (sleeves) and hair (top of head) each recolouring separately, with the face skin-coloured before any change.
- check-scenarios: pass - The scenario recolours the figure the game draws through `GemRB.SetPlayerStat` on 209 and 214, which Step 2 of the task asks for, and the proof is the rendered shots, not the readback asserts.
- check-loosened: pass - `git diff main...HEAD -- tests/` only adds steps and rewrites the `about` text, and removes or loosens no expect, wait or timeout.
- check-todo-delta: n/a - This is a sprite render task, not a translator task.
- check-followups: pass - `git diff main...HEAD --name-status -- .okf/tasks/` shows only `M .okf/tasks/sprite3d-role-regions.md`, so no new tasks are filed.

**Question (workers.py):** the verifier sent this task back 2 times. Fix it by hand, rewrite its "Done when", or merge it anyway (`session.py finish --force`, yours alone)?
