---
type: task
title: 'Upstream PR texts ask no questions'
description: 'The pr-next-trigger-object text had an "Open question" for the maintainers about LastTrigger. User rule: PR texts state facts, never ask; written into the upstream MR conventions, and the draft was rewritten.'
status: draft
task_state: done
priority: 3
size: XS
depends_on: []
touches: [.okf/reference/gemrb-upstream-mrs.md]
tags: [gemrb, upstream, workflow]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-04T19:00:00Z
---

# Upstream PR texts ask no questions

## Goal
Upstream PR texts state what the change does as fact; they never ask the maintainers to decide or check.

## Context
- The work session for [upstream-next-trigger-object](/tasks/upstream-next-trigger-object.md) could not check which object the original engines record LastTrigger on, and wrote "Open question: ... I could not check ..." into the PR text. The user caught it while reviewing the submit batch (2026-12-04): "PRs shouldn't ask questions."
- The IESDP (0x40E0) only says the next trigger "will be evaluated in reference to" the object, so the paragraph now states the behaviour: such triggers record it on the NextTriggerObject target, their Sender.

## Change
- Rule added to "PR descriptions" step 4 in [GemRB upstream MR conventions](/reference/gemrb-upstream-mrs.md).
- `D:\Downloads\gemrb\pr-text\pr-next-trigger-object.md` and the batch copy rewritten (outside the repo).

## Done when
The rule is in the conventions and no draft in the submit batch asks a question. Done 2026-12-04.
