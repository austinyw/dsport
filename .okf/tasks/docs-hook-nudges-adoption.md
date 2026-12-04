---
type: task
title: 'Count how often organic worker runs follow the guard doc nudges'
description: 'After a week of worker runs, count hook_additional_context nudges in transcripts and how many were followed by a Read of the named page; tune the wording if most are ignored.'
status: draft
task_state: done
priority: 4
size: S
depends_on: [/tasks/docs-hook-nudges-verify.md]
touches: [tools/hooks/claude_guard.py]
tags: [workflow, docs, hooks, audit, claude-only]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-04T13:00:00Z
---

# Count how often organic worker runs follow the guard doc nudges

**Opened (docs-hook-nudges-verify, 2026-12-04):** the live check showed both nudges arrive and can be followed, but no worker run had hit one on its own yet (0 attachments in transcripts since the merge).

## Approach
1. Once workers have run for a while (about 20 or more sessions after 2026-12-04), scan `~/.claude/projects/D--Downloads-gemrb-dsport*/*.jsonl` for lines with `"type": "hook_additional_context"` whose `content` holds `GemRB bundle page for this area` or `Known pitfall that may match this failure`. Skip session be2ecb94 (the verify run that set them off on purpose).
2. For each one, check the next 5 assistant tool calls for a Read / Grep of the named page or `pitfalls.md` line.
3. Record the counts (fired, followed) per nudge kind here. If fewer than half are followed, make the wording firmer (for example "Read X before the C++") or tighten `AREA_PAGES` / `CORE_FILES` where the page did not fit the file.
4. Also check whether a run ever cut its `FAIL` lines with `| Select-Object -Last N` so the nudge could not fire (see the verify task's result). If that happens, either tell workers in the prompt to keep the FAIL lines or have the hook rerun `kb` on the harness report under `build/harness/runs/`.

## Done when
- Counts are recorded and any wording or mapping change they call for is made, with `claude_guard.py --selftest` passing.

## Result (2026-12-04)
Scanned the 22 dsport transcripts modified on 2026-12-04 (skipping be2ecb94, this session, and the session that wrote this task text).
- **Source-area nudge**: fired 4 times, all in one session (d145ea9a, sprite3d-gear-colours): effects-and-opcodes.md twice (once from `plugins/FXOpcodes`, once from `core/EffectQueue.cpp`), architecture/overview.md, scriptable-hierarchy.md. Followed (Read of the named bundle page within the next 5 tool calls): **0 of 4**. The secondary hint was followed once: the next-but-one call grepped `gemrb-facts.md`.
- **Pitfall nudge**: fired 0 times (no failing harness/build run in the window).
- **FAIL lines cut off**: no run piped `harness.py` / `build_game.py` / `build_ds2.py` output through `Select-Object -Last N`; runs redirect to a log (`> build/x.log 2>&1`), which `redirected_tail` already reads. No change needed.

Changes in `tools/hooks/claude_guard.py`:
- Wording is firmer and leads with the action: "Before reading more of this C++: Grep gemrb-facts.md ..., then Read the GemRB bundle page for this area: ...".
- The once-per-session key is now the bundle page, not the folder, so FXOpcodes and core/Effect* no longer nudge twice for the same page (selftest case added). `--selftest` passes.

The sample is one session, so it says little; the follow-up `docs-hook-nudges-recount` measures again after the wording change.