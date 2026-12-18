---
type: task
title: 'Claude guard: a printed string ending in "gemrb" must not read as a game launch'
description: 'claude_guard.py blocks a harmless PowerShell status line such as "fetched: $(Test-Path build/userdir/gemrb)": launches_game takes a leading quoted string for the program being started.'
status: draft
task_state: done
parent: installer-test-gemrb-ship
priority: 5
size: S
depends_on: []
touches: [tools/hooks/claude_guard.py]
verify_none: 'hook only, no game file; checked by claude_guard.py --selftest'
tags: [workflow, automation]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-17T00:00:00Z
---

# Claude guard: a printed string ending in "gemrb" must not read as a game launch

**Why:** on 2026-12-17 two commands that start no game were blocked. Both held a status line of this form. Checked on `launches_game` itself: `"fetched: $(Test-Path build/userdir/gemrb)"` returns True, the same line with `/other` returns False. It takes the leading quoted string as the program name, strips the closing `)` and matches `/gemrb` at the end (`GAME_EXE`).

## Do
- In PowerShell a quoted string at the start of a statement only prints unless `&` or `.` stands before it. Count it as a program only with that operator, or in Bash, where `"D:/g/gemrb.exe" -c a.cfg` does start the game.
- Add the line above to the selftest's allowed list.

## Done when
`claude_guard.py --selftest` passes with the new case, and every launch case it already lists is still blocked.

**Result (2026-12-17):** done. The hook passes its `tool_name` on, and for the PowerShell tool `launches_game` takes a leading quoted string as a program only after `&` or `.`; a `$(...)` inside a printed double-quoted string is still checked, since it runs. Bash and the Codex guard (shell unknown) keep the strict reading, so this status line stays blocked there. `. "D:/g/gemrb.exe"`, missed before, is now blocked in both shells. `claude_guard.py --selftest` passes: the old launch cases are still blocked, and the PowerShell ones also under the new reading. Through the real `pre` entry point the status line exits 0 for PowerShell, `& "D:/g/gemrb.exe"` exits 2.
