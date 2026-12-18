---
type: task
title: 'Turnaround sheets: DS2 beasthead giants in ChatGPT'
description: 'The two DS2 beasthead giants (00914 wolf head, 01412 boar head) go to ChatGPT like the other giants; the user makes them from work/chatgpt-giants-3/.'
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
  at: 2026-12-18T15:00:00Z
---

# Turnaround sheets: DS2 beasthead giants in ChatGPT

## Why
Gemini cannot draw giants; ChatGPT did all the others ([turnaround-giants-chatgpt-2](turnaround-giants-chatgpt-2.md)). Covers:
- [turnaround-ds2-00914-creature](turnaround-ds2-00914-creature.md) (beasthead giant: pale wolf head, red loincloth)
- [turnaround-ds2-01412-creature](turnaround-ds2-01412-creature.md) (beasthead giant 2: grey boar head, blue loincloth)

The other giant tasks: 00692 female half-giant is the DSO 20009 character and shares its sheet (filed 2026-12-18); 02022 female giant has 00692's outline in other colours (red hair, dark top), so it is a recolour and gets no sheet of its own unless the user wants one.

## User steps
`work/chatgpt-giants-3/` (gitignored; rebuilt by `work/gemini-web/tools/make_chatgpt.py giants-3`): two numbered sprites, `00_style_reference.jpg`, `prompts.txt`. In ChatGPT attach the style reference and one sprite, paste its prompt; drop the downloads in `work/chatgpt-giants-3/results/`.

## Then (Claude)
Match, check against the sprite, file with `file_batch.py` (EXTRA list), mark both sheet tasks done, then this one.

## Result
- Done (2026-12-18): both beasthead giants made in ChatGPT and filed (00914 wolf head, 01412 boar head).
