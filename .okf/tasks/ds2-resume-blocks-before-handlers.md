---
type: task
title: 'bafbuild: emit pending resume-point blocks before other handler blocks in an area script'
description: 'A DS2 death handler split at a resume point (PU2976_*) can lose the script pass to a later-registered fight-over handler (2975) placed earlier in the BAF; its dialog freezes area scripts, so the handler tail (TN5509 = 1 on D2RG45) runs only after the dialog closes. The original GPL finished the death handler atomically.'
status: draft
task_state: proposed
priority: 3
size: M
parent: ds2-fight-over-tn5509-flake
depends_on: []
touches: [tools/translate/bafbuild.py]
tags: [translation, ds2]
verify: [ds2_fight_over]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-05T06:00:00Z
---

# Run pending resume points before other handler blocks

**Opened (agent, 2026-12-05):** found in [ds2-fight-over-tn5509-flake](/tasks/ds2-fight-over-tn5509-flake.md).

## Context
- D2RG45.baf: the fight-over handler 13 of object 2975 (line ~1338, non-Continue, opens S3243077 via `StartDialogOverride`) comes before the death handler 11 copies of object 2976 and their `// resume point 1 of PU2976_11_<n>` blocks (~1461). After the third hulk dies, the handler sets `PU2976_11_404 = 1`; if CombatCounter is already 0 on the next pass, the fight-over block wins, the dialog freezes area scripts (`DF_FREEZE_SCRIPTS`, gemrb-facts "Script passes and the action queue"), and `TN5509 = 1` waits until the dialog closes. In the GPL the death handler ran to its end before anything else.
- Today harmless (nothing reads TN5509 in the DS2 build), but any resume tail that a dialog depends on would show the wrong state.

## Approach
1. In bafbuild, emit every `PU*` resume-point block (state 1..n, guarded on `PU... != 0`) ahead of the handler entry blocks of all objects (or guard entry blocks on no pending resume).
2. Restore the TN5509 expect in `ds2_fight_over` before the S3243077 dialog step.

## Done when
- `ds2_fight_over` checks TN5509 = 1 before S3243077 opens and passes three `harness.py --all --ds2` runs in a row.
