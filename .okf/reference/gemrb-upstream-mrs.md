---
type: reference
title: "GemRB upstream MR conventions"
description: "Distilled standards for submitting upstream PRs to github.com/gemrb/gemrb, from CONTRIBUTING.md, CI configs, and all 648 PRs."
status: draft
tags: [gemrb, upstream, conventions, pr, review]
generated:
  by: antigravity/gemini
  at: 2026-11-29T15:03:00Z
sources:
  - id: gemrb-contributing
    resource: https://github.com/gemrb/gemrb/blob/master/CONTRIBUTING.md
    title: "GemRB CONTRIBUTING.md (verified identical to D:/Downloads/gemrb/gemrb-wt/ship @ b33f0e7)"
  - id: gemrb-pr-template
    resource: https://github.com/gemrb/gemrb/blob/master/.github/PULL_REQUEST_TEMPLATE.md
    title: "GemRB PULL_REQUEST_TEMPLATE.md"
  - id: gemrb-prs
    resource: https://github.com/gemrb/gemrb/pulls
    title: "All 648 PRs in github.com/gemrb/gemrb reviewed 2026-11-29"
---

# GemRB upstream MR conventions

Distilled from `CONTRIBUTING.md`, `.github/PULL_REQUEST_TEMPLATE.md`, `.clang-format`, `.editorconfig`, `.github/workflows/{style,builder}.yml`, commit history, and a review of all **648 PRs** in `github.com/gemrb/gemrb` as of 2026-11-29 (**508 merged / 78.4%**, **136 closed-unmerged / 21.0%**, **4 open**).

External contributors have a **74.1% merge rate** (235 merged vs. 82 closed-unmerged), and many "closed-unmerged" PRs were actually manually cherry-picked or partially merged by maintainers (`lynxlynxlynx`, `MarcelHB`, `bradallred`).

## Commit style & git hygiene
- **One logical unit per commit** (`CONTRIBUTING.md`). Split refactors from bug fixes so a fix can be reverted without losing the refactor (#2061: *"If your commit message lists 7 different changes, that should already raise an internal alarm"*). Multi-fix single commits regularly draw split requests (#2362, #2525, #2580).
- **Every commit must compile and run** so `git bisect` stays usable.
- **Message format:** GemRB does **not** use Conventional Commits (`feat:`, `fix:`). Use `<Class/Method/Subsystem/Game>: <concise summary>` (mostly lowercase after the colon), e.g.:
  - `GameScript::InMyArea: shortcircuit if the area is not set yet`
  - `GUISTORE: fixed wrong item index when selecting a stack`
  - `pst: fixed dustman robes appearance detection`
  Explain **why** more than **what**, and include area/creature/script names or `#issue` numbers where relevant.
- **Rebase, never merge `master` into your PR branch.** Rebasing and force-pushing PR branches is explicitly encouraged (`CONTRIBUTING.md`). Merge commits in PR branches are rejected as too noisy to review (#1669).
- **Squashing:** Maintainers preserve individual commits by default and only squash if history is messy.

## PR descriptions & AI policy
- **Use `.github/PULL_REQUEST_TEMPLATE.md`** (`## Description` + `## Checklist`; used in ~81% of 2023–2026 merged PRs).
- **Show concise evidence:**
  - Performance PRs: provide a concise before/after summary (not just raw dumps — `lynxlynxlynx` appreciates compact summaries and negative diffstats, #2362, #2509, #2529).
  - Visual/UI/gameplay PRs: include screenshots and comparison against original IE behavior (#2505, #2579).
- **Disclose AI assistance openly.** `PULL_REQUEST_TEMPLATE.md` explicitly welcomes it:
  > *"If you've used AI tools to create the PR, there's no shame, just please be open about it. You are responsible for your contributions, so make sure you understand everything you are proposing. Otherwise you're creating an unfair review burden on the project."*
  - PRs that disclosed AI use and were clean, tested, and understood merged without friction (#2434, #2441).
  - **No AI narration ("Claude-isms") in code comments.** `MarcelHB` (#2504): *"What _was_ is Ok to have in the commit description, but this is pointless and even incomplete bloat."* Comments should explain *why the current code does what it does*, not narrate the diff or old bugs.

## Formatting, style & CI checks
- **C++ (`style.yml`):** Enforces `clang-format` **v17** via `cpp-linter-action` on **changed lines only** (`lines-changed-only: true`); non-conformance fails CI. Run `git clang-format` before pushing.
  - Key `.clang-format` / `.editorconfig` settings: **tabs** (`IndentWidth: 8`, `TabWidth: 8`, `UseTab: ForContinuationAndIndentation`), LF line endings, `ColumnLimit: 0`, `PointerAlignment: Left` (`void* buf`), opening brace on new line for functions / same line for control statements, regrouped & case-sensitively sorted `#include`s (`IncludeBlocks: Regroup`).
- **Python (`gemrb/GUIScripts`, `style.yml`):** Runs `pycodestyle --select=E1,E201,E202,E203,E225 --diff` on changed lines (tabs for indentation).
- **Build & test (`builder.yml`, AppVeyor, Cirrus, SonarCloud):**
  - Must build cleanly on Linux (`g++-9`, `-DUSE_TESTS=ON`, `xvfb-run make test`), macOS (`clang`, `make test`), and Windows (MSVC), plus pass the minimal/demo runtime smoke run.
  - **SonarCloud** comments on every PR; maintainers check Reliability/Quality Gate failures (#2249, #2265). Avoid shadowing warnings, unused variables, and uninitialized reads.
  - **SonarCloud quality gate on new code** (learned on #2588, 2026-12-02): it requires an **A** maintainability rating on the PR's new lines, and a few "critical" smells in a 10-line change are enough to fail it (#2588 failed with rating C on 5 findings). Recent PRs (#2579-#2585) all pass, so a failing gate stands out. The rules that hit us: `cpp:S1231` (`malloc`/`calloc`/`realloc`/`free`) and `cpp:S5025` (raw `new`/`delete`), even where the surrounding GemRB code does exactly that (`MemoryStream` frees a `malloc`'d buffer, `SliceStream` mallocs). In new lines: hold owned objects in `std::unique_ptr` (`std::make_unique`), use containers or an existing owner (`MappedFileMemoryStream`) for buffers, and `nullptr`, not `NULL`. Old lines that the change does not touch are not "new code" and are not counted. **`cpp:S3776` (cognitive complexity over 25)** counts the whole function once the PR touches it (learned on #2612, 2026-12-04): a nested `if` added inside an already long function such as `Game::RestParty` (28 > 25) fails the gate, and `upstream_check.py lint` cannot see it (it checks lines, not functions). In a long function, put new logic in a small `static` helper next to it and keep the call site's shape (`} else if (HasTextDreams()) {`).

## What succeeds (gets merged)
1. **Focused, well-scoped PRs** (or a clean series of dependent commits / stacked PRs, e.g. #2505, #2509–#2570).
2. **Using existing GemRB idioms and helpers** instead of ad-hoc code: e.g. `core->HasFeature(GFFlags::...)` (#2502), `SquaredDistance()` (#2505), `Clamp<>()` (#2509), data-driven 2DA/INI flags rather than hardcoded game checks.
3. **Cross-game awareness:** Checking how a shared C++ or GUIScript change behaves across BG1/BG2/IWD/IWD2/PST/EEs (or clearly noting which games were tested).
4. **Verified builds and real testing** (`make test`, in-game verification, or benchmarks) without adding unnecessary/bogus test scaffolding.
5. **Constructive responsiveness:** Addressing review comments promptly, or honestly stating scope limits (even a clean draft handed off with clear caveats can be merged once verified, #2534).

## What fails (gets rejected, closed, or stalls)
1. **`resolution: AI slop` (5 closed PRs: #2178, #2249, #2265, #2380, #2525):**
   - Submitting code that does not compile or was never actually run (#2178, #2380).
   - Hallucinated symbols/APIs or missing CMake wiring (#2380).
   - Ignoring SonarCloud bugs/typos or pushing to the wrong branch (#2249, #2265).
   - Bundling multiple unrelated fixes with bogus tests and going unresponsive (#2525).
2. **One-game hacks in shared code:** Modifying shared loaders/UI (`BAMImporter`, `BAMFontManager`, `InventoryCommon`) in ways that regress or mis-assume other IE games (#2504, #2052).
3. **Noisy history:** Merge commits from `master` (#1669) or monolithic multi-change commits (#2061).
4. **Duplicated or ad-hoc architecture:** When a cleaner engine-wide mechanism exists (e.g. search paths/unhardcoding in #2430), maintainers prefer closing and reimplementing cleanly.
5. **Unchecked collisions with active refactors:** Check open PRs/branches (e.g. `bradallred`'s GUIScript refactor #1788) before editing heavily refactored areas (#2052, #2061).
6. **Going unresponsive:** Maintainers typically ping once or twice, then close or manually cherry-pick the valid subset (#2068, #2504, #2525).

## Pre-submission checklist for `dsport` upstream PRs
Before opening an upstream PR (such as [Offer the buffered BCS read to GemRB upstream](/tasks/bcs-upstream-patch.md)):
0. Work in its own worktree of the clone, never in `ship` or a copy: `git -C D:\Downloads\gemrb\gemrb fetch upstream`, then `git -C D:\Downloads\gemrb\gemrb worktree add -b pr-<slug> D:\Downloads\gemrb\gemrb-wt\pr-<slug> upstream/master`; build it with `tools/gemrb_build.py D:\Downloads\gemrb\gemrb-wt\pr-<slug> pr-<slug>` (into `D:\Downloads\gemrb\gemrb-build\pr-<slug>`, install `pr-<slug>-install`, shared vcpkg tree; [Building GemRB from source](/reference/gemrb-source-build.md)). Don't run CMake by hand: the tool also puts the shipped SDL2.dll into the install, and with vcpkg's the harness's 13 click scenarios fail for reasons unrelated to the fix. The branch is pushed to `origin` (the user's fork, `austinyw/gemrb`) for the PR; see "Who does what" below for who pushes.
0a. For orientation, read the local GemRB knowledge bundle `D:\Downloads\gemrb\gemrb\.okf\` ([GemRB reference](/reference/gemrb-reference.md)). It is excluded via the clone's `.git/info/exclude` and must never reach a PR: check that `git diff --stat upstream/master` lists no `.okf/` path before handing a branch over.
1. Rebase onto current `gemrb/master` with clean, atomic commits using `<Class::Method>: <summary>` messages.
2. Run `git clang-format` (clang-format 17) and verify zero AI-narration comments in the diff. This PC has no system clang-format and no `git-clang-format` script; `uv pip install --target D:\Downloads\gemrb\tools-cf17 clang-format==17.0.6` provides `D:\Downloads\gemrb\tools-cf17\clang_format\data\bin\clang-format.exe` (installed 2026-12-01). Check changed lines with `clang-format.exe --style=file --lines=<from>:<to> --output-replacements-xml <absolute path to file>`: an empty `<replacements>` list means clean.
3. Build with `-DUSE_TESTS=ON` (`tools/gemrb_build.py ... pr-<slug> -DUSE_TESTS=ON`) and run the tests (`tools/gemrb_build.py <source> pr-<slug> --only test`, not ctest: it passes on unmodified master with 2 known VFS failures, see [Building GemRB from source](/reference/gemrb-source-build.md), "Unit tests"), plus a real in-game check (the harness suite with `DS_GEMRB` on `pr-<slug>-install`). As of 2026-12-01 the in-game check does not work as written: Dark Sun crashes on a master build ([ds-on-gemrb-master](/tasks/ds-on-gemrb-master.md)), so check a master build with GemRB's demo game (`GameType=demo`, `GamePath=<install>\demo`; `tools/gemrb_fullscreen_probe.py` drives it on the hidden desktop) and run the Dark Sun suite on a 0.9.5 backport of the change.
3a. Before blaming the engine for a window or input bug, rule out this PC: WindowBlinds is injected into `gemrb.exe` here (list the process's modules) and changes window frames. A bug that maintainers cannot reproduce on a stock system is not a PR ([upstream-fullscreen-window-size](/tasks/upstream-fullscreen-window-size.md); the window-position follow-up was not submitted for this reason, [upstream-fullscreen-window-position-submit](/tasks/upstream-fullscreen-window-position-submit.md)).
3c. **Only cite supported build paths.** Before naming a build path, platform or script in a PR, reply or issue as something a change must keep working (or as broken), check that GemRB supports it: CI (`.github/workflows`, AppVeyor, Cirrus), `INSTALL`/docs, or a maintainer's word. A file that exists is not a supported path. On #2594 we kept a check for `platforms/apple/CMakeLists.txt` as a standalone project (run by a leftover Xcode build phase) and said it was broken on master; lynx: "that's just a hallucination then, since that's not a supported way to build it. The cmake files under platform are just extra modules" (2026-12-03, [upstream-efx-configure-order-review3-submit](/tasks/upstream-efx-configure-order-review3-submit.md)).
3b. Run `tools/upstream_check.py lint D:\Downloads\gemrb\gemrb-wt\pr-<slug>` and fix every finding: it flags the added C/C++ lines that SonarCloud's gate rejects (the rules above; it reproduces #2588's five findings line for line). Exit 0 is required before `needs-user`. When SonarCloud flags a new kind of issue, add its rule to `RULES` in the tool. It also flags `cpp:S5028` (a new constant `#define`: use `constexpr`, or turn the group of flags it joins into an enum, as upstream does) and a **stale base**: upstream changed a file the branch changes after the branch forked. Rebase then (and again right before the push): on an old base SonarCloud counts the file's old lines as the PR's new code, so code upstream has since fixed fails the gate (#2614, #2616 and #2620 each got `delete` / complexity findings on lines they never touched, 2026-12-04).
4. Fill out `PULL_REQUEST_TEMPLATE.md` with concise numbers/evidence, note broader alternatives neutrally if relevant, and disclose AI assistance openly. **Draft an issue too: GemRB wants the issue opened before the PR** (user, 2026-12-02), from `.github/ISSUE_TEMPLATE/bug_report.md` (or `enhancement.md`), with steps a maintainer can follow on a stock setup; the PR starts with `Fixes #<issue>`. **The issue draft ends with `A fix is ready: PR #<number>.`** (user, 2026-12-04): the user files the issue with the placeholder, opens the PR, then edits the issue to the PR's number (as on #2593, #2595). #2601-#2609 were filed without it and fixed afterwards; edit an issue's body only with `gh issue edit <n> -R gemrb/gemrb --body-file <file>`, never `--body "$(gh issue view ...)"` (PowerShell joins the lines with spaces and splits at the body's quotes: it flattened #2601, restored from its edit history). Keep the PR text to this change: unrelated bugs found on the way get their own issues, not a paragraph in the PR (user, 2026-12-02). **A PR text asks no questions** (user, 2026-12-04): no "Open question:", no "I could not check ...", no asking the maintainers to decide. State what the change does and why, as a fact; where the original engines' behaviour is unknown, pick the behaviour that follows from the change and say so plainly (`pr-next-trigger-object` had an "Open question" about LastTrigger, rewritten before submitting). A choice that really needs an answer goes to the user as a `needs-user` question before the PR text is written. Fill template checkboxes only from facts (e.g. the video backend from the build's `CMakeCache.txt`: `SDL_BACKEND`, `OPENGL_BACKEND`), never by guess. Give the user the texts as files (`D:\Downloads\gemrb\pr-text\<slug>.md`), not terminal output.
5. Watch the GitHub Actions (`style.yml`, `builder.yml`), AppVeyor, and SonarCloud checks after submission. `tools/upstream_check.py sonar <PR number>` prints the quality gate, open issues and hotspots from SonarCloud's public API (exit 0 = gate passed, nothing open); run it once the analysis has run after each push. GitHub Actions on our PRs show `action_required` until a maintainer approves the runs (first-time contributor rule, seen on #2588): not a failure, nothing to fix. To force-push a rewritten branch when the clone has no `origin/pr-<slug>` tracking ref, give the lease explicitly: `git push --force-with-lease=pr-<slug>:<sha from git ls-remote origin pr-<slug>> origin pr-<slug>` (a bare `--force-with-lease` is refused as "stale info").
6. Read review feedback through the REST API, both kinds: `gh api repos/gemrb/gemrb/issues/<n>/comments` (the conversation) and `gh api repos/gemrb/gemrb/pulls/<n>/comments` (inline, with `path`, `line`, `diff_hunk`). `gh pr view <n> --comments` fails on this repo with a Projects (classic) GraphQL deprecation error and prints nothing, which once hid a maintainer's top-level question (#2594, 2026-12-03). `gh api repos/gemrb/gemrb/pulls/<n> --jq .mergeable_state` shows a conflict with master (`dirty`) after a related PR is merged.
7. **Every review round also checks CI** on the PR's current head, and the round's work task names each failure and its cause: `sha=$(gh api repos/gemrb/gemrb/pulls/<n> --jq .head.sha)`, then `gh api "repos/gemrb/gemrb/commits/$sha/check-runs" --jq '.check_runs[] | "\(.name): \(.conclusion)"'` (Actions, SonarCloud) and `gh api "repos/gemrb/gemrb/commits/$sha/status" --jq '.statuses[] | "\(.context): \(.state) \(.description)"'` (AppVeyor). For a failed Actions job, `gh run view <run id> -R gemrb/gemrb --log-failed` shows the error; `gh api repos/gemrb/gemrb/actions/runs/<id>/jobs` with 0 jobs means it never ran (closed while awaiting approval). Known as of 2026-12-03:
   - "Style checks" fails on every PR at "Setup Python" (`Version 3.x with arch x64 not found`) since `a0df8cfca` moved it to `ubuntu-slim`: not our code ([upstream-style-ci-setup-python](/tasks/upstream-style-ci-setup-python.md): the fix is `actions/setup-python@v7` + `python-version: '3.x'`, waiting in [the -submit task](/tasks/upstream-style-ci-setup-python-submit.md)). Until it is fixed, our own clang-format 17 check on changed lines (step 2) is the only style check: never skip it.
   - AppVeyor "unable to build non-mergeable pull request" and no new Actions runs: the PR conflicts with master; rebase it.

## Who does what (user decision, 2026-12-01)
Every upstream PR will be submitted; there is no deadline. **Each PR is two tasks** (user decision, 2026-12-02):
1. **`upstream-<x>`: the work.** `open`, tagged `claude-only`, run on Opus (interactive or an unattended worker: `tools/workers.py` allows `/code-review medium` for this). It makes the change, tests it, commits it on `pr-<x>` in its GemRB worktree ready to push to `origin` (`austinyw/gemrb`), runs `/code-review medium` (never another level) and fixes the findings, passes `tools/upstream_check.py lint`, and writes the issue and PR texts to `D:\Downloads\gemrb\pr-text\`. It ends `done`, not `needs-user`: everything Claude can do is in it, including every review, probe and retest.
2. **`upstream-<x>-submit`: push and open.** The work task files it in its own commit, if it does not exist yet. Short, `needs-user`, `depends_on` the work task. The user pushes the branch and opens the issue, then the PR (`Fixes #<issue>`), then puts the PR number into the issue's closing `A fix is ready: PR #<number>.` line. A short session then checks both against the drafts and the pushed commits (including that line), records the links in [GemRB reference](/reference/gemrb-reference.md) and sets it `done`.

A work task blocked on something only the user can check (e.g. an in-game test on their monitor) still finishes all the rest and files that check as part of the `-submit` task, not as a review left owed. Review comments on an open PR become a new work task.

## Everything verified for real (user instruction, 2026-12-05)
Every upstream MR task (work, review round and `-submit`) MUST verify the bug and the fix for real. No hack stands in for verification:
- **Reproduce the bug as a maintainer would meet it:** a stock setup, the real platform, hardware, game data or file that triggers it, and the shipped code path. No faked platform or cache value (`-DRPI=...`, `FAKE_RPI`), no condition that exists only on this PC (`NoDefaultCurrentDirectoryInExePath`, WindowBlinds, see 3a), no emulation of the code in Python or by reading it, no "not run" or "unverified" review finding standing in for a run.
- **Show the fix on that same path:** before and after, same trigger. A unit test or a throwaway probe counts only when it drives the real code under the real condition, and it backs up the real check rather than replacing it.
- **Cannot verify it (no device, no sample file, no game that hits it)?** Then there is no PR: set `needs-user` asking for what is missing (a sample, hardware, a test on the user's machine), or close the task with that reason. Never submit on reasoning alone.
- The `-submit` session confirms the work task's evidence meets this rule before the user pushes; if it does not, it sends the work back instead.
Closed for this reason on 2026-12-05: [upstream-cmake-rpi-gles-order-submit](/tasks/upstream-cmake-rpi-gles-order-submit.md) (faked `RPI`, no Pi), [upstream-ctest-multiconfig-submit](/tasks/upstream-ctest-multiconfig-submit.md) (fails only with this PC's shell setting), and [upstream-cmake-object-cast-check-submit](/tasks/upstream-cmake-object-cast-check-submit.md) (user's decision).

## Perfect commits: adversarial self-review (user instruction, 2026-12-01)
The commits that become a PR are the project's first impression on the GemRB maintainers and must be perfect. Before setting `needs-user`, review the branch adversarially and as hard as possible, as a maintainer who wants a reason to reject it:
- **Code:** correct for every IE game GemRB supports, not only Dark Sun; no behaviour change beyond the stated fix; no dead code, debug leftovers or AI-narration comments; matches the surrounding code and GemRB idioms; the smallest change that fixes the cause. Where the surrounding code uses manual memory management, the new lines still use modern C++ (`std::unique_ptr`, existing owners): SonarCloud judges the new lines, not the file (`tools/upstream_check.py lint`).
- **Style:** `git clang-format` clean against `upstream/master`; `.editorconfig` (tabs, line endings, no trailing space); naming and include order as in the file it edits.
- **Commit messages:** `<Class::Method>: <summary>` (or the area prefix the history uses for that file), imperative, under ~72 characters; a body that says why and how it was tested; one logical change per commit; no fixups, merges or WIP; AI assistance disclosed in the PR text.
- **Tooling:** run `/code-review medium` on the branch, never `high`, `xhigh` or `max` (user instruction, 2026-12-02: `max` runs used up the 5-hour limit; this replaces the earlier `max` rule, and any task text that still says `max` means `medium`). Always type the level and the target: a bare `/code-review` reuses the last level typed, fix every real finding, then read the full `git log -p upstream/master..` once more as the maintainer would.
- Rewrite history freely until it is right (rebase, squash, reword); nothing is pushed until the user says so.
