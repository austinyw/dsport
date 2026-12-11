---
type: task
title: 'DSO: render its 18 MIDI tracks to WAV for listening'
description: 'Render Dark Sun Online''s 18 GSEQ XMIDI tracks (new compositions, not DS1''s) to WAV through the existing tools/music.py FluidSynth route, into the gitignored extract/dso/music/, so the user can listen and judge them. Nothing is shipped.'
status: draft
task_state: done
priority: 7
size: S
depends_on: []
touches: [tools/dso_music.py, extract/dso]
verify_none: a standalone reference tool that writes only gitignored extract/dso/music; tools/music.py and every game build input are unchanged
tags: [dso, research, music]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-08T12:00:00Z
---

# DSO: render its 18 MIDI tracks to WAV for listening

**Opened (user, 2026-12-08):** from the DSO survey: Dark Sun Online is a reference only (never ported, nothing shipped), mined for ideas.

## Context
- DSO's `RESFLOP.GFF` (linked as `extract/dso/game/RESOURCE.GFF`) holds 18 `GSEQ` (General MIDI XMIDI) tracks, ids 1-4, 6-9, 11-20, and 17 matching `FSEQ` (FM) ones. They are new: compared with every DS1 GSEQ event stream, the best similarity is 0.39 (most under 0.2); DS2 has no GSEQ (it used CD audio). DSO's own CD audio tracks are not in the folder.
- `tools/music.py` already renders DS1 GSEQ via MIDI + FluidSynth (OPL2 fallback); a DSO run may only need the game folder pointed at `extract/dso/game`.
- Copyright: WAVs stay in gitignored `extract/dso/music/`; nothing is committed or shipped.

## Do
1. Render each DSO GSEQ track (whole track and its loop slices, as music.py does for DS1) to `extract/dso/music/`. Change `tools/music.py` only if it cannot take another game folder; keep DS1 builds byte-identical.
2. Write a short list (track id, length, loop points, which GPL/region plays it if the scripts say) to `extract/dso/music/README.txt` and a line in `.okf/reference/dark-sun-online.md` if it exists.
3. Ask the user to listen (a needs-user task only if they want to decide something about it).

## Done when
18 WAVs play in `extract/dso/music/`, and a DS1 build's music is unchanged.

## Result (2026-12-10)
New `tools/dso_music.py` (imports `music.py`, which is unchanged, so DS1 builds stay byte-identical) rendered all 18 DSO GSEQ tracks to `extract/dso/music/`: 18 `_whole` + 18 `_s1_loop` WAVs, all 44.1 kHz stereo 16-bit (checked with `wave`), 78.3-131.2 s each; `README.txt` lists length, peak and tick range per file. No track has XMIDI branch or loop markers, so each loop slice is the whole track with its tail folded. Track 1 peaks at 32766 (clips at the shared gain). Region-to-track mapping not found: DSO RESOURCE.GFF has no RDAT, no GPL script names music; the six PLYL entries are dumped raw in the README. Line added to `.okf/reference/dark-sun-online.md` (## Music). User: listen to `extract/dso/music/dso_tNN_whole.wav` when convenient; no decision is pending.
