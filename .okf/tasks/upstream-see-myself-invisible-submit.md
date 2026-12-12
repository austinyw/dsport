---
type: task
title: 'Push and open the PR: GemRB upstream: See(NearestEnemyOf(Myself)) is false for an invisible sender'
description: 'The user pushes pr-see-myself-invisible and opens the issue and PR prepared by upstream-see-myself-invisible; a short session records the links.'
status: draft
task_state: needs-user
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
Not ready: the user wants the fix tried in the real games first, even without a unit test, and does the play-test with `D:\Downloads\gemrb\gemrb-build\playtest-see-myself\play.ps1 <bg1|bg2|bgee|bg2ee> <before|fix>` (windowed, stock game folder read only, saves under that folder). Per game and build: a new game, then in the Ctrl+Space console `SetPlayerScript(1, "mage2")`, `ex('ApplySpellRES("SPWI206",Myself)', 1)`, then `cc("ORC01")` (BG2, BG2:EE) or `cc("GIBBER")` (BG1, BG:EE), both hostile (EA 255) in stock data. Expected: `before` leaves the invisible PC idle beside the enemy; `fix` makes it attack. Push only after the user reports the result.
