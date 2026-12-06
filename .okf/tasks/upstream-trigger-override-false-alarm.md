---
type: task
title: 'Upstream PR: false "overrides existing trigger" for identical object triggers'
description: 'SetupOverrideTriggers compares the base trigger''s flags (which include TF_HAS_OBJECT) with the override''s flags before TF_HAS_OBJECT is added, so a trigger with an object parameter that trigger.ids and gemtrig.ids define identically logs a bogus "X overrides existing trigger N X".'
status: draft
task_state: rejected
priority: 8
size: S
depends_on: [/tasks/gemrb-source-build.md]
touches: [gemrb-wt/pr-trigger-override-flags]
tags: [gemrb, upstream, scripts, ids, claude-only]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-01T06:00:00Z
---

# Upstream PR: false "overrides existing trigger" for identical object triggers

**Upstream workflow (user decision, 2026-12-01):** do the change, test it, and commit it on `pr-<slug>` ready to push to `origin` (`austinyw/gemrb`), with the adversarial self-review in [GemRB upstream MR conventions](/reference/gemrb-upstream-mrs.md) ("Perfect commits"). Then set `needs-user`: the user pushes and opens the PR.

## Goal
GemRB logs an override only when the trigger at that code actually changes.

## Context
- Found by [hplost-trigger-id-clash](/tasks/hplost-trigger-id-clash.md) (2026-12-01): after our trigger.ids put HPLost/GT/LT at gemtrig.ids' own 0x4117-0x4119, every run logs `hplost(o:object*,i:hit points*) overrides existing trigger 16663 hplost(o:object*,i:hit points*)` (and GT/LT).
- Cause: `core/GameScript/GameScript.cpp` `SetupOverrideTriggers` computes `tf = poi->Flags | (wasCondition ? TF_CONDITION : 0)` and tests `triggerflags[i] != tf`, but the base loader (around line 1424) already OR-ed `TF_HAS_OBJECT` into `triggerflags[i]` for names containing `o:`; the override path adds it only after the comparison (line ~1633). The actions path (`SetupOverrideActions`) masks with `AF_FILE_MASK`, so check whether it has the same problem with `AF_HAS_OBJECT`.
- Fix: add `TF_HAS_OBJECT` to `tf` before the comparison when `trName` contains `o:`. Harmless today (same function), only log noise; our harness ignores same-name lines (`RE_ID_CLASH` in `tools/harness.py`).
- Work in a worktree of `..\gemrb` from upstream master; check master first.

## Done when
The commit is ready on `pr-trigger-override-flags` after the self-review, and a run with our trigger.ids logs no same-name override line.

## Reshaped (2026-12-02): open work task
Per the two-task shape in [GemRB upstream MR conventions](/reference/gemrb-upstream-mrs.md) ("Who does what", user decision 2026-12-02): this task does everything Claude can do, including the owed `/code-review medium` (unattended workers may now run it, at medium only); the push and PR are [upstream-trigger-override-false-alarm-submit](/tasks/upstream-trigger-override-false-alarm-submit.md). Any "for the user" steps above that are review or checks now belong here.
- No work done yet: do the whole task (Done when above) from current `upstream/master`.
- build `pr-trigger-override-flags` from current `upstream/master` with `tools/gemrb_build.py`, run the test; clang-format 17 on the changed lines (`D:\Downloads\gemrb\tools-cf17\clang_format\data\bin\clang-format.exe`, see the conventions); `/code-review medium` on the branch (commit first) and fix the real findings; `tools/upstream_check.py lint` exit 0; search open upstream issues/PRs for the same fix (`gh`); write the issue and PR texts to `D:\Downloads\gemrb\pr-text\issue-trigger-override-flags.md` / `pr-trigger-override-flags.md` (from the draft below, if any); then set this task `done`.

## Result (2026-12-05)
- Branch `pr-trigger-override-flags` (worktree `D:\Downloads\gemrb\gemrb-wt\pr-trigger-override-flags`), one signed commit `325c43b0d` on `upstream/master` 722720dd5: `tf |= TF_HAS_OBJECT` moves before the comparison. Ready to push; texts in `D:\Downloads\gemrb\pr-text\issue-trigger-override-flags.md` / `pr-trigger-override-flags.md`.
- Repro on a stock setup: the demo's own `NextTriggerObject` (0x40e0, same in both files) does not trigger the log, because its `Function` is NULL and the check needs `triggers[i]`. Adding `0x4117 HPLost(O:Object*,I:Hit Points*)` to the demo's `trigger.ids` does: master (`pr-upstream-savegame-preview-null-install`) logs `hplost(...) overrides existing trigger 16663 hplost(...)`, the branch logs nothing; a real override (`0x4117 HP(...)`) still logs. Driven with `tools/gemrb_fullscreen_probe.py <install> 800x600 0` (hidden desktop; log in `build/fsprobe/run.log`), the installs' `trigger.ids` restored after.
- Actions: not affected (`AF_HAS_OBJECT` is outside `AF_FILE_MASK`).
- Unit tests: 280 pass, 2 known VFS failures. clang-format 17 clean; `upstream_check.py lint` 0 findings; no open upstream issue/PR found.
- `/code-review medium`: no finding in the change. Pre-existing: a gemtrig alias for an already set trigger never reaches `triggersTable` (filed [upstream-gemtrig-alias-symbol](/tasks/upstream-gemtrig-alias-symbol.md), proposed); the override log can name itself when only the 0x4000 bit differs (cosmetic, not filed); `find("o:")` could match a label (nit, no real IDS entry does).

Reopened (user, 2026-12-05): not pushed until the bug and the fix are verified for real, per "Everything verified for real" in [GemRB upstream MR conventions](/reference/gemrb-upstream-mrs.md). Check the evidence above against it: reproduce on a stock setup through the shipped code path with the real trigger, show the fix on that same path (before and after), record both here, rebase onto current upstream/master and rerun `tools/upstream_check.py lint`. If it cannot be verified, set `needs-user` asking for what is missing, or close it.

## Real-verification check (2026-12-05): no stock game hits it
The earlier repro added `0x4117 HPLost(...)` to the demo's `trigger.ids`: a changed IDS file, not a stock setup, so it does not meet "Everything verified for real". Checked every installed game's own `trigger.ids` (KEY/BIFF or override, extracted with a throwaway reader) against the `gemtrig.ids` GemRB loads for its game type, listing object triggers at the same ID:
- BG:EE, BG2:EE: `unhardcoded/bgee` and `bg2ee/gemtrig.ids` are empty, so nothing is merged. (BG:EE's `trigger.ids` does carry `OpenState`, `NumItems*`, `IsOverMe` identically to `bg1/gemtrig.ids`, but that file is only for the original BG1 game type, whose `trigger.ids` lacks them; original BG1 is not installed here.)
- IWD (GOG Complete, `iwd`/`how` -> `shared`), IWD2 (`iwd2`): no ID shared with an object trigger.
- IWD:EE (no GemRB game type; as `iwd` it would use `shared`): only `0x40e0 NextTriggerObject` is identical, and its `Function` is NULL, so it is never logged. The other ten shared IDs (0x40ff-0x410c) differ by name: real overrides, rightly logged.
- PST:EE: `pst/gemtrig.ids` has no object trigger.
So the false log needs a `trigger.ids` that copies a GemRB-only object trigger at the same ID, which only mods do (our Dark Sun `trigger.ids`). The code change itself is unchanged and still right; it is log noise only.
Done meanwhile: rebased `pr-trigger-override-flags` onto current `upstream/master` (`49376256e`, signed); `upstream_check.py lint` 0 findings.

**Question for the user:** per the verify-for-real rule there is no stock repro, so: (a) close this task and the `-submit` task (no PR), or (b) is a mod's `trigger.ids` (a real file a player can install, e.g. our Dark Sun port) acceptable as the real trigger for this PR? An original BG1 install would not help (its `trigger.ids` lacks these triggers).

## Closed (user, 2026-12-06)
Rejected: no stock game hits it (only a mod's trigger.ids), so no PR. [upstream-trigger-override-false-alarm-submit](/tasks/upstream-trigger-override-false-alarm-submit.md) is closed too; branch `pr-trigger-override-flags` is left unpushed.
