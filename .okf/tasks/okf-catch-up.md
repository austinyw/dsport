---
type: task
title: 'OKF catch-up: close the gaps since the backfill and validate the bundle'
description: 'Instead of a full /okf re-run: fill the few concept gaps left by commits since the 2026-11-24 backfill (stores, default resolution, gen_ids BashDoor) and run okf:validate over the whole bundle.'
status: draft
task_state: done
priority: 3
size: S
depends_on: []
touches: [.okf/conversion/item-conversion.md, .okf/testing/play-test-harness.md, .okf/engine/gemrb-id-tables.md, .okf/index.md, .okf/reference/gemrb-upstream-mrs.md, .okf/tasks/document-gemrb-repo.md, .okf/tasks/gemrb-mr-conventions.md, .okf/tasks/readme-and-licenses.md]
tags: [okf, docs]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-01T16:00:00Z
---

# OKF catch-up: close the gaps since the backfill and validate the bundle

## Goal
The concepts describe the code as it is on main, and the bundle passes `okf:validate`, without a full backfill.

Result (2026-12-01): stores (SHOP -> StartStore, STO sources) added to `item-conversion`, the 1280x720 default and `--res` to `play-test-harness`, the BashDoor `'0'` fix to `gemrb-id-tables`; `okf:validate --strict` passes (276 concepts) after four `generated.by: antigravity` became `antigravity/gemini`.

## Context
- Audit (2026-12-01): since the backfill (`92982c1`, 2026-11-24), 112 of 121 commits that changed `tools/`, `gemrb/` or `tests/` also updated a concept; 46 concepts were added. Of the 9 that did not, 4 are covered elsewhere (AGENTS.md/GEMINI.md/README, `play-test-harness`, `port-decisions`, `platform-support`) and 3 were WIP commits whose later commits updated concepts.
- Gaps to check and fill (read the code, not the task files):
  1. Store conversion: STO writer, merchant stock scan, SHOP -> `StartStore` (`shops-to-sto`, `tools/translate/stores.py`, `tools/plain/storesrc.py`). No concept outside tasks names `StartStore`; add it to `item-conversion` or a new `conversion/store-conversion` concept.
  2. Default resolution 1280x720 (`default-720p`, `build_game.write_cfgs`) and the `--res` / widescreen checks: only `dialog-continue-window` mentions 1280x720. Record it where the cfg and the harness are described.
  3. `gen_ids` BashDoor fix (`gen-ids-bashdoor-fix`: IESDP types its Object as `'0'`; quotes stripped, type 0 -> o): add it to `gemrb-id-tables`.
- The path updates for the folder move are part of [gemrb-folder-layout](/tasks/gemrb-folder-layout.md), not this task; if that task is done first, the validate run here also checks them.
- Run the `okf:validate` skill (deterministic checker) on `.okf/`; fix what it reports, or file a task for anything larger.

## Done when
The three gaps are in concepts (or shown already covered), `okf:validate` passes, and the result is one line under Goal.
