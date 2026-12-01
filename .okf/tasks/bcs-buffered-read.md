---
type: task
title: 'Buffered BCS loading in GemRB'
description: 'GemRB parses BCS byte-by-byte from a FileStream; reading it into memory first cuts D1RG2A entry from 2.3 s to 0.24 s. Decide how to get the fix into the shipped engine.'
status: draft
task_state: done
priority: 2
size: S
depends_on: []
touches: [.okf/reference/gemrb-reference.md, .okf/tasks/bcs-upstream-patch.md, .okf/tasks/dialog-name-prefix.md, .okf/tasks/dialog-two-panels.md]
tags: [performance, gemrb, decision]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-11-28T17:00:00Z
---

# Buffered BCS loading in GemRB

## Goal
First entry into an area should not spend seconds parsing its scripts.

**Result (user decision, 2026-12-01): option (a), offer the fix upstream.** No own GemRB build for this. The work is [bcs-upstream-patch](/tasks/bcs-upstream-patch.md) (raised to P3); until a GemRB release has it, the stock binary keeps the slow load. Recorded in [GemRB reference](/reference/gemrb-reference.md).

## Context
- [Profiling with Tracy](/reference/tracy-profiling.md): `GameScript::CacheScript` parses the BCS straight from the resource's `FileStream`, and `DataStream::ReadLine` calls the virtual `Read()` once per byte (an `fread` each). D1RG2A.BCS (2.77 MB) took 2077 ms. Reading it into a `MemoryStream` first (`tools/tracy/buffered-bcs.patch`) took 86 ms, and the whole area load went from 2271 to 239 ms. D1RG27 went from 669 to 251 ms.
- The same byte-wise `ReadLine` is used by other text formats (2DA, IDS), so a fix in `DataStream::ReadLine` or `FileStream` (a read buffer) would help those as well, but it is a bigger change.
- dsport ships the prebuilt GemRB win32 binary, so a fix only reaches players through a GemRB release or through a GemRB build of our own.

## Question for the user
Options: (a) offer the fix upstream to GemRB (a PR or issue on github.com/gemrb/gemrb: a buffered `CacheScript`, or a buffered `FileStream`), then wait for a release; (b) ship our own GemRB build with the patch; (c) do nothing in the engine and only shrink the scripts ([Giant area scripts](/tasks/area-script-size.md)). Which one? Option (a) is outward-facing and goes out under your name.

## Done when
The chosen path is recorded in the GemRB reference, and the fix is submitted or applied (re-profile with Tracy to confirm).

## Depends on
- Nothing.
