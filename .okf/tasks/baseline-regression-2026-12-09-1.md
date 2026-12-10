---
type: task
title: 'DS1 baseline regression: chargen_rules now fails on main'
description: 'main''s DS1 baseline lost 1 scenario(s) that passed before; merged since: finish-requires-done-state, combat-flank-backstab.'
status: draft
task_state: done
priority: 1
size: S
depends_on: []
touches: [tools/build_game.py, README.md, .okf/gameplay/character-rules.md]
tags: [testing, regression, baseline]
verify: [chargen_rules]
generated:
  by: tools/mainbuild.py (baseline-regression-task)
  at: 2026-12-09T06:04:11Z
---

# DS1 baseline regression on main (2026-12-09)

**Opened (mainbuild, 2026-12-09):** the baseline `harness.py --all` run on main
found scenarios failing that passed in the previous baseline. Each merge passed its targeted `--gate` receipt before
merging; main's post-merge full suite caught the regression.

**Result (2026-12-10):** not a merge: `extract/voices/RPG Voice Starter Pack.zip` (outside git) had been unpacked in place and removed, so Stage B built 0 female voice clips and `chargen_rules` failed `female voice clips built` (reproduced alone in the worktree, 2/2). `build_game.install_voices` now also reads the unpacked folder: the build makes 21 clips again, `chargen_rules` 11/11 and `pc_voice_sets` 1/1 pass.

## Context
- Lost scenarios: `chargen_rules`
- Merged since the previous baseline: finish-requires-done-state, combat-flank-backstab
- Previous baseline: 2026-12-08 05:14:14 at main ccbc4a7fd14261a26bc765d14aeb45cddea36489 (169/169 passed in 791s (-j4, 9 lib))
- This baseline: 2026-12-09 01:04:11 at main dc80879896185a93275f17fca97ded4c243af806 (169/170 passed in 800s (-j4, 9 lib), reruns 10s)
- Full output: `build/baseline.txt`; result `build/baseline.json` (both overwritten by the next
  baseline: copy what you need first).

## Approach
1. Rerun each lost scenario alone in a worktree (`tools/harness.py <name>`) to rule out a flake.
2. More than one merge landed since the previous baseline (finish-requires-done-state, combat-flank-backstab). Bisect over those merge commits in a worktree: check out each merge commit (or revert one merged slug at a time), rebuild with `tools/build_game.py`, and run `tools/harness.py <scenario>` on each build to isolate the breaking merge.
3. Fix it, or file a task for the merged slug's owner area and revert there.

## Done when
- `tools/harness.py --all` on main passes every scenario listed above.

## Finish

### Finish refusal 1 (2026-12-10)

Reason: --gate retry failed for ds2 (originally: REFUSED receipt-missing ds2 baseline-regression-2026-12-09-1: merge refused (nothing merged), the suite gate (finish-suite-gate): ds2: no suite receipt (D:\Downloads\gemrb\dsport\.claude\worktrees\baseline-regression-2026-12-09-1\build\receipt-ds2.json): run `& "D:\Downloads\gemrb\dsport\.venv\Scrip)

Resolved (2026-12-10, worker-gate-every-game): the change to `tools/build_game.py` needs a DS2 receipt too; the new build-then-gate retry built DS2 in this worktree and its gate passed 12/12 (`build/receipt-ds2.json`). The verifier had passed the work; state back to done.
