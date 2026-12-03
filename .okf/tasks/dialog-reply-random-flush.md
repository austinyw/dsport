---
type: task
title: 'Rethink the page cut before a random fork in a player reply'
description: 'flush_at_random cuts a reply''s carried sentence into its own page because menu_trans used to keep only one random case; now every case is its own reply, so the cut may be unneeded.'
status: draft
task_state: open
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
