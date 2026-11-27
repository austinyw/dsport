---
type: playbook
title: "Shared session notes"
description: "Notes every session reads at start: open questions for the user and pitfalls. Per-session progress lives in each worktree's SESSION.md."
status: draft
tags: [workflow, tasks, resume]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-11-26T03:00:00Z
---

# Shared session notes

Read at session start (after CLAUDE.md's session loop). Since 2026-11-26 every task runs in its own worktree via `tools/session.py`; where a session stopped is in that worktree's `SESSION.md` (gitignored), and an orphaned worktree is resumed by the next `session.py start`. Add to this file only in a task commit (a question or a pitfall), never rewrite it whole: several branches merge into it.

## State of main
All 30 scenarios pass (2026-11-26, after parallel-worktrees). Uncommitted in main and not ours: bg1_dialogue.jpg, dsun_dialogue.png.

## Questions for the user
- [freed-prisoner-talk-delay](/tasks/freed-prisoner-talk-delay.md): not reproduced (319 can be talked to about 0.25 s after the free). What exactly happened during the delay, and did the party carry the Pot of Water?

## Pitfalls seen this session
- Locked desktop (user, 2026-11-27): the user locked Windows (Win+L) while sessions ran scenarios (from shops-to-sto on). A scenario that failed during that time may not be broken: rerun it before investigating. If any failure turns out to come from the lock (passes when rerun unlocked; screenshot steps are the likeliest, PrintWindow can return black while locked), replace this note with "Do not lock the desktop while scenarios run" and name the failing scenarios. If no failures were seen during the lock, delete this note: locking is no problem.
  First locked run (shops-to-sto, 35 scenarios, ~04:14-04:25 local): prisoner_free and usewith_creature failed on dialog timing ("dialog did not start", "not in a known dialog state"), no screenshot problems; both passed rerun alone. prisoner_free failed the same way before the lock (baseline), so these look like timing flakes, not the lock. The next locked run with no failures (or only these flakes) settles it: delete this note.
- `prisoner_free` and `usewith_creature` fail now and then on dialog timing in a full run and pass alone: rerun before investigating.
- Bash heredocs on this shell collapse a doubled backslash to one even with a quoted 'EOF': a Python string `dsport\\build` became `dsport<backspace>uild` in .md files. Write Windows paths with Edit/Write.
- Don't write scratch files with relative `../` chains from a worktree: one level too many lands in the GemRB folder.
- A heredoc edit of a CRLF .py file rewrote every line ending and turned \0 into a NUL (formats.py, reverted): Edit tool only, as the rules say.
- Harness: a jump onto a ground pile can land outside its box; click the pile instead (opens it), then ChangeContainerItem(0, slot, 1).
- Editing Python through a bash heredoc turned `b'\0'` into a NUL byte (twice): use Edit/Write for `.py` files, or fix with a script file.
- `hostile_turn` damage expects failed once (combat timing) and passed twice on rerun: a flake.
- `set_door` failed once in a full run (4/6, 19s) and passed alone: a timing flake, watch for it.
- A `*` in a 2DA whose default is `0` reads back as `0` with GTV_STR: write `-1` where a GUIScript tests for "no table".
- Three scenarios in a row once died 1s after launch (exit -1, no done event) during a full run and passed on rerun: rerun before investigating.
- A full build peaked at 10.8 GB once: memo hits must count against a budget (MAX_COPIES). Watch build memory after translator changes.
- Copies of a multiply placed object share its CRE script, so all of them run any block whose guard is GLOBAL. SetGlobal is instant but IncrementGlobal is queued, so the copies read the same counter. Claim through LOCALS (see bafbuild call_baf).
- A scenario's start `items` are created after the first script pass: a sight block that tests PartyHasItem can fire first and see no item. Create the item with a `do` step, then re-arm the trigger variable (search_flag).
- The report's `[DLG sN]` page labels come from the dialog the scenario names, not from the engine: a different dialog that opened only shows up as a trace var mismatch.
- A scenario next to an NPC with an in-sight greeting (TLnn = 2 after the area init) opens the greeting instead and freezes the talk's actions (trace var mismatch): start out of range and clear TLnn in globals.
