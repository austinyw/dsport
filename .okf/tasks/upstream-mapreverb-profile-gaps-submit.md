---
type: task
title: 'Push and open the MapReverb profile gaps PR'
description: 'The user pushes pr-mapreverb-profile-gaps to origin, opens the issue, then the PR (Fixes #<issue>), then puts the PR number into the issue''s last line. A short session then checks both and records the links.'
status: draft
task_state: rejected
rejected_reason: 'Not related to the port and not critical (user, 2026-12-06; user-answers-2026-12-06c)'
priority: 5
size: XS
depends_on: [/tasks/upstream-mapreverb-profile-gaps.md]
touches: [.okf/reference/gemrb-reference.md]
tags: [gemrb, upstream, claude-only]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-05T12:00:00Z
---

# Push and open the MapReverb profile gaps PR

Second half of [upstream-mapreverb-profile-gaps](/tasks/upstream-mapreverb-profile-gaps.md).

## For the user
1. Rebase first if `tools/upstream_check.py lint D:\Downloads\gemrb\gemrb-wt\pr-mapreverb-profile-gaps` reports a stale base, then `git -C D:\Downloads\gemrb\gemrb-wt\pr-mapreverb-profile-gaps push origin pr-mapreverb-profile-gaps`.
2. Open the issue from `D:\Downloads\gemrb\pr-text\issue-mapreverb-profile-gaps.md`.
3. Open the PR from `D:\Downloads\gemrb\pr-text\pr-mapreverb-profile-gaps.md` with the issue number in `Fixes #<issue>`.
4. Edit the issue's last line to the PR number (`gh issue edit <n> -R gemrb/gemrb --body-file <file>`).

## Then (a short session)
Check the pushed commits against the branch, the issue and PR against the drafts (including the `A fix is ready: PR #<number>.` line), run `tools/upstream_check.py sonar <PR>`, record the links in [GemRB reference](/reference/gemrb-reference.md).

## Done when
Issue and PR are open, SonarCloud's gate passed, and the reference has the links.

Reopened (user, 2026-12-05): waits for [upstream-mapreverb-profile-gaps](/tasks/upstream-mapreverb-profile-gaps.md) to be verified for real again before the push.

Checked 2026-12-05 (worker): the parent is `done`; `git ls-remote origin pr-mapreverb-profile-gaps` is empty (branch head `fe0f22211` not pushed) and GitHub has no matching issue or PR. Waits for the user's steps 1-4 above.
