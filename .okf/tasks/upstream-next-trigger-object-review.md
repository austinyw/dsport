---
type: task
title: 'Upstream #2616 review: should NextTriggerObject also take TF_NEGATE into account?'
description: 'lynx (2026-12-05, inline at GameScript.cpp:2096) asks whether the NextTriggerObject check should also consider TF_NEGATE. Answer it with evidence, rework the branch if so, and prepare the reply.'
status: draft
task_state: done
priority: 2
size: S
depends_on: []
touches: [.okf/reference/gemrb-reference.md]
tags: [gemrb, upstream, claude-only]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-05T12:00:00Z
---

# Upstream #2616 review round 1

PR https://github.com/gemrb/gemrb/pull/2616 (issue #2615), branch `pr-next-trigger-object` (`D:\Downloads\gemrb\gemrb-wt\pr-next-trigger-object`, head `93a1d54c8`), work task [upstream-next-trigger-object](/tasks/upstream-next-trigger-object.md).

## The review (lynx, 2026-12-05 07:31, inline at `gemrb/core/GameScript/GameScript.cpp:2096`)
> Should this not also take TF_NEGATE into account?

Also: SonarCloud passed the gate but reports 2 new issues on the PR; read them (`tools/upstream_check.py sonar 2616`) and fix any that are ours.

## Do
- Find what the line at 2096 does with the trigger flags and what a negated `!NextTriggerObject(...)` (or a negated trigger after it) does in the original engines and in GemRB; decide whether TF_NEGATE must be handled there.
- Verify for real, per "Everything verified for real" in [GemRB upstream MR conventions](/reference/gemrb-upstream-mrs.md): reproduce on a stock setup through the shipped code path, show the reworked fix on that same path (before and after), rebase onto current upstream/master, `tools/upstream_check.py lint` exit 0, `/code-review medium <target>`, then write the reply and the updated PR text to `D:\Downloads\gemrb\pr-text\` and a push script for the user.
- The stacked [upstream-next-trigger-object-text](/tasks/upstream-next-trigger-object-text.md) branch is rebased onto the result.

## Done when
The reply (and any reworked commit) is ready for the user, with real before/after evidence; a `-submit` task carries the push.

## Findings (2026-12-05)
- The line: `Trigger::Evaluate` resolves the trigger's `senderObject` (set by `ReadCondition` from the preceding NextTriggerObject) and returns 0 when it is not found, before `func` runs and before the `TF_NEGATE` inversion at the end. So `NextTriggerObject("absent") !Trigger(...)` is false now; honouring the flag would make it true.
- IESDP (`ref/iesdp/scripting/triggers/bgeetriggers.htm`, 0x40E0): "If the object cannot be found, the next trigger will evaluate to false" (no word on negation; the BCS negation is a flag of that next trigger's record). A web search summary attributes to Bubb (G3) that the original engine leaves the override NULL and skips the later triggers of the block; unverified, the G3 forum returns 403 to WebFetch and curl was refused.
- Precedent in the same function: the unhandled-trigger path returns 0 without TF_NEGATE.
- ~~No original (EE) engine is available here~~ Wrong: BG:EE, BG2:EE, IWD:EE and PST:EE are installed ([Reference games](/reference/reference-games.md)). Test built 2026-12-05: `D:\Downloads\gemrb\pr-text\2616-ee-test\` (`make_zznto.py` -> `ZZNTO.BS`, a BG2EE party AI script; `zznto.ps1 install|remove` copies it into the game's `scripts\`). Each block fires once with a head string: One = `NextTriggerObject("ZZNOSUCH") False()`, Two = `NextTriggerObject("ZZNOSUCH") !False()` (the question), Three = `NextTriggerObject(Myself) !False()` (control), Four = `True()` (control). "Two." shows: B; it does not: A. Result: pending (user runs it).
- SonarCloud's 2 new issues are not ours: `GameScript.h:254 cpp:S3642` (kept on purpose, see gemrb-reference) and `GSUtils.cpp:848 cpp:S3776` (`CreateCreatureCore`, pre-existing; shifted lines).
- Both reply drafts: `D:\Downloads\gemrb\pr-text\reply-2616-round1.md` (A: keep false, no code change; B: `return flags & TF_NEGATE;`, rework).

## Result (2026-12-05)
User ran `ZZNTO.BS` in BG2:EE: only "Three." and "Four." showed. The EE engine (the only one with NextTriggerObject: absent from classic IWD's TRIGGER.IDS and from IESDP's BG2 page, and IWD2's 0x40E0 is IsMarkedSpell) keeps a negated trigger false when its NextTriggerObject is not found, so option A: `return 0` stays, no code change, no push. The reply is final in `D:\Downloads\gemrb\pr-text\reply-2616-round1.md`, posted via [upstream-next-trigger-object-review-submit](/tasks/upstream-next-trigger-object-review-submit.md). The option-B rework task was deleted. The stacked -text branch needs no rebase for this round.
