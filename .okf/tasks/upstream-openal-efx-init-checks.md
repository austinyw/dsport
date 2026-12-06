---
type: task
title: 'Upstream PR: OpenAL EFX init misses filter errors and unchecked function pointers'
description: 'OpenALBackend EFX init checks `AL_NO_ERROR != AL_NO_ERROR` after alGenFilters (always false) and never checks the alFilteri/alFilterf calls, so a failure leaves a pending AL error and hasEFX true; it also calls alFilteri/alFilterf/alEffect*/aux-slot pointers it never null-checks.'
status: draft
task_state: rejected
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

## Outcome (2026-12-05)
- **Branch** `pr-openal-efx-init-checks` in `D:\Downloads\gemrb\gemrb-wt\pr-openal-efx-init-checks`, on upstream master 722720dd5 (already has #2592's `9f75fdc64`), three signed commits ready to push to `origin`:
  1. `OpenALBackend::InitEFX: check the low-pass filter setup for errors`: `alGetError()` instead of `AL_NO_ERROR` after `alGenFilters`, and a check after the `alFilteri`/`alFilterf` calls.
  2. `OpenALBackend::InitEFX: require every EFX function it calls`: the null check covers all 13 pointers (was 6).
  3. `OpenALBackend::InitEFX: free the EFX objects when setup fails` (from the review): a static `DeleteEFXObjects()` deletes the nonzero slot/effect/filter names and clears the error (an invalid name raises one); called before each return after an allocation. Before commit 1 a filter failure set `hasEFX` and the destructor freed them, so commit 1 alone would have added a leak.
- **Tested** (demo game, OpenAL Soft 1.22.2 wave writer via `ALSOFT_CONF`, 440 Hz WAV as `demo/music/MX0100/MX0100A.wav`, 15 s, scratch script `build/efxprobe.py` in this worktree, not committed): normal: no `EFX not available`, music plays (peak 32744); `excludefx=eaxreverb,reverb`: OpenAL Soft reports `Effect type 0x0001 not supported`, GemRB logs `EFX not available.` and the music plays; rerun with all three commits: same results, and the reverb failure path (which now runs `DeleteEFXObjects`) raises no further OpenAL error. The filter-failure path itself cannot be forced with OpenAL Soft (lowpass is always supported, `excludefx` covers effects only), and no implementation without the function pointers was at hand.
- **Checks:** unit tests (`--only test`): 280 passed, 2 known VFS failures, 0 new. clang-format 17 on the changed lines: no replacements. `git diff --check` clean. `upstream_check.py lint`: 0 findings.
- **Review** (`/code-review medium` of the GemRB worktree): 1 nit in new code (the leak, fixed by commit 3), 1 nit (failure reason not logged) and 2 pre-existing (file-static EFX state, unchecked `alGenEffects` in `SetReverbProperties`), filed as proposed [upstream-openal-efx-state-reset](/tasks/upstream-openal-efx-state-reset.md). `gh search`: no existing upstream issue or PR on this.
- **Texts:** `D:\Downloads\gemrb\pr-text\issue-openal-efx-init-checks.md` (open first), `pr-openal-efx-init-checks.md` (`Fixes #<issue>`). Push and open: [upstream-openal-efx-init-checks-submit](/tasks/upstream-openal-efx-init-checks-submit.md) (needs-user).

Reopened (user, 2026-12-05): not pushed until the bug and the fix are verified for real, per "Everything verified for real" in [GemRB upstream MR conventions](/reference/gemrb-upstream-mrs.md). Check the evidence above against it: reproduce on a stock setup through the shipped code path with the real trigger, show the fix on that same path (before and after), record both here, rebase onto current upstream/master and rerun `tools/upstream_check.py lint`. If it cannot be verified, set `needs-user` asking for what is missing, or close it.

## Verification attempt (2026-12-05): no real trigger found
- **Rebased** `pr-openal-efx-init-checks` onto upstream/master e4bb74900 (8 new commits, none in `OpenALAudio`); the three commits are now a0c808778, aa6a00d4f, a0534c916, all signed (`G`). `upstream_check.py lint`: 0 findings. Not rebuilt (no upstream change in the plugin).
- **Implementations on this PC:** the bundled OpenAL Soft (1.22.2) and the Creative OpenAL router in `C:\Windows\System32\OpenAL32.dll` (6.14.0357.24) with `wrap_oal.dll`, the common Creative redistributable that many games install.
- **OpenAL Soft:** has all 13 functions, and the low-pass filter setup cannot fail (`excludefx` covers effects only); with the fixed build GemRB logs no `EFX not available` (as in the earlier run).
- **Creative router, through the real path:** the fixed build run with its own `OpenAL32.dll` renamed away (so the system router loads, then restored) logs `[OpenAL]: EFX not available.` A ctypes replay of `InitEFX`'s calls against the router (`build/efxsteps.py` in this worktree, not committed) shows why: device `Generic Software Compatibility Mode`, `ALC_EXT_EFX` present, all 13 function pointers non-null, but `ALC_MAX_AUXILIARY_SENDS` = 1, so `InitEFX` returns at `auxSends < 2` before any changed line. Even past that, every call (slot, reverb effect, filter, `alFilteri`/`alFilterf`) returns `AL_NO_ERROR`, so the fixed and unfixed code behave the same there.
- **Result:** neither the always-false `AL_NO_ERROR != AL_NO_ERROR` check, the unchecked filter calls nor the missing null checks can be triggered by any implementation available here. Under "Everything verified for real" this is no PR yet.

**Question for the user:** close this (and [upstream-openal-efx-init-checks-submit](/tasks/upstream-openal-efx-init-checks-submit.md)) as unverifiable, or name an OpenAL implementation/device where the EFX low-pass filter setup fails or an EFX function is missing while `ALC_EXT_EFX` and 2+ aux sends are reported (e.g. a hardware Creative device, Apple's or a console implementation), so it can be reproduced before and after. Recommendation: close; the typo is real but no known implementation reaches it.

## Closed (user, 2026-12-06)
Rejected: no OpenAL implementation available reaches the changed code, so no PR. [upstream-openal-efx-init-checks-submit](/tasks/upstream-openal-efx-init-checks-submit.md) is closed too; branch `pr-openal-efx-init-checks` is left unpushed.
