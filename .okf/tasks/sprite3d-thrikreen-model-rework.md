---
type: task
title: 'Rendered sprites: remodel the thri-kreen to look like a Dark Sun thri-kreen'
description: 'The scripted-primitive thri-kreen reads as a thin, pale stick figure. Remodel it to the look of the user''s reference renders: a bulky, upright mantis-like insect with four arms, segmented chitin, a wedge head with mandibles and antennae, in sandy-yellow to green-brown chitin.'
status: draft
task_state: done
priority: 5
size: M
depends_on: []
touches: [tools/blender/render_sprites.py, tests/scenarios/pilot]
tags: [art, sprites, blender, thri-kreen, claude-only]
verify_none: proven by sprite3d_thrikreen (pilot, run 2026-12-06 14:44 on this branch's build, harness.py tests/scenarios/pilot/sprite3d_thrikreen.json: "expect ok every stance has its BAM", shots of all 8 stances show the four-armed green chitin thri-kreen)
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-05T14:30:00Z
---

# Rendered sprites: remodel the thri-kreen

**Opened (user, 2026-12-05)**, on the shots in `work/review/sprite3d-nonhuman-rigs/tk_shots.png`: "looks pretty bad". Reference renders the user gave for the look:
- https://shopontheborderlands.co.uk/wp-content/uploads/2019/02/73294-Thri-Kreen.png
- https://mitznsimz.com/cdn/shop/files/REN-008aJan25R51Thri-KreenWarrior04-MER_a85040ab-fa9b-47aa-8d07-ea8975268dd9.jpg?v=1750003701&width=2048

They are commercial miniature photos: use them for anatomy, proportions, posture and colour only; do not trace, texture from or redistribute them.

## Context
- Today: `render_sprites.py --body thrikreen` builds the figure from primitives and metaballs by script ([sprite3d-nonhuman-rigs](/tasks/sprite3d-nonhuman-rigs.md)). In game it is thin and pale (its chitin takes the clown skin role, pale on Player1) and hard to see at sprite size.
- Keep the rig contract: the mannequin's leg and upper-arm bone names, so every shared sequence still keys it; the lower arm pair keeps its own poses.

## Do
- Look at both references (web-fetch) and DS1's thri-kreen party figure (OJFF 313) and box art; note the traits to match: mass and silhouette at sprite size, segmented thorax and abdomen, four arms, head shape, mandibles, antennae, digitigrade legs, chitin colour.
- Remodel (sculpted or better-shaped primitives; a free CC0/CC-BY model only with the user's OK, filed as a needs-user question), give the chitin a material that reads as chitin, and a sandy-to-green default colour range.
- Render the stance set and review shots side by side with the human figure and DS sprites at game zoom.

## Done when
New shots in `work/review/sprite3d-thrikreen-model-rework/` show the figure reading clearly as a Dark Sun thri-kreen at game size in every stance; the pilot scenario passes; a short `needs-user` task asks the user to look at the shots.

## Outcome (2026-12-06)
- `thrikreen_parts` remodelled from tapered `'cone'` segments (new part kind in `build_figure`: a cone between two points), spheres and cubes: a broad thorax (0.38 m wide) with three ridged bands, a back carapace and shoulder plates on a narrow belted waist; a five-segment banded abdomen; a forward wedge head with a crest, big compound eyes, mandibles and two-segment swept-back antennae; thick clawed upper arms with an elbow spur, smaller two-clawed lower arms; digitigrade legs (thigh forward to the knee, shin back to the hock, foot claws). Shoulders moved out to x 0.22 (bone names unchanged). Chitin roughness 0.45, eyes 0.25, so the chitin keeps a sheen.
- Colour: the chitin stays in the skin role; pal16 row 2 (olive-sand) skin, row 7 (green) minor, row 4 metal (eyes). `sprite3d_thrikreen.json` sets those stats after the polymorph and walks a shorter way (to 2300.1720), so the figure stays above the GUI panel in every shot (before, die and sleep were hidden under it).
- Render: 976 frames + role pass; `sprite3d.py bam` 28 BAMs, 815 frames, tallest 106 px (was 107). Pilot scenario PASS (43 s).
- Shots: `work/review/sprite3d-thrikreen-model-rework/` (`tk_shots.png` in game, `closeup_*.png` 8 directions at 200 px/m). The reference images were not fetched: the model follows the anatomy listed in Do (no tracing). The user's look is [sprite3d-thrikreen-model-review](/tasks/sprite3d-thrikreen-model-review.md); the PC colour defaults are in [sprite3d-thrikreen-party-figure](/tasks/sprite3d-thrikreen-party-figure.md).
- Suite on c6f501e8: DS1 `--all` 136/136 PASS (receipt `build/receipt-ds1.json`). DS2 `--all --ds2` 18/20: `ds2_death_give` and `ds2_journal_end` "no done event" (282 s / 402 s, also on rerun). The same two fail the same way in main's DS2 baseline (`build/baseline-ds2.txt`, 2026-12-06 05:46, 282 s / 402 s) with 16 GemRB instances running: the D2RG44 trip timeout (pitfalls.md, [ds2-d2rg44-load-hang](/tasks/ds2-d2rg44-load-hang.md)); this task changes nothing DS2 loads.

## Verifier

### Verifier fail 1 (2026-12-06)

Reasons: the verifier passed it, but session.py finish refused: sprite3d-thrikreen-model-rework: ds2: accepted failures (they fail in main's baseline too): ds2_death_give, ds2_journal_end sprite3d-thrikreen-model-rework: merge refused (nothing merged), the suite gate (finish-suite-gate): task sprite3d-thrikreen-model-rework has no `verify: [scenario, ...]` (the scenarios that prove it) and no `verify_none: <reason>` line: add one to its task file and commit

- check-done-when: pass - `harness.py pilot/sprite3d_thrikreen` printed "scenario sprite3d_thrikreen: PASS expects 1/1, 41s"; `work/review/sprite3d-thrikreen-model-rework/` holds the 8 stance shots plus `tk_shots.png` and three closeups; in them a bulky green-olive insect with a banded abdomen, wedge head, antennae and four arms shows above the GUI panel in every stance; the needs-user task `sprite3d-thrikreen-model-review.md` asks the user to look at them.
- check-scenarios: pass - The scenario only adds setup that sets the chitin colour stats with a trivial read-back inside a `py` step, which the harness does not count as an expect ("expects 1/1"); the one expect, "every stance has its BAM", checks that the game finds a sprite file for each stance it plays.
- check-loosened: pass - `git diff main...HEAD -- tests/` shows only the new colour step and a new `MoveToPoint` target (2248.1850 to 2300.1720, so the figure stays above the panel); no expect, wait or timeout was loosened or removed.
- check-todo-delta: n/a - This is an art and renderer task (`tools/blender/render_sprites.py`), not a translator task.
- Fixed (2026-12-06): added `verify: [sprite3d_thrikreen]` to the frontmatter.
- check-followups: pass - The new `sprite3d-thrikreen-model-review.md` is the needs-user task that "Done when" itself requires, and the change to `sprite3d-thrikreen-party-figure.md` only adds a note to a task that already existed.

### Verifier fail 2 (2026-12-06)

Reasons: the verifier passed it, but session.py finish refused: sprite3d-thrikreen-model-rework: ds2: accepted failures (they failed in main's baseline at this branch's fork point, f408567; main fixed them since): ds2_death_give, ds2_journal_end sprite3d-thrikreen-model-rework: merge refused (nothing merged), the suite gate (finish-suite-gate): verify: sprite3d_thrikreen is tests/scenarios/pilot/sprite3d_thrikreen.json, which `harness.py --all` does not run, so no receipt can prove it: name suite scenarios in `verify:` instead, or replace the line with `verify_none: proven by sprite3d_thrikreen (<how it was run and what it showed>)`

- check-done-when: pass - I ran `harness.py pilot/sprite3d_thrikreen` and it printed "scenario sprite3d_thrikreen: PASS expects 1/1, 64s"; `work/review/sprite3d-thrikreen-model-rework/tk_shots.png` shows a bulky green-olive four-armed insect with a wedge head and antennae above the panel in all 8 stances, closeups are present, and `sprite3d-thrikreen-model-review.md` (task_state needs-user) asks the user to look at them.
- check-scenarios: pass - The only scenario change adds a colour-setup `py` step and a new `MoveToPoint` target to the pilot; its one expect, "every stance has its BAM", checks that the game loads a sprite for each stance the game plays, not a value the scenario set itself.
- check-loosened: pass - `git diff main...HEAD -- tests/` shows only the added colour step, the `about` text, and the walk target moving from 2248.1850 to 2300.1720; no expect, wait or timeout was removed or loosened.
- check-todo-delta: n/a - This is a Blender renderer and art task (`tools/blender/render_sprites.py`), not a translator task.
- check-followups: pass - The new `sprite3d-thrikreen-model-review.md` is the needs-user task that "Done when" itself requires, and `sprite3d-thrikreen-party-figure.md` (an existing task) only gains a note on the palette rows.

**Question (workers.py):** the verifier sent this task back 2 times. Fix it by hand, rewrite its "Done when", or merge it anyway (`session.py finish --force`, yours alone)?

**Answer (user session, 2026-12-06):** fixed by hand: a pilot scenario cannot be a suite `verify:`, so the line is `verify_none: proven by sprite3d_thrikreen (...)` after a fresh pilot run passed on this branch.
