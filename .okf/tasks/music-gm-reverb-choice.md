---
type: task
title: 'Music: the user''s reverb pick for the General MIDI render'
description: 'The user compared the dry and light-reverb FluidSynth renders: light reverb is the sound they are used to. Written into music-gm-render.'
status: draft
task_state: done
priority: 4
size: S
depends_on: []
touches: [.okf/tasks/music-gm-render.md]
tags: [audio, music, decision]
generated:
  by: claude-code/claude-fable-5-2
  at: 2026-12-02T06:40:00Z
---

# Music: the user's reverb pick for the General MIDI render

## Goal
Record which FluidSynth reverb setting [music-gm-render](/tasks/music-gm-render.md) builds.

**Result (2026-12-02):** "light_reverb sounds like what I'm used to." The build uses the settings of `work\music-ab\listen\general_midi_windows_gm_dls_light_reverb`: reverb on, chorus off, `synth.reverb.level=0.25`, `synth.reverb.room-size=0.2`, `synth.reverb.damp=0.5`, gain 0.4, 44,100 Hz. Written into the build task's approach. (Its own small task because `music-gm-render` could not be claimed while other sessions held files it touches.)
