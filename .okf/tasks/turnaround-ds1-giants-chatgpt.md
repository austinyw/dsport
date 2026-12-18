---
type: task
title: 'Turnaround sheets: DS1 giants and half-giants in ChatGPT'
description: 'Gemini failed the acromegaly look on 01781 male giant, 02072 half-giant male and 02074 half-giant woman (ordinary muscular people every try); the user makes these three in ChatGPT instead, from work/chatgpt-giants/.'
status: draft
task_state: done
priority: 7
size: S
depends_on: []
touches: []
verify_none: 'dev art turnaround sheets in art/turnaround_sheets/, not a game build input'
tags: [art, turnaround, needs-user]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-18T12:00:00Z
---

# Turnaround sheets: DS1 giants and half-giants in ChatGPT

## Why
Browser Gemini (`@dark_fantasy_sprite`) drew these as ordinary muscular people with normal faces in batches 13 and 14 (2026-12-18), even with ACROMEGALY spelled out (long oval face, jutting jaw, huge hands and feet) and "the description wins over the sprite's proportions". The user is trying ChatGPT for them. Covers:
- [turnaround-ds1-01781-male-giant](turnaround-ds1-01781-male-giant.md) (no tusks, mouth hanging open)
- [turnaround-ds1-02072-halfgiant-male](turnaround-ds1-02072-halfgiant-male.md)
- [turnaround-ds1-02074-halfgiant-woman](turnaround-ds1-02074-halfgiant-woman.md)

## User steps
`work/chatgpt-giants/` (gitignored) holds the three numbered sprites, `00_style_reference.jpg` (the filed 02093 mul sheet, since ChatGPT has no `@dark_fantasy_sprite` gem) and `prompts.txt` (one prompt per subject: description, layout rules, style). In ChatGPT attach the style reference and one sprite, paste its prompt; drop the downloads in `work/chatgpt-giants/results/`.

## Then (Claude)
Match each result by eye, check it against the sprite and the acromegaly rule, copy it to `art/turnaround_sheets/` under the sheet task's file name, mark that task done with a result line, and mark this one done when all three are filed.

## Result
- Done (2026-12-18): the user made all three in ChatGPT (1672x941 PNG, saved as JPG); the user found them "MUCH better" than Gemini, and they show the acromegaly look (long faces, heavy jaws, huge hands and feet). Filed under the three sheet tasks.
