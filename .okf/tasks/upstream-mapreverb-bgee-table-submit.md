---
type: task
title: 'Push and open the BGEE reverb table PR'
description: 'The user pushes pr-mapreverb-bgee-table to origin, opens the issue, then the PR (Fixes #<issue>), then puts the PR number into the issue''s last line. A short session then checks both and records the links.'
status: draft
task_state: rejected
priority: 5
size: XS
parent: upstream-mapreverb-bgee-table
depends_on: [/tasks/upstream-mapreverb-bgee-table.md]
touches: [.okf/reference/gemrb-reference.md]
tags: [gemrb, upstream, claude-only]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-06T12:00:00Z
---

# Push and open the BGEE reverb table PR

**Dropped (user, 2026-12-06)** with [upstream-mapreverb-bgee-table](/tasks/upstream-mapreverb-bgee-table.md): not related to the port.

Second half of [upstream-mapreverb-bgee-table](/tasks/upstream-mapreverb-bgee-table.md).

## For the user
1. Rebase first if `tools/upstream_check.py lint D:\Downloads\gemrb\gemrb-wt\pr-mapreverb-bgee-table` reports a stale base, then `git -C D:\Downloads\gemrb\gemrb-wt\pr-mapreverb-bgee-table push origin pr-mapreverb-bgee-table`.
2. Open the issue from `D:\Downloads\gemrb\pr-text\issue-mapreverb-bgee-table.md`.
3. Open the PR from `D:\Downloads\gemrb\pr-text\pr-mapreverb-bgee-table.md` with the issue number in `Fixes #<issue>`.
4. Edit the issue's last line to the PR number (`gh issue edit <n> -R gemrb/gemrb --body-file <file>`).

## Then (a short session)
Check the pushed commits against the branch, the issue and PR against the drafts (including the `A fix is ready: PR #<number>.` line), run `tools/upstream_check.py sonar <PR>`, record the links in [GemRB reference](/reference/gemrb-reference.md).

## Done when
Issue and PR are open, SonarCloud's gate passed, and the reference has the links.
