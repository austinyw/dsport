---
type: task
title: 'DS1 gap: COMPARE on the talker''s id in a shared talk dialog (GPL 187)'
description: 'G1870250 is set on several villagers; COMPARE(obj_special(0x27).72) picks the name, portrait and lnum[1] bit per speaker, so the later BITSNOOP(gnum[118|119|116], lnum[1]) tests (4 sites) stay assumed true.'
status: draft
task_state: proposed
parent: gap-bitsnoop-object-flags
priority: 5
size: S
depends_on: []
touches: [tools/translate/core.py, tools/translate/dlgbuild.py]
tags: [translation, ds1, todo-gap]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-11T00:00:00Z
---

# DS1 gap: COMPARE on the talker's id in a shared talk dialog

**Opened (agent, 2026-12-11)** from [gap-bitsnoop-object-flags](/tasks/gap-bitsnoop-object-flags.md).

**Justification:** GPL 187@0x0264 `COMPARE(obj_special(0x27).72)` switches on which villager was clicked (name(-111) Jarek/Garai, -230 Ituha, -247 Kvetka, ...) and sets `lnum[1]` to that villager's bit (1, 2, 4, 8). The dialog G1870250 is shared, so the translator does not know the speaker: `lnum[1]` is unknown and `BITSNOOP(gnum[118], lnum[1]) == 1` (@0x0342, "have I met this leader"), `BITSNOOP(gnum[119], lnum[1]) == 0` (@0x03af) and `BITSNOOP(gnum[116], lnum[1]) == 1` (@0x03d9, @0x20f7) stay assumed true, so every villager greets as if already met.

## Approach
1. Fork a talk dialog on `obj_special(0x27).72` when its speakers (`ctx.speakers` / `core.USE_HOSTS`) are a known small set: one root per speaker with a trigger that tells them apart (`Name("DS<oid>",Myself)` or a LOCALS mark set by each actor's CRE script).
2. With `lnum[1]` static per branch, the existing `bitsnoop_formula` variable path (`_bit_test`) maps the four sites to `BitCheck`.

## Done when
The four GPL 187 BITSNOOP sites leave `tools/todo_summary.py ds1`, with a scenario that talks to two different villagers.
