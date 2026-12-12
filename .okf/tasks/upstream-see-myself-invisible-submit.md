---
type: task
title: 'Push and open the PR: GemRB upstream: See(NearestEnemyOf(Myself)) is false for an invisible sender'
description: 'The user pushes pr-see-myself-invisible and opens the issue and PR prepared by upstream-see-myself-invisible; a short session records the links.'
status: draft
task_state: done
parent: upstream-see-myself-invisible
priority: 7
size: XS
depends_on: [/tasks/upstream-see-myself-invisible.md]
verify_none: 'user pushes and opens the PR; nothing in the port changes'
touches: [.okf/reference/gemrb-reference.md]
tags: [gemrb, upstream]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-11T20:00:00Z
---

# Push and open the PR: GemRB upstream: See(NearestEnemyOf(Myself)) is false for an invisible sender

Second half of the two-task shape ([GemRB upstream MR conventions](/reference/gemrb-upstream-mrs.md), "Who does what"): [upstream-see-myself-invisible](/tasks/upstream-see-myself-invisible.md) prepared the commit and texts.

**Port reason:** the port does not need it (it uses `Detect`, `tools/dscombat.py` `SEE_ENEMY`); it breaks the stock BG2 party AI (`mage2.bs`) in every BG game. The user decides whether it goes upstream (port-scope rule).

## Goal
The PR for `pr-see-myself-invisible` is open on github.com/gemrb/gemrb, with its issue, and both links are recorded.

## Steps
1. Rebase `pr-see-myself-invisible` onto current `upstream/master`, push it to `origin` (austinyw/gemrb); open the issue, then the PR, from `D:\Downloads\gemrb\pr-text\upstream-see-myself-invisible.md` (PR body starts `Fixes #<issue>`).
2. A short session checks both against the draft and the pushed commit, records the links in [GemRB reference](/reference/gemrb-reference.md) and sets this task `done`.

## Status (2026-12-12, worker)

- Checked on 2026-12-12: `pr-see-myself-invisible` (6ec14ad38, one commit) is already on top of current `upstream/master` (0 commits behind), so it needs no rebase. The draft `D:\Downloads\gemrb\pr-text\upstream-see-myself-invisible.md` is there.
- Not on GitHub yet: `ls-remote origin pr-see-myself-invisible` is empty, and gh lists no PR or issue for it.
- **User:** decide whether this goes upstream (the port doesn't need it; see Port reason). If yes: push the branch to `origin`, open the issue, then the PR. A short session then does step 2.

## Status (2026-12-12, user)
Not ready: the user wants the fix tried in the real games first, even without a unit test, and does the play-test with `D:\Downloads\gemrb\gemrb-build\playtest-see-myself\play.ps1 <bg1|bg2|bgee|bg2ee> <before|fix>` (windowed, stock game folder read only, saves under that folder). Push only after the user reports the result.

Steps per game and build: Load Game "playtest" (one stock NPC mage alone: Xan in AR2600 for BG1/BG:EE, Edwin in AR0700 for BG2/BG2:EE; made by `make_ee_saves.py` there), select the mage, turn the AI button on, then in the Ctrl+Space console `SetPlayerScript(1, "mage2")`, `ex('ForceSpellRES("SPWI206",Myself)', 1)`, wait until the mage turns translucent, then `cc("GIBBER")` (BG1, BG:EE) or `cc("ORC01")` (BG2, BG2:EE). Expected: `before` leaves the invisible mage idle beside the enemy; `fix`: Xan runs away from the gibberling, Edwin casts spells (and turns visible).

Checked hidden on 2026-12-12 (`check_saves.py`, the same console lines, GemRB `DebugMode=24` action log, actions by the mage after the spawn): before 0 actions in all four games; fix BG1 Xan `RunAwayFrom` x94, BG:EE Xan `RunAwayFromNoLeaveArea` x87, BG2 Edwin `Spell` x43, BG2:EE Edwin `Spell` x40. Two earlier setup faults explain the "mage does nothing in both builds" runs: `CreatePlayer` keeps an NPC CRE's EA 128 (neutral has no enemies, so `NearestEnemyOf(Myself)` is empty; the save maker now sets EA 2 as chargen does), and the user's classic saves had no lone mage with spells near the enemy. The "stall after 8 s" was only the check's Python timer; the game log runs on.

## Status (2026-12-12, ready to send)
- **User play-test:** BG:EE by hand, both builds: `before` Xan idle beside the gibberling, `fix` Xan runs away. The user's go: "prepare the invisible PR for push and open".
- Branch `pr-see-myself-invisible` = `6ec14ad38` (signed G), 0 behind `upstream/master` after a fetch on 2026-12-12; not on `origin`; no matching issue or PR upstream (`gh` search).
- Send-ready texts in `D:\Downloads\gemrb\pr-text\.submit-2026-12-12\` (issue and PR). Compared with the draft, they add the in-game repro steps to the issue and a second table to the PR (actions by the lone mage under `mage2`, master none / this PR `RunAwayFrom` 94, `RunAwayFromNoLeaveArea` 87, `Spell` 43, `Spell` 40 for BG1/BGEE/BG2/BG2EE, plus the hand play of BGEE). `mage2` gates 24 of its 36 blocks on the trigger (BG2, decompiled).
- **User:** run `pwsh -File D:\Downloads\gemrb\pr-text\submit-2026-12-12.ps1` (pushes, opens the issue, then the PR with `Fixes #<issue>`, then puts the PR number into the issue; safe to rerun). Then step 2.

## Result (2026-12-12)
Done: submitted by the user with `submit-2026-12-12.ps1`. Issue https://github.com/gemrb/gemrb/issues/2680, PR https://github.com/gemrb/gemrb/pull/2681, both open. Checked: `origin` has `pr-see-myself-invisible` at `6ec14ad38`; the PR head is that commit (1 commit, base master); both bodies equal the send-ready texts with the numbers filled in. Links recorded in [GemRB reference](/reference/gemrb-reference.md).
