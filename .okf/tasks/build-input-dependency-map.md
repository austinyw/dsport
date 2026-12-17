---
type: task
title: 'Map changed files to games and build stages, then gate only proven dependencies.'
description: 'Map changed files to games and build stages, then gate only proven dependencies.'
status: draft
task_state: done
parent: workflow-improvement-plan
priority: 2
size: L
depends_on: []
touches: [tools/buildstamp.py, tools/session.py, tools/receipt.py, tools/mainbuild.py, tools/build_game.py]
verify_none: Tooling and process changes only. Add focused automated checks when claimed.
tags: [workflow, automation]
generated:
  by: codex
  at: 2026-12-17T00:00:00Z
---

Map changed files to games and build stages, then gate only proven dependencies.

# Result
Done 2026-12-17. `buildstamp.dependencies(path)` maps a repo file to `{game: first stage that reads it}`
(`tools/buildstamp.py --deps <path>...`). A path counts for one game, or for Stage B alone, only when that is proven;
everything else counts for both games and Stage A. See "Which game and stage a file reaches" in
[Repository layout](/reference/repository-layout.md).

- **Gate**: `receipt.touched_games` asks only for the games a change reaches, judged with the modules and rules of main,
  the fork and the branch; renames count as delete plus add (a file moved out of scope used to slip through). Receipts
  carry a `game_key` over that game's paths, so a DS2-only commit keeps a DS1 receipt. `key` stays for receipts of older
  worktrees.
- **Rebuilds**: `stale()`, `seed_work`, `seed_gap`, `build_identity` and `mainbuild.next_ready` use the map. A module only
  `compile_game()` uses (`pregens.py`, `check_anims.py`, `resolution.py`, `plain/baf.py`) asks for `b`, not `ab`.
- **Bug fixed on the way**: Stage A also reads `art/items3d/`, `art/ui3d/` and `gemrb/override/slottype.2da`, but
  `stale()` and `build_game.py rb` compared `tools/` alone. A changed render asked for `b` and kept the old Stage A art;
  it now asks for `ab`.

Evidence: both games were built in full (`a`, then `b`) with a Python audit hook that logged every repo file opened, in
pool workers too: no read outside the map, and neither build opened a file of the other game. The hook does not see
`shutil.copy2` on Windows; those copies (found by grep: `patches/<game>`, `gemrb/override`, GUIScripts) are all in Stage
B, and the logged folder listings show only DS1 scans `patches/ds1`. `stale()` on main's real stamps with one blob
changed, old code -> new: `ds2music.py` DS1 ab -> fresh; `pregens.py` ab -> b; `art/items3d/index.json` b -> ab;
`baf_ds2/DSCOMBAT.baf` DS1 b -> fresh. `buildstamp.py --selftest` (new) and `receipt.py --selftest` (19 new path cases, 2
receipt cases) pass.

Limits: a proof (`receipt.prove_ids`, `build_id`) is still bound to the sources of both games, so a DS2-only change after
`--prove` of a DS1 scenario asks for a new prove. `tests/baf/` files count for both games.
