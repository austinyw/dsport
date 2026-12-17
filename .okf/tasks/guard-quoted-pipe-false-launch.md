---
type: task
title: 'Claude guard: a `|` inside a quoted regex must not read as a game launch'
description: 'claude_guard.py blocks a harmless command whose quoted search pattern contains "|" next to the word gemrb, because it splits commands on "|" without looking at quotes.'
status: draft
task_state: proposed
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

# Claude guard: a `|` inside a quoted regex must not read as a game launch

**Why:** on 2026-12-17 an installer run was blocked as "this starts GemRB". The command only ended with `Select-String build/inst-ship.log -Pattern '^gemrb|done:|built:'`. From reading `launches_game` (`tools/hooks/claude_guard.py:130`), it tests each piece `split_commands` returns, and a piece that starts with the bare word `gemrb` counts as a launch. Which piece of that command matched was not traced; the same install without the `Select-String` part was allowed.

## Do
- Find the matching piece with that command, then make the split ignore `|`, `;` and `&` inside quotes, without letting a real launch through (`cmd /c "start gemrb.exe"`, `python -c "os.startfile(...)"`).
- Add the blocked command to the selftest's allowed list.

## Done when
`claude_guard.py --selftest` passes with the new case, and every launch case it already lists is still blocked.
