---
type: task
title: 'kb.py --selftest fails on old ui-journal-window words'
description: 'kb.py --selftest on main prints FAIL old ui-journal-window words: no facts bullet (got 0.469, want 0); a pitfall/facts scoring check drifted, likely after a docs change.'
status: draft
task_state: proposed
priority: 5
size: S
parent: kb-section-output-size
touches: [tools/kb.py]
tags: [process, kb]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-11T12:00:00Z
---

# kb.py --selftest fails on old ui-journal-window words

**Opened (agent, 2026-12-11):** from [kb-section-output-size](/tasks/kb-section-output-size.md).

## Why
`tools/kb.py --selftest` on main (checked 2026-12-11, before kb-section-output-size's change) ends `selftest FAILED` with `FAIL old ui-journal-window words: no facts bullet (was the CaseSensitive line): got 0.469 want 0`. The `section` checks pass; this is the READ FIRST facts/pitfall scoring. A gemrb-facts.md bullet added since the check was written probably now matches those task words. A failing selftest hides new regressions.

## Do
- Find which facts bullet now scores 0.469 for those words, and decide whether the hit is right (update the check) or a false READ FIRST (tune the threshold).

## Done when
`kb.py --selftest` passes, and the result says which of the two it was.
