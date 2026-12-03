---
type: task
title: 'Upstream PR: GenerateAction matches the last action.ids entry for a string without "("'
description: 'ParseText.cpp GenerateAction: find_first_of("(") + 1 wraps npos to 0, the assert(len != npos) never fires, and FindString with a 0-length key returns the last action (strnicmp with count 0).'
status: draft
task_state: done
priority: 6
size: XS
depends_on: [/tasks/upstream-text-trigger-negate-no-paren.md]
touches: [gemrb-wt/pr-text-action-no-paren]
tags: [gemrb, upstream, scripts, claude-only]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-03T20:00:00Z
---

# Upstream PR: text action without "(" matches the last action

## Goal
`GenerateAction` (`gemrb/core/GameScript/ParseText.cpp` ~499 on upstream/master a6e366082) rejects an action string with no `(` ("Invalid scripting action") instead of looking it up with a 0-length key.

## Context
Found while fixing [upstream-text-trigger-negate-no-paren](/tasks/upstream-text-trigger-negate-no-paren.md) (2026-12-03). `auto len = actionString.find_first_of('(') + 1;` is 0 when there is no `(`, so `assert(len != std::string::npos)` cannot fire; `FindString(StringView(data, 0))` then returns the last entry of the override/actions table (`strnicmp(..., 0) == 0`), and the string is parsed against that action's signature. First check whether it is reachable at all (`GemRB.ExecuteString`, dialog actions, `GenerateActionDirect` callers) and what it does in the demo, with `tools/gemrb_text_trigger_id_test.py` adapted to `ExecuteString`. If it only ends in a parse error, it may not be worth a PR: then set the task done with that finding. Same upstream workflow as the trigger fix (own `pr-<slug>` worktree, review, lint, texts, `-submit` task); could join the trigger PR if that one is still unpushed and the user agrees.

## Result (2026-12-03)
- **Reachable and a crash**, not only a parse error. The 0-length key matches the last entry of GemRB's own `gemact.ids` (searched before action.ids; `IDSImporter::FindString` scans from the end). shared/bg1: `ForceSpellPointRES(...)`: "Malformed scripting action", harmless. **bgee/bg2ee: `AdvanceTime(I:Seconds*)`**: its leading `a` takes GenerateActionCore's action-parameter case, whose copy loop has no end check, so it runs past the string: release build 0xC0000005, STL-hardened 0xC0000409. 0.9.5 (`gemrb-wt\ship`) has the same code and table.
- **Branch** `pr-text-action-no-paren` (`D:\Downloads\gemrb\gemrb-wt\pr-text-action-no-paren`), own branch on upstream/master cd2140f1a (not stacked on the unpushed trigger PR): signed `78453fa59` `GenerateAction: reject action strings without a (`; the dead assert is gone. clang-format 17 and lint clean.
- **Test** `tools/gemrb_text_action_test.py <install> <name> [strings] [ids:<line>] [gemact:<game>]` (GemRB.ExecuteString on Player1 from the demo's Game.py, a round after EnterGame; output `build/textacttest/<name>/run.log`). Before (`gemact:bg2ee smallwait`): crash on hardened `pr-text-trigger-negate-no-paren-install` and release `pr-havespellres-marked-install`; control `SmallWait(1)` fine. After (`pr-text-action-no-paren-install`, bg2ee and demo tables): "Invalid scripting action" for `smallwait` / `daynight`, `SmallWait(1)` compiles, alive after 15 s. Pitfall: Python's prints are lost when GemRB aborts, so run the control and the bad string in separate runs to see which crashed.
- Unit tests: 280 passed, the 2 known VFS failures, 0 new.
- Texts: `D:\Downloads\gemrb\pr-text\issue-text-action-no-paren.md`, `pr-text-action-no-paren.md`. Push: [upstream-text-action-no-paren-submit](/tasks/upstream-text-action-no-paren-submit.md).
- `/code-review medium` on the branch: no findings in the change. Pre-existing: GenerateTrigger's no-"(" case (already fixed on the unpushed `pr-text-trigger-negate-no-paren`); the `a` and `p` parameter cases running past the string (both in the task below); `assert(action)` in `Actor::ForceOverrideAction` and no null check in `EscapeAreaCore`: not filed, their strings are built by the engine with a "(" and a known name, so a bad string cannot reach them.
- Filed: [upstream-text-action-param-overrun](/tasks/upstream-text-action-param-overrun.md): the same copy loop over-reads for an unclosed `ActionOverride(Player1,SmallWait(1)` (seen in the log as heap bytes), a separate fix.
