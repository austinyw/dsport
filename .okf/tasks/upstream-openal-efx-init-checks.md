---
type: task
title: 'Upstream PR: OpenAL EFX init misses filter errors and unchecked function pointers'
description: 'OpenALBackend EFX init checks `AL_NO_ERROR != AL_NO_ERROR` after alGenFilters (always false) and never checks the alFilteri/alFilterf calls, so a failure leaves a pending AL error and hasEFX true; it also calls alFilteri/alFilterf/alEffect*/aux-slot pointers it never null-checks.'
status: draft
task_state: open
priority: 8
size: S
depends_on: [/tasks/upstream-openal-sticky-reverb-error.md]
touches: [gemrb-wt/pr-openal-efx-init-checks]
tags: [gemrb, upstream, audio, openal, claude-only]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-02T23:30:00Z
---

# Upstream PR: OpenAL EFX init misses filter errors

**Upstream workflow (user decision, 2026-12-01):** as in [GemRB upstream MR conventions](/reference/gemrb-upstream-mrs.md): change, test, commit on `pr-<slug>`, `/code-review medium`, `tools/upstream_check.py lint` exit 0, issue + PR text in `D:\Downloads\gemrb\pr-text\`, then `needs-user`.

## Goal
EFX init notices every failure it can cause, leaves no AL error pending, and never calls a null EFX function pointer.

## Context
- Found by `/code-review medium` of [upstream-openal-sticky-reverb-error](/tasks/upstream-openal-sticky-reverb-error.md) (2026-12-02), on master a6e366082, `gemrb/plugins/OpenALAudio/OpenALAudio.cpp`:
  - ~519: `if (AL_NO_ERROR != AL_NO_ERROR || !alIsFilter(efxLowPassFilter))`: the first test is always false; should be `alGetError()`.
  - The `alFilteri`/`alFilterf` calls after it are not checked before `hasEFX` is set; a failure is then reported by the next checked call (same class of bug as the source task).
  - ~501: the null check covers alGenEffects, alDeleteEffects, alIsEffect, alGenFilters, alDeleteFilters, alIsFilter only; alFilteri, alFilterf, alEffecti, alEffectf and the aux-slot functions are called without one.
- Low impact with OpenAL Soft (has all of them); matters for other implementations. Depends on the source task only so both PRs don't touch the same file at once; rebase on whatever upstream merged.

## Approach
1. Fix the check, check after the filter setup, extend the null check. Keep it one commit (or two: error checks / null checks).
2. Test: demo on OpenAL Soft still logs no `EFX not available` and reverb works; force a failure (e.g. `excludefx=lowpass` if OpenAL Soft supports it) and check EFX is disabled cleanly and music plays.

## Done when
A commit on `pr-openal-efx-init-checks` is ready to push; `task_state: needs-user`.
