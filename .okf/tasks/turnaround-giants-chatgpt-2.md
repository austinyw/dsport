---
type: task
title: 'Turnaround sheets: DS2/DSO giants and half-giants in ChatGPT'
description: 'Gemini cannot draw giants (ordinary muscular people every try); ChatGPT did the DS1 three well. The user makes the DS2 and DSO giants and half-giants in ChatGPT from work/chatgpt-giants-2/.'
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
  at: 2026-12-18T14:00:00Z
---

# Turnaround sheets: DS2/DSO giants and half-giants in ChatGPT

## Why
Browser Gemini drew every giant and half-giant as an ordinary muscular person; ChatGPT got the acromegaly look first try for the DS1 three ([turnaround-ds1-giants-chatgpt](turnaround-ds1-giants-chatgpt.md)). Covers:
- [turnaround-ds2-00598-creature](turnaround-ds2-00598-creature.md) (male half-giant)
- [turnaround-ds2-03613-halfgiant-miner-shovel](turnaround-ds2-03613-halfgiant-miner-shovel.md)
- [turnaround-ds2-02783-giant-woman-chair](turnaround-ds2-02783-giant-woman-chair.md) (two sheets: woman in the chair as `ds2_02783_giant_chair.jpg`, the empty chair as `ds2_02783_giant_chair_empty.jpg`)
- [turnaround-dso-20008-halfgiant-male](turnaround-dso-20008-halfgiant-male.md)
- [turnaround-dso-20009-halfgiant-female](turnaround-dso-20009-halfgiant-female.md)

## User steps
`work/chatgpt-giants-2/` (gitignored; rebuilt by `work/gemini-web/tools/make_chatgpt.py giants-2`) holds the six numbered sprites, `00_style_reference.jpg` (the filed 02072 half-giant sheet) and `prompts.txt`. In ChatGPT attach the style reference and one sprite, paste its prompt; drop the downloads in `work/chatgpt-giants-2/results/`.

## Then (Claude)
Match each result by eye, check it against the sprite and the acromegaly rule, file it with `file_batch.py` (EXTRA list), mark each sheet task done, then this one.

## Result
- Done (2026-12-18): all filed from ChatGPT. The user made 00598 and 20008 once (the same half-giant), so both tasks share that sheet; the empty chair is ds2_02783_giant_chair_empty.jpg.
