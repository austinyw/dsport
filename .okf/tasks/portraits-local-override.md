---
type: task
title: 'Portraits: load optional local overrides from art/portraits/{ds1,ds2}'
description: 'Let tools/portraits.py read optional gitignored local painted portraits from art/portraits/{ds1,ds2} (or $DS_PORTRAITS) and fall back to GPLDATA.GFF for missing IDs.'
status: active
task_state: done
priority: 4
size: S
depends_on: []
touches: [tools/portraits.py]
verify: [portraits, ui_portrait_column, ds2_ui_portrait_column]
tags: [art, portraits]
generated:
  by: antigravity/gemini-4-neon
  at: 2026-12-16T08:20:00Z
---

# Portraits: load optional local overrides from `art/portraits/{ds1,ds2}`

**Opened (user, 2026-12-16):** fold local upscaled/painted portraits in `art/portraits/{ds1,ds2}/` into Stage A builds automatically as bad ones are replaced, without committing them yet.

## Context
- `art/portraits` is already gitignored (`.gitignore`), so local painted portraits can live in `art/portraits/ds1/` and `art/portraits/ds2/` without entering git or buildstamp inputs.
- `tools/portraits.py` currently decodes every `PORT` chunk from `GPLDATA.GFF` and writes `D1Pnnn{L,M,S}.bmp` (96/64/32) and `D2Pnnn{L,M,S}.bmp` (216/144/72) using nearest-neighbour scaling.
- `DSPortraitColumn.py` relies on those exact `L`/`M`/`S` dimensions (`D1PnnnM` = 64x64 for DS1's 64x64 frame opening; `D2PnnnS` = 72x72 for DS2).

## Do
- Update `tools/portraits.py` to check `art/portraits/{ds1,ds2}` (in `paths.CHECKOUT`, falling back to `paths.MAIN` from a worktree, or `$DS_PORTRAITS` if set) for numeric portrait files (`00001.jpg`, `001.png`, `1.png`, etc., ignoring `*_alt*`).
- Resize override images with `Image.Resampling.LANCZOS` to the original `PORT` chunk's exact `(f.w * k, f.h * k)` dimensions; fall back to `GPLDATA.GFF` nearest-neighbour for any missing ID.
- Copy the primary matched portraits from `work/portrait_match/staged/{ds1,ds2}` into gitignored `art/portraits/{ds1,ds2}` and verify both DS1 and DS2 builds pick them up.

## Done when
- Stage A builds for DS1 and DS2 pick up local overrides from `art/portraits/{ds1,ds2}`, fall back cleanly to `GPLDATA.GFF` when an ID or directory is absent, and pass the targeted finish gate (`portraits`, `ui_portrait_column`, `ds2_ui_portrait_column` + smoke).

## Result
- `tools/portraits.py` now checks `art/portraits/{ds1,ds2}` (in `paths.CHECKOUT`, then `paths.MAIN`, or `$DS_PORTRAITS`) for numeric portrait files (`00001.jpg`, `001.png`, etc., ignoring `*_alt*`), Lanczos-resizing overrides to the exact `(f.w*k, f.h*k)` L/M/S dimensions and falling back to `GPLDATA.GFF`. Verified on both DS1 (106/112 overridden) and DS2 (168/178 overridden) with targeted finish gates passing (`portraits`, `ui_portrait_column`, `ds2_ui_portrait_column` + smoke).
