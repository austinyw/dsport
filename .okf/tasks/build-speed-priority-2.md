---
type: task
title: Raise the build speed tasks to priority 2
description: User set the five build speed tasks to priority 2.
status: draft
task_state: done
priority: 5
size: XS
depends_on: []
touches: [.okf/tasks/stage-b-no-pool-slot.md, .okf/tasks/build-worker-memory-profile.md, .okf/tasks/build-worker-memory-shrink.md, .okf/tasks/build-worker-recycle.md, .okf/tasks/worktree-partial-stage-a.md]
tags: [workflow]
verify_none: Task metadata only.
---

# Raise the build speed tasks to priority 2

Result (2026-12-18): user: "these are our biggest bottlenecks"; stage-b-no-pool-slot, build-worker-memory-profile, build-worker-memory-shrink, build-worker-recycle and worktree-partial-stage-a set to priority 2.
