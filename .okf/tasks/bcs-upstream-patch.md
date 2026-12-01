---
type: task
title: 'Offer the buffered BCS read to GemRB upstream'
description: 'Option (a) of bcs-buffered-read: rebase the 8-line CacheScript fix on GemRB master and submit it as a PR (outward-facing, under the user''s name).'
status: draft
task_state: open
priority: 3
size: S
depends_on: [/tasks/gemrb-source-build.md]
touches: [tools/tracy/buffered-bcs.patch]
tags: [performance, gemrb, upstream, claude-only]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-11-28T18:00:00Z
---

# Offer the buffered BCS read to GemRB upstream

**Upstream workflow (user decision, 2026-12-01):** do the change, test it, and commit it on `pr-<slug>` ready to push to `origin` (`austinyw/gemrb`), with the adversarial self-review in [GemRB upstream MR conventions](/reference/gemrb-upstream-mrs.md) ("Perfect commits"). Then set `needs-user`: the user pushes and opens the PR.


## Goal
GemRB parses scripts from memory instead of byte-wise `FileStream` reads, in an upstream release, so the stock binary loads big areas fast.

## Context
- Measurements and cause: [Profiling with Tracy](/reference/tracy-profiling.md). D1RG2A load went from 2271 to 239 ms and D1RG27 from 669 to 251 ms, and the scenario still passed.
- This is option (a) of [Buffered BCS loading](/tasks/bcs-buffered-read.md), which the user chose on 2026-12-01 (priority raised from 7 to 3). Submitting is outward-facing and goes out under the user's name: confirm with the user before opening the PR.
- The proposed change, against `D:\Downloads\gemrb\gemrb-wt\ship` (the shipped binary's version). Check it against GemRB master first, and apply their clang-format and commit style:

```diff
--- a/gemrb/core/GameScript/GameScript.cpp
+++ b/gemrb/core/GameScript/GameScript.cpp
@@ -53,6 +53,7 @@
 #include "GUI/GameControl.h"
 #include "GameScript/GSUtils.h"
 #include "GameScript/Matching.h"
+#include "Streams/MemoryStream.h"
 
 namespace GemRB {
 
@@ -1841,6 +1842,14 @@
 	if (!stream) {
 		return NULL;
 	}
+	// ReadLine reads one byte per Read() call, which is slow on a FileStream
+	// (an fread per byte): parse the script from memory instead
+	strpos_t len = stream->Remains();
+	void* buf = malloc(len);
+	stream->Read(buf, len);
+	delete stream;
+	stream = new MemoryStream(resRef.c_str(), buf, len);
 
 	std::string line;
 	stream->ReadLine(line, 10);
```
- Upstream may prefer a broader fix: a read buffer in `FileStream`, or a block-reading `DataStream::ReadLine`. That would also speed up 2DA and IDS loading. Mention it in the PR as an alternative.
- Replace `tools/tracy/buffered-bcs.patch` (the experiment, with `DSPORT EXPERIMENT` markers) with the clean version.
- Upstream status: Still needed on master (`CacheScript` reads with `ReadLine`), but the September 2026 `Holder` refactor changed the surrounding code: rebase onto master (check 2026-12-01, [check-gemrb-prs](/tasks/check-gemrb-prs.md)).

## Done when
The PR is open on github.com/gemrb/gemrb (with the Tracy numbers), and its link is recorded in [GemRB reference](/reference/gemrb-reference.md).

## Depends on
- [gemrb-source-build](/tasks/gemrb-source-build.md) (to build and test the fix against master in its own worktree), and the user's go-ahead before submitting.
