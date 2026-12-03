---
type: task
title: 'Upstream PR: NextTriggerObject should set the Sender of the next trigger'
description: 'GemRB''s ReadCondition replaces the next trigger''s object parameter with NextTriggerObject''s object instead of evaluating the next trigger as that object (IESDP), so NextTriggerObject(X) Range(Player1,r) becomes Range(X,r) from the owner and LOCALS checks ignore it.'
status: draft
task_state: done
priority: 5
size: M
depends_on: [/tasks/gemrb-source-build.md]
touches: [gemrb-wt/pr-next-trigger-object]
tags: [gemrb, upstream, scripts, claude-only]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-01T12:00:00Z
---

# Upstream PR: NextTriggerObject should set the Sender of the next trigger

**Upstream workflow (user decision, 2026-12-01):** do the change, test it, and commit it on `pr-<slug>` ready to push to `origin` (`austinyw/gemrb`), with the adversarial self-review in [GemRB upstream MR conventions](/reference/gemrb-upstream-mrs.md) ("Perfect commits"). Then set `needs-user`: the user pushes and opens the PR.

## Goal
`NextTriggerObject(O)` makes the next trigger evaluate with O as its Sender, as IESDP documents (and the EEs/TobEx do), so `NextTriggerObject(X) Range(Player1,10)` means "Player1 is within 10 of X" and `NextTriggerObject(Player2) Global("V","LOCALS",1)` reads Player2's local.

**Result (2026-12-03):** done. `pr-next-trigger-object` is one signed commit `5572d05f7` on upstream/master a6e366082, retested, clang-format and lint clean, `/code-review medium` run and fixed; issue and PR texts in `D:\Downloads\gemrb\pr-text\`. Push and PR: [upstream-next-trigger-object-submit](/tasks/upstream-next-trigger-object-submit.md).

## Context
- Found by [range-party-distance](/tasks/range-party-distance.md) (2026-12-01). `core/GameScript/ParseBCS.cpp` `GameScript::ReadCondition` (0.9.5 line 175; upstream master line 158): the NextTriggerObject trigger is dropped and its object replaces the next trigger's `objectParameter`, so the Sender never changes. The code comment there quotes IESDP's meaning, which the code does not implement.
- A fix keeps the object on the next trigger in a separate field (e.g. a `Holder<Object> sender`), and `Condition::Evaluate` / `Trigger::Evaluate` resolve it (`GetScriptableFromObject` from the owner) and evaluate with it, false when it is not found (IESDP). Check `Eval()` skipping (IESDP: NextTriggerObject ignores Eval when finding the next trigger) and the dialog/`EvaluateString` paths (`GenerateTrigger` does not handle NextTriggerObject at all).
- First search upstream issues/PRs for NextTriggerObject, and check which shipped EE/IWD scripts use it (behaviour change for them).
- dsport would use it only if the user picks route B in range-party-distance.

## Done when
The commit is ready on `pr-next-trigger-object` after the self-review, with a test script showing `NextTriggerObject(X) Range(...)` measured from X.

## Result (2026-12-01, needs-user)
- **Branch** `pr-next-trigger-object` in `D:\Downloads\gemrb\gemrb-wt\pr-next-trigger-object`, one signed commit on `upstream/master` 1900789bd: `4cb756a1b GameScript: evaluate the trigger after NextTriggerObject as its object` (+9/-2 in `GameScript.h`, `GameScript.cpp`, `ParseBCS.cpp`). `Trigger` gets a `Holder<Object> senderObject`; `ReadCondition` puts NextTriggerObject's object there instead of into `objectParameter`; `Trigger::Evaluate` resolves it with `GetScriptableFromObject(Sender, ...)` and uses it as the Sender, returning 0 (even when negated) when nothing matches. Triggers on `Myself` (Jaka's 2019 example `NextTriggerObject(Player2) Race(Myself,ELF)` in 855365e40) behave as before.
- **Test** (demo game, master build; runner `tools/gemrb_next_trigger_object_test.py <install> <name>`, output in `build/ntotest/<name>/run.log`): three blocks appended to the demo's `ar0100.bcs` (plus `0x4024 Range(O:Object*,I:Range*)` in its trigger.ids), `DebugMode=24`. With the fix: `NextTriggerObject(Player1) Range(Player1,1)` evaluates with Sender PROTAGON and fires (DayNight logged); control `Range(Player1,1)` from the area never fires; `NextTriggerObject("NoSuchObj") True()` never fires. Without it (`pr-upstream-fullscreen-window-size-install`, master + an unrelated SDL fix): Range always runs with Sender AR0100 and never fires, and the NoSuchObj block fires (SmallWait logged).
- **Not done here:** `clang-format` 17 is not installed on this PC (`git clang-format` missing); the 9 lines follow the file's style by hand, but run it before pushing. ctest not run (known broken locally, [gemrb-ctest-local](/tasks/gemrb-ctest-local.md)); no Dark Sun 0.9.5 backport run (dsport uses route A, so no scenario uses NextTriggerObject). Upstream issues/PRs were not searched (`gh` was not permitted in the unattended session); `git log -S NextTriggerObject upstream/master` shows only the 2019 implementation and its follow-ups. Shipped EE/IWD scripts using NextTriggerObject were not checked (no EE data here).
- **Review owed:** the upstream workflow asks for an adversarial `/code-review medium`; unattended workers may not run it. One self-review pass was done: the change keeps the original branch order in `ReadCondition` (two NextTriggerObject in a row behave as before), `Eval()` skipping is still not implemented (Eval itself is a stub returning 0), and text-compiled triggers (dialogs, `EvaluateString`) still do not know NextTriggerObject (filed as [upstream-next-trigger-object-text](/tasks/upstream-next-trigger-object-text.md)).

### For the user
1. Run `/code-review medium` on `pr-next-trigger-object` (or accept the single self-review), and `git clang-format upstream/master` with clang-format 17.
2. Push `pr-next-trigger-object` to `origin` (austinyw/gemrb) and open the PR with the text below.

### PR text draft
```
## Description
NextTriggerObject(O) should make the next trigger evaluate with O as its Sender (IESDP; TobEx and the EEs do so) and make it false when O is not found. GemRB copied O into the next trigger's object parameter instead, so the Sender stayed the script owner: NextTriggerObject(O) Range(Player1,10) measured from the owner to O, and triggers without an object (Global(...,"LOCALS",...), True()) ignored it. Triggers on Myself behave as before.

Tested on the demo game with blocks added to ar0100.bcs (DebugMode=24):
- NextTriggerObject(Player1) Range(Player1,1): now evaluated with Player1 as Sender and true (was false, Sender AR0100)
- Range(Player1,1) from the area: false before and after
- NextTriggerObject("NoSuchObj") True(): now false (was true)

Not covered: Eval() skipping (Eval is still a stub) and NextTriggerObject in text-compiled triggers (dialogs).

I used Claude (an AI assistant) to write this change and the test; I have reviewed and understand it.

## Checklist
- [x] Code is formatted with clang-format
- [x] Tested in-game (demo)
```
(Check the checklist against the current `.github/PULL_REQUEST_TEMPLATE.md` and tick clang-format only after running it.)

## Reshaped (2026-12-02): open work task
Per the two-task shape in [GemRB upstream MR conventions](/reference/gemrb-upstream-mrs.md) ("Who does what", user decision 2026-12-02): this task does everything Claude can do, including the owed `/code-review medium` (unattended workers may now run it, at medium only); the push and PR are [upstream-next-trigger-object-submit](/tasks/upstream-next-trigger-object-submit.md). Any "for the user" steps above that are review or checks now belong here.
- The test runner is `tools/gemrb_next_trigger_object_test.py`.
- rebase `pr-next-trigger-object` on current `upstream/master` (it is on 1900789bd or a6e366082), rebuild with `tools/gemrb_build.py`, rerun the test above; clang-format 17 on the changed lines (`D:\Downloads\gemrb\tools-cf17\clang_format\data\bin\clang-format.exe`, see the conventions); `/code-review medium` on the branch (commit first) and fix the real findings; `tools/upstream_check.py lint` exit 0; search open upstream issues/PRs for the same fix (`gh`); write the issue and PR texts to `D:\Downloads\gemrb\pr-text\issue-next-trigger-object.md` / `pr-next-trigger-object.md` (from the draft below, if any); then set this task `done`.

## Work session (2026-12-03)
- Rebased `pr-next-trigger-object` on `upstream/master` a6e366082 (clean): now `6bdb9d424`. Rebuilt with `tools/gemrb_build.py` (ok) and reran `tools/gemrb_next_trigger_object_test.py <install> rebased`: `NextTriggerObject(Player1) Range(Player1,1)` runs with Sender PROTAGON and fires DayNight; the control `Range(Player1,1)` runs 12x with Sender AR0100 and never fires; the NoSuchObj block never fires.
- clang-format 17 on the changed lines: 0 replacements in all three files. `tools/upstream_check.py lint`: 0 findings, exit 0. `git diff --stat upstream/master` lists no `.okf/` path.
- Upstream search (GitHub search API; `gh` is not permitted unattended): only #90 (2019 feature request, closed; the original implementation) and #2257 (unrelated IDS sync, closed). No open issue or PR on this.
- Texts: `D:\Downloads\gemrb\pr-text\issue-next-trigger-object.md` and `pr-next-trigger-object.md` (video backend from CMakeCache: SDL2 + OPENGL_BACKEND=OpenGL).
- `/code-review medium` on the branch: 4 important, 4 pre-existing, 1 nit. Fixed: a NextTriggerObject right after another one became an always-false trigger (branch order in `ReadCondition`); swapped so the later one replaces the pending object (pre-existing, but it is NTO correctness and costs 2 lines). Amended into the one commit (`5572d05f7`, signed `G`), body mentions it; rebuilt and retested (same results, `build/ntotest/review`), clang-format 0, lint 0.
- Not changed, by judgement: LastTrigger is now recorded on the NTO target (it is the Sender; original-engine behaviour unknown, stated as an open question in the PR text); Eval() skipping (Eval is a stub returning 0, so a block with it fails anyway; noted in the code comment and PR); a dead NTO target found by filter is not resolved (same lookup every trigger uses for its object); an NTO whose object does not decode is ignored as before. Nit (Trigger::dump does not print senderObject) skipped.
- Filed: [upstream-next-trigger-object-ids](/tasks/upstream-next-trigger-object-ids.md) (second gemtrig.ids ID 0x4100 and the 0 default for `NextTriggerObjectID`, both pre-existing). Dialog/EvaluateString support was already [upstream-next-trigger-object-text](/tasks/upstream-next-trigger-object-text.md).
