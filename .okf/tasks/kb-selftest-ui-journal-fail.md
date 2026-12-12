---
type: task
title: 'kb.py --selftest fails on old ui-journal-window words'
description: 'kb.py --selftest on main prints FAIL old ui-journal-window words: no facts bullet (got 0.469, want 0); a pitfall/facts scoring check drifted, likely after a docs change.'
status: draft
task_state: done
priority: 5
size: S
parent: kb-section-output-size
touches: [tools/kb.py]
tags: [process, kb]
verify: ['tools/kb.py --selftest']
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

**Result (agent, 2026-12-12):** the check was out of date, so the threshold stays as it is. The 0.469 hit is gemrb-facts.md line 123 (can a window background or button picture be scaled? No; panels are a background plus rim pieces, `DSUIMix.Frame`), added in c491ee4a (art-ui-panels, 2026-12-06), and it is a correct READ FIRST hit for UI mix journal window frame words. The selftest now checks that the hit is not the old CaseSensitive misfire (line 136) and, when there is a hit, that it is a window bullet: `kb.py --selftest` -> `selftest ok` (before: `FAIL ... got 0.469 want 0`).
