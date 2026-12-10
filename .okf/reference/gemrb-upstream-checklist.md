---
type: reference
title: "GemRB upstream PR checklist"
description: "The musts for every upstream PR task (work, review round, -submit) in about 40 lines; the rationale, history and full commands stay in gemrb-upstream-mrs.md, read on demand."
status: draft
tags: [gemrb, upstream, conventions, pr, checklist]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-06T12:00:00Z
sources:
  - id: upstream-mrs
    resource: /reference/gemrb-upstream-mrs.md
    title: "GemRB upstream MR conventions (the full page this checklist condenses)"
---

# GemRB upstream PR checklist

Musts only. Each line names the section of [GemRB upstream MR conventions](/reference/gemrb-upstream-mrs.md) (`mrs`) that has the why, the commands and the PR numbers; open that section only when a step needs it.

**Who does what** (`mrs` "Who does what")
- Scope (user, 2026-12-06): only fixes the port needs (a bug it hits or works around, a feature it needs, its harness or build) or critical ones (crash, data loss, security). Unrelated findings get no task and no PR; a filed upstream follow-up states its port reason.
- Two tasks per PR: `upstream-<x>` (the work, Opus, ends `done`) and `upstream-<x>-submit` (`needs-user`, `depends_on` the work task; the work task files it).
- Claude never pushes: the user pushes `pr-<x>` to `origin` (`austinyw/gemrb`) and opens the issue, then the PR.
- Review rounds on an open PR are handled inline, no new board tasks.

**Branch** (`mrs` checklist 0, 0a, 1)
- Own worktree `D:\Downloads\gemrb\gemrb-wt\pr-<slug>` from `upstream/master`; build only with `tools/gemrb_build.py`.
- No `.okf/` path in `git diff --stat upstream/master`.
- Rebase onto current `upstream/master` (never merge master in); rebase again right before the push.

**Commits** (`mrs` "Commit style", "Perfect commits")
- One logical change per commit; every commit builds and runs.
- Message `<Class::Method>: <summary>` (or the file's history prefix), imperative, under ~72 chars; body says why and how it was tested. No Conventional Commits.
- No AI-narration comments, dead code, debug leftovers; the smallest change that fixes the cause; correct for every IE game.

**Style and CI** (`mrs` "Formatting, style & CI checks", checklist 2, 3b)
- clang-format 17 clean on changed lines: `D:\Downloads\gemrb\tools-cf17\clang_format\data\bin\clang-format.exe --style=file --lines=<from>:<to> --output-replacements-xml <absolute path to file>` prints an empty `<replacements>` list.
- `tools/upstream_check.py lint <worktree>` exits 0 (SonarCloud rules, stale base).
- New lines use `std::unique_ptr` / containers, `constexpr` not `#define`, `nullptr`; keep long functions' complexity (put new logic in a `static` helper).

**Verify for real** (`mrs` "Everything verified for real", checklist 3, 3a, 3c)
- Reproduce the bug on a stock setup through the shipped code path, then show the fix on the same trigger. No faked config, no PC-only condition (WindowBlinds), no emulation or reasoning alone.
- Engine bug on an EE game: drive the PR build on the stock install with `tools/gemrb_nto_bgee_test.py` as the template (cfg `GamePath` read-only, changed files under `ModPath`); its three traps are in `mrs` "Everything verified for real", last paragraph.
- Cannot verify it: no PR; set `needs-user` asking for what is missing.
- Build with `-DUSE_TESTS=ON` and run `gemrb_build.py ... --only test` (2 known VFS failures).
- Cite only build paths GemRB supports (CI, INSTALL, a maintainer's word).

**Review** (`mrs` "Perfect commits")
- Commit first, then `/code-review medium <target>`: level and target always typed, never another level. Fix every real finding; read `git log -p upstream/master..` once more as a maintainer.

**Texts** (`mrs` checklist 4)
- Issue first (`.github/ISSUE_TEMPLATE/`), steps a maintainer can follow on a stock setup, ending `A fix is ready: PR #<number>.`
- PR from `PULL_REQUEST_TEMPLATE.md`, starts `Fixes #<issue>`, concise evidence, AI assistance disclosed, only this change, asks no questions, checkboxes from facts.
- Both as files in `D:\Downloads\gemrb\pr-text\<slug>.md`.

**After submission** (`mrs` checklist 5-7)
- Each round: `tools/upstream_check.py sonar <PR>` and the head's check-runs and statuses; name each failure and its cause.
- Read comments with `gh api .../issues/<n>/comments` and `.../pulls/<n>/comments` (`gh pr view --comments` prints nothing here).
- Edit an issue body only with `gh issue edit <n> -R gemrb/gemrb --body-file <file>`.
