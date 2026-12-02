---
type: task
title: 'session.py finish: say when main''s staged changes block the merge'
description: 'finish refuses to merge when main has a staged change, even in a file the branch never touches, and its message wrongly says the branch changes that file.'
status: draft
task_state: done
priority: 4
size: S
depends_on: []
touches: [tools/session.py]
tags: [harness, workflow]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-01T18:30:00Z
---

# session.py finish: say when main's staged changes block the merge

## Goal
`session.py finish` tells the user the real reason a merge was refused, and unattended workers stop losing their finish to an unrelated staged edit in main.

**Result (2026-12-02): not built, the user's decision.** "I don't often directly make changes and when I do I usually remember to commit, so I don't think we need to design around it." `finish` stays as it is; if it refuses a merge with main's index dirty, `git status` in main shows the staged file.

## Context
- 2026-12-01, [sdl2-vcpkg-clicks](/tasks/sdl2-vcpkg-clicks.md): main had `M  tools/workers.py` **staged** (the user's own edit). The branch did not touch `tools/workers.py`, but `git merge` (ort) refuses whenever the index differs from HEAD: "Your local changes to the following files would be overwritten by merge: tools/workers.py". `finish` printed "main has uncommitted changes in files the branch changes", which was wrong. An unstaged change in a file the branch doesn't touch would not have blocked the merge.

## Approach
In `finish`, before merging, check `git diff --cached --name-only` in main. If it is not empty, print that staged changes in main block every merge (name the files, and say whether the branch touches them), and suggest unstaging (`git restore --staged`) or committing. Never unstage the user's work automatically.

## Done when
The message distinguishes staged-but-unrelated from changes in files the branch touches, and a selftest or scenario covers it.
