---
type: task
title: 'Rethink the page cut before a random fork in a player reply'
description: 'flush_at_random cuts a reply''s carried sentence into its own page because menu_trans used to keep only one random case; now every case is its own reply, so the cut may be unneeded.'
status: draft
task_state: done
priority: 4
size: S
depends_on: []
touches: [tools/translate/dlgbuild.py]
tags: [translator, dialogs]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-03T12:00:00Z
---

# Rethink the page cut before a random fork in a player reply

## Goal
A player reply whose text runs into a random fork shows each case as one page, with no extra page for the finished sentences, if that reads better.

## Context
[dialog-split-sentence-random](/tasks/dialog-split-sentence-random.md) added `flush_at_random` / `flush_prefix(keep_tail=True)` in `tools/translate/dlgbuild.py`. In a player reply, the finished sentences before a random fork become a page of their own, because `menu_trans` then kept only one case. Since [dialog-reply-random-outcome](/tasks/dialog-reply-random-outcome.md) (`exclusive_alts`), every case is its own reply, so the whole carried text could go into each case like it does outside replies. The cost: the carried text is copied into every case state (bigger `.d`, possibly over the page limit).

## Approach
Make `flush_at_random` return False (or drop it), rebuild, compare the G0220001 'Goodbye.' pages and the `.d` size, and keep whichever reads better. Run `dialog_*` scenarios.

## Done when
A decision with numbers in the task file; if changed, the scenarios pass and there is no new TOO BIG.

## Depends on
- None

## Result (2026-12-03)
Dropped the cut: `flush_at_random`, `flush_prefix(keep_tail=)` and `SENTENCE_BREAK` are gone from `tools/translate/dlgbuild.py`, so a random IF / IFCOMPARE carries the prefix into each case in a player reply too, as it does elsewhere.
- G0220001's 'Goodbye.' reply: before, one reply -> a "You may wish to visit Larissa's wagon ... future." page -> three random farewell pages (two pages). Now three mutually exclusive 'Goodbye.' replies (`exclusive_alts`), each to one page "You may wish to visit Larissa's wagon. She is a seer ... into the future. / Goodbye, and may your boots be free of sand." (one page, about 170 characters). It reads as one remark, like outside replies.
- G0220001: 498 states (was 515), `.d` 705,004 bytes (was 694,470).
- All dialogs: `.d` total 111,450,972 bytes (was 111,409,450, +0.04%). Ten dialogs changed, all slightly bigger (G0220001, G1750001, G1830001, S0226201, S02281C4, S02291CE, S022E13C, S1839CCC, S183B0BE, S184E627; the largest +10 KB). No TOO BIG dialog before or after.
- Scenarios: `harness.py --all` 123/123 (start_menu flaky in parallel, passed on rerun); both `dialog_*` pass. No scenario reaches G0220001's farewell (RandomNum is not fixable from a scenario; dialog-split-sentence-random), so the check is the built `.d` above.
