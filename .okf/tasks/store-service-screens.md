---
type: task
title: 'Store window: BG2-style service screens (frame for drinks, rooms, healing, identify)'
description: 'DSStore shows one buy/sell view. Add the BG2 way of switching between a store''s services (buy/sell, identify, healing, drinks, rooms) by what its STO offers, in Dark Sun art and font, so each service task only adds its screen.'
status: draft
task_state: done
priority: 5
size: M
depends_on: [/tasks/store-window-ds1-capture.md]
touches: [gemrb/GUIScripts/darksun/DSStore.py, tools/storeui.py, gemrb/override/guistore.chu, tools/harness.py, tools/ie/formats.py, tests/scenarios/store_services.json]
tags: [shops, ui]
generated:
  by: claude-code/claude-fable-5-2
  at: 2026-12-02T08:00:00Z
---

# Store window: BG2-style service screens (frame for drinks, rooms, healing, identify)

## Goal
A store opens on the services its STO has (BG2: the row of service buttons at the bottom of the store window) and the player switches between them; the look is Dark Sun's (art and font), the handling BG2's.

**Result (2026-12-03):** DSStore reads GemRB's `StoreButtons` (STO type + flags), shows a row of DS stone buttons under Done (window now 640x480) for stores with more than one service, opens on the first and switches views; non-trade services show a panel naming them, filled later through `DSStore.PANELS` by the service tasks. Plain merchants show no row. Test stores come from the new scenario key `sto`; scenario `store_services` passes, `--all` 126/127 (record_dialog_starts flakes only under -j4, filed as record-dialog-starts-parallel-flake).

## Context
- User instruction (2026-12-02) and the BG2 reference shots in `D:\Downloads\gemrb\dsport\ref\captures\` (main checkout, gitignored): [BG2-style shops](/ideas/bg2-style-shops.md). "These all should be used in the port, and should be useable like BG2 with the visual font of Dark Sun."
- [GemRB custom GameType](/engine/gemrb-custom-gametype.md): `DSStore` replaces `GUISTORE`; `guistore.chu` and its art come from `tools/storeui.py`. The generic GUISTORE needs BG2's CHU windows and strrefs, so its screens are a model, not reusable as is.
- GemRB's STO format and store API already carry store type, drinks, rooms, cures and the identify price; check each in 0.9.5 before designing around it.

## Approach
1. Read the generic `GUISTORE.py` for how it picks the buttons from the store's flags and type, and what each screen calls.
2. Add the service row and an empty panel per service to `DSStore`/`storeui.py`; buy/sell stays the default screen.
3. Scenario: a test STO with two services shows both buttons and switches.

## Done when
A store with several services switches between their screens, a plain merchant looks as before, all scenarios pass.
