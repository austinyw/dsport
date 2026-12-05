---
type: task
title: 'Make the READ FIRST pitfalls line fire for matching tasks'
description: 'kb.read_first never printed a pitfalls line in 40 worker runs: one pitfall bullet cannot hold half of a task''s 8-13 query words.'
status: draft
task_state: done
parent: read-first-usage-check
priority: 3
size: S
touches: [tools/kb.py, .okf/project/task-workflow.md]
verify_none: 'docs lookup tool, no game or scenario input; before/after read_first samples over all open tasks in this file'
tags: [workflow, docs]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-04T22:00:00Z
---

# Make the READ FIRST pitfalls line fire for matching tasks

**Opened (agent, 2026-12-04):** from [read-first-usage-check](/tasks/read-first-usage-check.md).

**Result (2026-12-05):** `kb.pitfall_hits` gives pitfalls its own rule (rare-in-bundle words, not half the
query); 16 of 228 open tasks now get a pitfalls line (before: 1), 14 checked right, 2 loose. Rule and samples in
`.okf/project/task-workflow.md` ("Taking a task", READ FIRST).

Before / after (`kb.read_first`, all 228 open/proposed/in-progress/needs-user tasks, 2026-12-05; bullet lines):
- before: only `ship-getpc-onlyalive` -> 75.
- after: aim-creature-click-player1-queue 26; arena-opening-celgor-swing-flaky 23; ds2-intr-speech-parallel-flake 23;
  ds2-portal-d2rg44-scenario 80; ds2-request-codes-rest 76; harness-aim-view-position 71; havespellres-workaround-drop 24;
  mind-all-copies 24 (loose); multi-platform-builds 63 (loose); ship-getpc-onlyalive 75; sprite3d-thrikreen-gear 27;
  task-verifier-gemini 63; upstream-getpc-onlyalive(-submit) 75; upstream-openal-efx-init-checks 72;
  upstream-openal-efx-state-reset 72. Dropped by the slug rule: upstream-dualclass-lookup-guards-submit -> 57
  (matched `guards` in `talk-range-guards`). One further-concept line lost to the 4-line cap (multi-platform-builds).

**Verifier fail 1 fixed (2026-12-05):** title phrases (2 adjacent-title-word pairs, each rare in the bundle) and a
3-word match needing 2 rare title words; a slug with 2 task words counts as words. Now 18 of 228 tasks (before the
fix 16): added `click-offscreen-flaky-j8` 78,79,81, `harness-start-pos-null-probe` 71 (start.pos), `spell-hit-effects-ds1`
24 ("spell damage shows" in the combat list), `ds2-request-codes-real-scenario` 76 (parallel-run flake met by its
sibling); dropped the loose `mind-all-copies` and `multi-platform-builds`. The `PIT_*` comment's count is fixed.

## Context
`kb.search` scores each `pitfalls.md` bullet as its own unit and keeps only units holding `need` = half the query's
words (`(len(pats)+1)//2`); `kb.task_words` gives 8-13 words, so a bullet needs 4-7 of them. In 40 worker runs
no READ FIRST pitfalls line was printed; even `search(words[:3], ('pitfalls',))` finds 0-2 bullets.

## Approach
- Give the pitfalls source its own rule in `read_first` (e.g. the bullets matching the task's rarest 2-3 words,
  or the section heading of the matching harness/build area), and check samples by hand for wrong pointers.

## Done when
- `kb.py --read-first` prints a pitfalls line for tasks whose area has entries (harness flakes, build), and none
  for the rest; before/after samples in the commit.

## Verifier

### Verifier fail 1 (2026-12-05)

Reasons: The "Done when" asks for a pitfalls line on tasks whose area has pitfalls entries (harness flakes, build) and none for the rest. `kb.pitfall_hits` returns nothing for `click-offscreen-flaky-j8`, the open harness-flake task whose failure is written up word for word in pitfalls.md bullets 78/79/81. It also gives loose pointers for `mind-all-copies` (creature spells) and `multi-platform-builds` (WSL). The recall fix (matching a title phrase like "off screen", or something like it) was moved to the follow-up `read-first-pitfalls-usage` as optional instead of done here. Fix the rule so `click-offscreen-flaky-j8` gets bullets 78/79/81 without new wrong pointers and drop that item from the follow-up, or have the user narrow the "Done when" and state the known misses there. Also, the `PIT_*` comment in tools/kb.py says "Kept 22 of 228 open tasks", but the task file, the docs and my run all give 16: correct it.

- check-done-when: fail - My `kb.read_first` run over all 228 open tasks gives 16 pitfalls lines (before: 1), but `click-offscreen-flaky-j8` (words: harness, flaky, click, target, off, screen) gets `pitfall_hits == []` although pitfalls.md bullets 78/79/81 are about exactly that "click: the target is off screen" flake, and 2 of the 16 lines (`mind-all-copies`, `multi-platform-builds`) point at unrelated entries, so neither "a line for tasks whose area has entries (harness flakes)" nor "none for the rest" holds.
- check-scenarios: n/a - The branch adds or changes no scenario under tests/ (a docs lookup tool, `verify_none` given).
- check-loosened: pass - `git diff main...HEAD --stat -- tests/` prints nothing, so no expect, wait or timeout changed.
- check-todo-delta: n/a - Not a translator task: it changes only tools/kb.py and .okf docs.
- check-followups: fail - The new `read-first-pitfalls-usage.md` is mostly new scope (usage measurement), but its "If recall matters: score adjacent task-title word pairs ... (e.g. "off screen")" item is the fix for this task's own unmet "Done when" (`click-offscreen-flaky-j8` getting no line), handed on as optional.
