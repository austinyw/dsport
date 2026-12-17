# Codex on Windows

Headless workers use `tools/workers.py --backend codex -n 1`. Each worker and fresh verifier stops at 220 model responses or USD 10 in estimated Standard API usage, checked after responses. Override with `--max-turns` and `--budget`. Adding `--once` limits each worker to one task. See the unattended workers section of .okf/project/task-workflow.md for pricing and stop behavior.

Read AGENTS.md and the questions in .okf/project/resume.md. Work alone.

- Run .venv/Scripts/python.exe tools/session.py start in main. CODEX_THREAD_ID identifies Codex. Use --agent codex if detection fails. Both other agents' exclusive tasks are reserved.
- Use native PowerShell and git.exe. Set workdir to the printed WORKTREE on every command. Invoke the printed absolute VENV with &. Use apply_patch (the Codex Edit/Write equivalent) with paths rooted in that worktree, including for Python and non-ASCII files.
- Keep SESSION.md current before builds, gates and compaction. Follow the shared lookup and pitfalls rules yourself. Run games only through the hidden harness.
- Poll long commands by session ID until complete. Stop any remaining worktree jobs before finish. Run finish from main.
- Keep Windows SSH signing enabled. Check git log -1 --format=%G? for G. Request scoped approval for sandbox-blocked operations. Never bypass signing or force the gate.

Review the project PreToolUse hook in /hooks in a trusted session. It uses main's command guard for shell directory changes, unsigned commits, visible launches and worker stops. Keep following the rules even when hooks are disabled.

In a trusted project session use gemrb-live for headless logic queries against main. See .okf/testing/gemrb-library-mode.md. Prove translated behavior separately with worktree harness scenarios.
