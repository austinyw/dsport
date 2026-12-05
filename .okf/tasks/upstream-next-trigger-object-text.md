---
type: task
title: 'Upstream PR: NextTriggerObject in text-compiled triggers (dialogs, EvaluateString)'
description: 'GemRB handles NextTriggerObject only in ReadCondition (compiled BCS); triggers compiled from text (DLG state triggers, GemRB.EvaluateString) look it up as a trigger with no function, which logs "Unhandled trigger" and is false, so a dialog condition using it always fails.'
status: draft
task_state: done
priority: 3
size: S
depends_on: [/tasks/upstream-next-trigger-object.md]
touches: [gemrb-wt/pr-next-trigger-object-text, tools/gemrb_nto_bgee_test.py]
verify_none: no DS scenario covers it; the only in-scope file is a standalone upstream test tool (tools/gemrb_nto_bgee_test.py, runs a GemRB build on BG:EE), proven by its before/after runs in the task
tags: [gemrb, upstream, scripts, claude-only]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-01T12:00:00Z
---

# Upstream PR: NextTriggerObject in text-compiled triggers

**Upstream workflow (user decision, 2026-12-01):** do the change, test it, and commit it on `pr-<slug>` ready to push to `origin` (`austinyw/gemrb`), with the adversarial self-review in [GemRB upstream MR conventions](/reference/gemrb-upstream-mrs.md) ("Perfect commits"). Then set `needs-user`.

## Goal
`NextTriggerObject(O)` in a dialog state/transition trigger or in `EvaluateString` sets the Sender of the next trigger, as it does in BCS after [upstream-next-trigger-object](/tasks/upstream-next-trigger-object.md).

**Result (2026-12-03):** done. `pr-next-trigger-object-text` is one signed commit `4db9627b3` on `pr-next-trigger-object` 662f59446, demo-tested, clang-format and lint clean, `/code-review medium` run (one real finding fixed); issue and PR texts in `D:\Downloads\gemrb\pr-text\`. Push and PR: [upstream-next-trigger-object-text-submit](/tasks/upstream-next-trigger-object-text-submit.md).

## Context
- Found while doing upstream-next-trigger-object (2026-12-01). That fix adds `Trigger::senderObject`, set in `ParseBCS.cpp` `ReadCondition`. Text triggers go through `ParseText.cpp` (`GenerateTrigger`, and whatever builds a `Condition` from a trigger string for dialogs); `GameScript.cpp` lists `{ "nexttriggerobject", NULL, 0 }, // handled inline`, so there it reaches `Trigger::Evaluate` with no function and evaluates false.
- Start only after upstream-next-trigger-object is pushed (stack it on `pr-next-trigger-object` or wait for the merge). Check whether any shipped EE dialog uses NextTriggerObject before claiming it matters; if none does, say so in the PR or drop the task.

## Done when
A commit on `pr-next-trigger-object-text` with a demo-game test (see `tools/gemrb_next_trigger_object_test.py`) showing a text-compiled `NextTriggerObject(X) <trigger>` evaluated with X as the Sender.

## Reshaped (2026-12-02): open work task
Per the two-task shape in [GemRB upstream MR conventions](/reference/gemrb-upstream-mrs.md) ("Who does what", user decision 2026-12-02): this task does everything Claude can do, including the owed `/code-review medium` (unattended workers may now run it, at medium only); the push and PR are [upstream-next-trigger-object-text-submit](/tasks/upstream-next-trigger-object-text-submit.md). Any "for the user" steps above that are review or checks now belong here.
- No work done yet: do the whole task (Done when above), stacked on `pr-next-trigger-object`; first check whether any shipped EE dialog uses NextTriggerObject and drop the task if none does.
- build `pr-next-trigger-object-text` from current `upstream/master` with `tools/gemrb_build.py`, run the test; clang-format 17 on the changed lines (`D:\Downloads\gemrb\tools-cf17\clang_format\data\bin\clang-format.exe`, see the conventions); `/code-review medium` on the branch (commit first) and fix the real findings; `tools/upstream_check.py lint` exit 0; search open upstream issues/PRs for the same fix (`gh`); write the issue and PR texts to `D:\Downloads\gemrb\pr-text\issue-next-trigger-object-text.md` / `pr-next-trigger-object-text.md` (from the draft below, if any); then set this task `done`.

## Progress (2026-12-03)
- **Does it matter:** no EE data on this PC, but WeiDU compiles `TriggerOverride(O,T)` in .d files to `NextTriggerObject(O) T` in DLG triggers, and modders use it there (G3 forum thread "another issue with NextTriggerObject"); so dialog support is worth having.
- **Branch** `pr-next-trigger-object-text` (`D:\Downloads\gemrb\gemrb-wt\pr-next-trigger-object-text`), stacked on `pr-next-trigger-object` 662f59446 (its ids commit, from [upstream-next-trigger-object-ids](/tasks/upstream-next-trigger-object-ids.md)): signed `070b97a84 GameScript: handle NextTriggerObject in dialog conditions too`. The NextTriggerObject handling moves from `ReadCondition` into `Condition::AddTrigger(trigger, pendingObject)`, used by `ReadCondition` and `DLGImporter::GetCondition`. `EvaluateString` takes a single trigger, so NextTriggerObject has nothing to apply to there; left alone.
- **Needs the ids commit:** text compilation looks NextTriggerObject up by name and gets 0x4100 (gemtrig.ids), while the old `NextTriggerObjectID` held 0x40e0, so before 662f59446 the dialog path stayed unhandled even with this change.
- **Test** `tools/gemrb_next_trigger_object_text_test.py <install> <name>` (output `build/ntotexttest/<name>/run.log`): writes `ntodlg.dlg` with three state triggers and starts it from `ar0100.bcs` (`StartDialogOverride("NTODLG",Player1)`, area as owner). Parent build (`pr-next-trigger-object-install`): `Unhandled trigger code: 0x100 nexttriggerobject`, Range runs with Sender AR0100, "Could not find a proper state". With the fix: control `Range(Player1,1)` Sender AR0100 (false), the NoSuchObj state is false without running True(), `NextTriggerObject(Player1) Range(Player1,1)` runs with Sender PROTAGON and the dialog opens (DIALGWIN loaded).
- clang-format 17 on the changed lines: clean.
- **Review** (`/code-review medium`, 2026-12-03): fixed: a dialog trigger that fails to compile now clears a pending NextTriggerObject (it moved on to the next trigger). Not fixed, filed as [upstream-next-trigger-object-trailing](/tasks/upstream-next-trigger-object-trailing.md): a condition ending in NextTriggerObject drops it silently, and the "handled inline"/"handled when reading the condition" comments could name `Condition::AddTrigger`. `EvaluateString` with a lone NextTriggerObject stays unhandled (one trigger, nothing to apply to; said in the PR text).
- **Not done:** upstream issues/PRs not searched (`gh` was not permitted in this unattended session); the submit task should check before opening.

Reopened (user, 2026-12-05): not pushed until the bug and the fix are verified for real, per "Everything verified for real" in [GemRB upstream MR conventions](/reference/gemrb-upstream-mrs.md). Check the evidence above against it: reproduce on a stock setup through the shipped code path with the real trigger, show the fix on that same path (before and after), record both here, rebase onto current upstream/master and rerun `tools/upstream_check.py lint`. If it cannot be verified, set `needs-user` asking for what is missing, or close it.

Note (2026-12-05): its base PR #2616 is in review round 1 ([upstream-next-trigger-object-review](/tasks/upstream-next-trigger-object-review.md)); rebase onto that result before re-verifying.

## Verified for real (2026-12-05)
- **Shipped data uses it:** BG:EE (`C:\Steam\...\Baldur's Gate Enhanced Edition`, WeiDU.log lists no mods) has two dialogs with NextTriggerObject in a state trigger: DORNJ state 10 (`Exists("KRYLL") AreaCheck("AR5500") !Dead("KRYLL") Allegiance("KRYLL",NEUTRAL) NextTriggerObject("KRYLL") Detect([PC])`, strref 28416, sound DN51: Dorn turns on Kryll) and EDWINJ state 0 (`... OR(3) Global("KickDynaheirOut","GLOBAL",1) Global("FindDynaheir","GLOBAL",2) NextTriggerObject("dynaheir") NumTimesTalkedTo(0)`; per IESDP NextTriggerObject does not count in the OR, as `Condition::AddTrigger` does). BG2:EE, IWD:EE and PST:EE dialogs have none. This replaces "no EE data on this PC" above.
- **Real path:** `tools/gemrb_nto_bgee_test.py <install> <name>` runs a GemRB build on that install (only read) with `GameType=bgee`. Its own `bg2/Start.py` makes a new game with IMOEN and DORN (set to EA PC, as party members are), moves them to AR5500 and creates KRYLL there; from then on it is the shipped game: KRYLL.bcs sees the party, starts its cutscene, Dorn runs `StartDialogOverride` on DORNJ. Setup traps are in [GemRB upstream MR conventions](/reference/gemrb-upstream-mrs.md) ("Driving a GemRB build on a stock EE install").
- **Before** (#2616 head `93a1d54c8`, `pr-next-trigger-object-install`): `Unhandled trigger code: 0xe0 nexttriggerobject(o:object*)`, `Could not find a proper state`; the conversation never opens.
- **After** (`1233c12ae` on 93a1d54c8, then again on the rebase `4283f9a7e`): `detect(o:object*) (Sender: KRYLL / Kryll)`, the dialog window (GUIW10) opens and DN51 plays (state 10's line).
- **Rebase:** the stack was rebased onto upstream/master `e4bb74900` (#2616's two commits as `99b07a4b6` + `0736b27b6`, text `4283f9a7e`, all signed); the header conflict (`TF_*` flags became an enum in #2616) kept the enum with the "handled in Condition::AddTrigger" comment. `upstream_check.py lint` exit 0 (before the rebase it flagged a stale base: #2608 changed ParseBCS.cpp); clang-format 17 clean on the changed lines. Commit message now cites the BG:EE test. Issue and PR drafts in `D:\Downloads\gemrb\pr-text\` rewritten around DORNJ.
- **Not redone:** `/code-review medium` (done 2026-12-03; the rebase changed only a comment line in the conflict). The upstream issue/PR search with `gh` is still for the submit task.
- **Still open, for the submit task:** #2616 is in review round 1 (keep-false vs honour TF_NEGATE, [upstream-next-trigger-object-review](/tasks/upstream-next-trigger-object-review.md)); after it merges, rebase the text commit onto upstream/master and rerun the BG:EE test (step 0 of [the submit task](/tasks/upstream-next-trigger-object-text-submit.md)).
