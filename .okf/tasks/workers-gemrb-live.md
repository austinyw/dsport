---
type: task
title: 'Workers: let unattended sessions use the gemrb-live MCP server'
description: 'Enable the project MCP server gemrb-live for the claude -p workers that tools/workers.py starts, and tell the worker prompt when to use it (exploring game state before writing a scenario).'
status: draft
task_state: done
verify_none: settings and worker-prompt text only; no game, build input or scenario touched
parent: gemrb-live-mcp
priority: 4
size: S
touches: [.claude/settings.json, tools/workers.py]
tags: [workers, mcp, harness]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-12T07:45:00Z
---

# Workers: let unattended sessions use the gemrb-live MCP server

## Why
User (2026-12-12) asked for the follow-ups of [gemrb-live-mcp](/tasks/gemrb-live-mcp.md) to be filed. Workers do most
of the debugging, but a `claude -p` session loads a project `.mcp.json` server only once it is approved, so today
only an interactive session the user has approved can use `gemrb-live`.

## Do
- Find how Claude Code approves project MCP servers for a non-interactive `claude -p` (settings keys such as
  `enabledMcpjsonServers` / `enableAllProjectMcpServers` in `.claude/settings.json`, or a `--mcp-config` argument in
  `tools/workers.py`). Check it in the Claude Code docs rather than from memory. Enable only `gemrb-live`.
- Add one line to the worker prompt in `tools/workers.py`: use `gemrb-live` to explore state (actors, globals, a
  trigger's value, an action over a few ticks) before writing a scenario; findings still need a harness scenario.
- Check that a worker run sees the server: its tools are listed in the stream-json `init` event.
- MCP calls bypass `claude_guard.py` (it watches Bash/PowerShell only). The server starts no window, so nothing it
  guards applies. Say so in the task result.

## Done when
A worker's stream-json init lists the gemrb-live tools, and the worker prompt names the server.

## Result
Done 2026-12-12. Claude Code docs (settings-reference, `enabledMcpjsonServers`: "Approve specific servers defined in
project `.mcp.json` files", scope any file; the shared file counts once the folder is trusted) confirm the key. The user
had already approved the server interactively, which wrote `"enabledMcpjsonServers": ["gemrb-live"]` into main's
untracked `.claude/settings.local.json`; Claude Code reads that file from the main checkout's root also in worktrees.
Proof that `claude -p` workers see it: the stream-json `init` events of `work/worker-logs/w9-20261212-024522.jsonl`,
`w3-20261212-024927.jsonl` and the verifier `w3-20261212-024558-verify.jsonl` list `gemrb-live` (status connected,
source project) and its 11 tools `mcp__gemrb-live__{actor,actors,areainfo,do,eval,globals,load,restart,set_global,tick,
until}`; the older `w5-20261212-005229.jsonl` (before approval) lists none. This worker session had them too.
To keep it independent of one machine's local file, the same key (only `gemrb-live`) is now in the committed
`.claude/settings.json`. The worker prompt (`tools/workers.py` PROMPT step 2) now tells workers to `load` a game in
`gemrb-live` to explore state before writing a scenario, findings still needing a harness scenario.
`workers.py --selftest` and `claude_guard.py --selftest`: ok.
MCP calls bypass `claude_guard.py` (it hooks Bash/PowerShell/Read/Grep/Glob only), but the server runs GemRB as a
headless library (no window), so nothing the guard blocks (cd, unsigned commits, visible game launches) applies.
