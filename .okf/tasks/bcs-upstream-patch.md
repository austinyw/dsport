---
type: task
title: 'Offer the buffered BCS read to GemRB upstream'
description: 'Option (a) of bcs-buffered-read: rebase the 8-line CacheScript fix on GemRB master and submit it as a PR (outward-facing, under the user''s name).'
status: draft
task_state: done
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

## Status (2026-12-01): ready to push, `/code-review medium` still owed
**Done 2026-12-02:** issue https://github.com/gemrb/gemrb/issues/2587, PR https://github.com/gemrb/gemrb/pull/2588. Before that: reviewed, fixed and rebased: the commit is now `20d22c8e9` on upstream/master `a6e366082`; details in [bcs-upstream-patch-submit](/tasks/bcs-upstream-patch-submit.md). The notes below describe the pre-review `75ffdbe86`.
- **Commit:** `75ffdbe86` on `pr-bcs-upstream-patch` (worktree `D:\Downloads\gemrb\gemrb-wt\pr-bcs-upstream-patch`, on upstream/master `1900789bd`), SSH-signed, 10 lines in `CacheScript`: read `stream->Size()` bytes into a `malloc` buffer, wrap it in a `MemoryStream` with the file's `originalfile`, delete the file stream. Same idiom as `SliceStream` (SlicedStream.cpp). Build: `gemrb-build\pr-bcs-upstream-patch-install` (`-DUSE_TESTS=ON`).
- **0.9.5 backport:** `b01734ee5` on `test-bcs-upstream-patch` (from `ship`), built at `gemrb-build\test-bcs-upstream-patch-install`. Scenario suite on it (`DS_GEMRB` set, run.log confirms its plugins): 83/83 pass; cfgs rewritten without `DS_GEMRB` afterwards. Master build: GemRB demo starts and runs (`tools/gemrb_fullscreen_probe.py ...\pr-bcs-upstream-patch-install 800x600 1`, exit 0). The core tests on master were run by the previous session (commit message); not rerun here.
- `tools/tracy/buffered-bcs.patch` now holds the clean master diff (no `DSPORT EXPERIMENT` markers).
- **Own review (one pass, this session):** `Size()` is the decrypted size (`CheckEncrypted` subtracts the 2-byte header) and the `MemoryStream` gets the decrypted bytes with `Encrypted = false`, so encrypted BCS files still parse. `malloc(0)` on an empty file: `ReadLine` fails as before, "Not a Compiled Script file". The `Read` return value is not checked (a short read would leave the buffer tail uninitialised); `SliceStream` does the same, so it matches house style, but a reviewer may ask for `if (stream->Read(data, size) != size)` handling.
- **Owed:** the adversarial `/code-review medium` from [GemRB upstream MR conventions](/reference/gemrb-upstream-mrs.md) ("Perfect commits"). Unattended workers may not run it, so this task stops at `needs-user`: [bcs-upstream-patch-submit](/tasks/bcs-upstream-patch-submit.md) carries the rest.

### PR text draft
Title: `GameScript::CacheScript: parse scripts from a memory buffer`

> The script parser reads with `DataStream::ReadLine`, one `Read` per byte. On a `FileStream` each is a `ReadFile` (Windows) or `fread`, so scripts loaded from loose files (override) cost ~0.75 us per byte: a 2.5 MB area script took 1.9 s to read line by line, 14 ms from a `MemoryStream`. Measured with Tracy on a total conversion: area load 2271 -> 239 ms and 669 -> 251 ms. This reads the resource once and parses the copy, like `SliceStream` does for small biffed resources. Streams that already are a `MemoryStream` are left as they are, and a script that cannot be read in full is rejected with an error.
>
> Alternative, if preferred: a read buffer in `FileStream` or a block-reading `ReadLine`, which would also speed up 2DA/IDS loading from loose files. Happy to rework it that way.
>
> Tested on Windows 10 (MSVC): demo runs, core tests match master.

## Questions for the user
**Answered 2026-12-02:** the user wants the `/code-review medium` (a first run was cancelled by accident). The review, fixes and hand-over continue in [bcs-upstream-patch-submit](/tasks/bcs-upstream-patch-submit.md), which also holds the recovered review leads. This task stays `needs-user` until the PR is open, so workers leave the submit task alone.

1. Run `/code-review medium` on `pr-bcs-upstream-patch` (or accept the one-pass review above)?
2. Then push `pr-bcs-upstream-patch` to `austinyw/gemrb` and open the PR with the text above (goes out under your name).

## Depends on
- [gemrb-source-build](/tasks/gemrb-source-build.md) (to build and test the fix against master in its own worktree), and the user's go-ahead before submitting.
