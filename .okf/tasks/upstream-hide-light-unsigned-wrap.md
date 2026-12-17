---
type: task
title: 'GemRB: hiding on a spot darker than 43 always succeeds (unsigned wrap in TryToHide)'
description: 'Actor::TryToHide computes light_diff and chance in ieDword: below lightness 43 (lightness - ref_lightness) wraps, so the chance is about 10^7 and any thief hides there whatever the skill. Port stealth (thief-stealth-mode) inherits it.'
status: draft
task_state: done
verify_none: 'upstream GemRB fix; its proof is a stock BG2/BG2:EE run of tools/gemrb_hide_light_bg2ee_test.py outside the suite (results below); no port game input changed'
parent: thief-stealth-mode
priority: 6
size: S
touches: []
tags: [upstream, thief, rules]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-11T17:00:00Z
---

# GemRB: hiding on a dark spot always succeeds (unsigned wrap in TryToHide)

## Found (thief-stealth-mode, 2026-12-11; read, not yet run)
- ship `core/Scriptable/Actor.cpp` `Actor::TryToHide` (`:11032-11033`; master has the same two lines): `ieDword light_diff = int((lightness - ref_lightness) * 100 / (100 - ref_lightness)) / 2; ieDword chance = (100 - light_diff) * skill / 100;` with `lightness`, `ref_lightness` (43) and `skill` unsigned.
- For lightness < 43 the subtraction wraps; the same 32-bit arithmetic gives chance 24865823 at lightness 0 and skill 162 (and 10549317 for skill 200, 31647168 for skill 30): every d100 roll passes. At 43 and above it is sane (skill 162: 162 at 43, 139 at 60, 81 at 100).
- Darker should help a thief, but not to a certainty whatever the skill.

## Do
- Prove it on a stock game first (memory "Upstream: verify for real"): a thief with low Hide in Shadows in a dark spot of a BG2 area hides every time; then the fix (signed arithmetic, chance clamped to 0-100 or the intended curve).
- Port scope check (memory "Upstream: port scope only"): the port's thieves hide through this code, so it applies; the user decides whether it is worth a PR.

## Done when
An upstream PR (work task + `-submit` task per the upstream workflow) or a recorded decision not to.

## Result (2026-12-12)
Result: PR ready on branch `pr-hide-light-unsigned-wrap` (D:\Downloads\gemrb\gemrb-wt\pr-hide-light-unsigned-wrap, signed commit 23e893934 on upstream/master 009a63434, 3 lines in `Actor.cpp`: `ref_lightness`, `lightness` and `light_diff` become `int`). Issue and PR texts: `D:\Downloads\gemrb\pr-text\pr-hide-light-unsigned-wrap.md`. The user pushes and opens them: [upstream-hide-light-unsigned-wrap-submit](/tasks/upstream-hide-light-unsigned-wrap-submit.md).
- Proof on the stock games, `tools/gemrb_hide_light_bg2ee_test.py` (new game, IMOEN15 alone, moved to AR2006 before `EnterGame`; 60 `Hide()` per spot, 7 s wait after a failure; spots from the shipped AR2006LM.BMP: dark (216,486) lightness 23, bright (552,390) 50-54):

| Game (skill) | spot | master | fix | expected with the fix |
|---|---|---|---|---|
| BG2:EE (25) | dark | 60/60 | 18/60 | ~28% |
| BG2:EE (25) | bright | 10/60 | 18/60 | ~22% (same code path) |
| BG2 (22) | dark | 60/60 | 10/60 | ~24% |
| BG2 (22) | bright | 15/60 | 11/60 | ~19% (same code path) |

- Checks: clang-format 17 on the changed lines: empty replacements; `upstream_check.py lint`: 0 findings; unit tests (`-DUSE_TESTS=ON`, `--only test`): 280 passed, 0 known failures; `/code-review medium` on the commit: the fix is correct for lightness 0-100. Its main finding (a tinted spot can return a negative lightness; the first commit message claimed "up to 1.37 x") led to a reworded message and the proposed follow-up [upstream-light-level-tint-negative](/tasks/upstream-light-level-tint-negative.md), which also lists the other pre-existing findings (seen-but-still-hides, R/B weights). Nit not taken: the double truncating division keeps master's rounding.
- Port scope: the port's thieves hide through this code (task "Do"); IWD2 computes its first-hide chance separately, and its tint case is in the follow-up.
- Driving pitfalls found on the way (chained `SetTimer` stalls, stdout lost on kill, one-round lockout after a failed hide, avoiding AR0602's cutscene without a ModPath) are in `.okf/project/pitfalls.md`.
