---
type: task
title: 'Upstream PR: OpenAL EFX state is file-static and SetReverbProperties does not check alGenEffects'
description: 'hasEFX and the EFX object names are file-scope statics, so a second OpenALBackend (driver reload) inherits hasEFX=true and names from a destroyed context; SetReverbProperties regenerates the effect without checking alGenEffects.'
status: draft
task_state: rejected
rejected_reason: 'Not related to the port and not critical (user, 2026-12-06; user-answers-2026-12-06c)'
priority: 8
size: S
parent: upstream-openal-efx-init-checks
depends_on: [/tasks/upstream-openal-efx-init-checks-submit.md]
touches: [gemrb-wt/pr-openal-efx-state-reset]
tags: [gemrb, upstream, audio, openal, claude-only]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-05T00:00:00Z
---

# Upstream PR: OpenAL EFX state is file-static

**Upstream workflow:** as in [GemRB upstream MR conventions](/reference/gemrb-upstream-mrs.md).

## Context
Pre-existing findings of the `/code-review medium` of [upstream-openal-efx-init-checks](/tasks/upstream-openal-efx-init-checks.md) (2026-12-05), `gemrb/plugins/OpenALAudio/OpenALAudio.cpp` on master 722720dd5:
- `hasEFX`, `efxEffectSlot`, `efxEffect`, `efxLowPassFilter` are file-scope statics, and the destructor never resets them. A second `OpenALBackend` in the same process (is there a path that recreates the audio driver? check first, else this half is moot) starts with `hasEFX = true` and names from a destroyed context.
- `SetReverbProperties` deletes and regenerates `efxEffect` without checking `alGenEffects`; a failure leaves reverb broken with only the final warning.
- Nit: a failed EFX setup logs only `EFX not available.`, the same as a missing extension.

## Approach
1. Check whether the backend can be created twice per process; if not, drop that half.
2. Make the state members of `OpenALBackend` (or reset it in the destructor); check `alGenEffects` in `SetReverbProperties`.

## Done when
Either a commit on `pr-openal-efx-state-reset` ready to push, or the task closed with the reason it is moot.
