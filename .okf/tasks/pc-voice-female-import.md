---
type: task
title: 'Female PC voice: convert the downloaded CC0 set into the build'
description: 'Once the user has downloaded a free female voice pack, map its clips to the IE sound slots that male001 uses, add the set to the build and add IE_SEX 2 to PC_VOICES.'
status: draft
task_state: needs-user
parent: pc-voice-female
priority: 4
size: S
depends_on: [pc-voice-female.md]
touches: [gemrb/GUIScripts/darksun/DSCharGenRules.py, tools/build_game.py]
tags: [chargen, audio]
verify: [pc_voice_sets, chargen_rules]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-04T16:00:00Z
---

# Female PC voice: import

## Goal
Women PCs get a female voice set from the CC0 pack the user chose in [pc-voice-female](/tasks/pc-voice-female.md).

## Context
- The demo's `male001` set has `male001d/f/g/h/i/j/k.ogg` (`demo/sounds/`). `build_game.py` Stage B copies `demo/sounds` into the game folder. Check which IE sound slots those suffixes fill before you map the new clips.
- Candidate pack: Cici Fyre's "Female RPG Voice Starter Pack" (CC0): attack, damaged, healed, jump and spell lines in three voices.

## Approach
1. Read the user's answers in `pc-voice-female` (which voice, and where the zip is).
2. Convert the chosen clips to `.ogg` (or `.wav`) named `<set><suffix>` for the matching slots; leave out slots with no fitting clip.
3. Add the files to the build next to the demo sounds and credit them (CC0 needs no credit, but name the source in the build notes).
4. Set `PC_VOICES = {1: "male001", 2: "<set>"}` and update `pc_voice_sets` and `chargen_rules` to check women's voice.

## Done when
A female PC plays the new clips in the game, and `pc_voice_sets` and `chargen_rules` pass.

## Answers (user, 2026-12-04)
- Zip: main checkout `extract/voices/RPG Voice Starter Pack.zip` (see [pc-voice-female](/tasks/pc-voice-female.md), "Answers"). Read it from there in the build like other `extract/` data; do not commit the zip.
- **All three voices (`Type 1`, `Type 2`, `Type 3`) become sets** (e.g. three set names with the `male001` suffix scheme), offered as options. If chargen has a voice choice, list all three for women; if it has none, women get the first set by default and the other two are selectable wherever the port picks a PC's voice set (say which in the task result). Do not ask which one: all three.
- Licence CC0: shipping the converted files is fine; add a credit line for Cici Fyre in the build notes.

## Result (2026-12-05)
`build_game.install_voices` (Stage B, DS1 and DS2) converts the pack's three voices into `female1`-`female3` (float WAV -> 16-bit PCM, 7 clips each: a attack1 battle cry; i/j/k attack2, attack3, jump1 command; l/e/m damaged1-3 damage, hurt, dying; no select/bored/healed slot). Chargen has no voice choice, so women get `female1` by default (`PC_VOICES`); `female2`/`female3` are selectable through a draft's optional `voice` key (`PC_VOICE_SETS`, checked by `ValidateDraft`, applied by `FinalizePC` -> `SetPCVoice(slot, voice)`); a chargen picker is [pc-voice-choice-ui](/tasks/pc-voice-choice-ui.md). Credit in README. `pc_voice_sets` and `chargen_rules` pass; DS1 suite 134/134; DS2 suite 14/17 with the same three failures as main's baseline (ds2_allegiance, ds2_death_give, ds2_journal_end). Clips are checked as resources, not heard.

## Verifier

### Verifier fail 1 (2026-12-05)

Reasons: the verifier passed it, but session.py finish refused: ale-import: ds2: accepted failures (they fail in main's baseline too): ds2_allegiance, ds2_death_give, ds2_journal_end pc-voice-female-import: merge conflict in .okf/engine/gemrb-facts.md, .okf/tasks/index.md: aborted. In the worktree run `git merge main`, resolve, retest, commit, then finish again. Auto-merging .okf/engine/gemrb-facts.md CONFLICT (content): Merge conflict in .okf/engine/gemrb-facts.md Auto-merging .okf/project/pitfalls.md Auto-merging .okf/tasks/index.md CONFLICT (content): Merge conflict in .okf/tasks/index.md Automatic merge failed; fix conflicts and then commit the result.

- check-done-when: pass - I rebuilt with `tools/build_game.py` (exit 0, "21 female PC voice clips (Cici Fyre, CC0)"), then ran `harness.py --all pc_voice_sets chargen_rules` ("2/2 passed"); a scratch run where the game fired VerbalConstant 9/18/32 on the woman PC in slot 2 logged "Searching for 'female1a' / Found 'female1a.wav' in 'Sounds'" (also `female1l` and `female1i`), so the engine finds and loads her new clips, and `female1a.wav` is a valid 16-bit 44.1 kHz WAV.
- check-scenarios: pass - `pc_voice_sets` checks the pregen party built by the game's own new-game setup, and `chargen_rules` extends its existing direct `FinalizePC` check (chargen has no voice screen yet; the picker is filed as pc-voice-choice-ui), asserting the default `female1` is picked by sex, a man is refused a female set, and all 21 built clips exist as resources.
- check-loosened: pass - `git diff main...HEAD -- tests/` shows only stricter checks: chargen_rules' `v3 != 'male001'` became an exact `('male001','female1','female3')` match plus resource checks, and only pc_voice_sets' "about" text changed.
- check-todo-delta: n/a - this is not a translator task; it changes chargen rules and the build's voice import only.
- check-followups: pass - pc-voice-choice-ui (a chargen voice picker) is new scope, since the task's answers allow "women get the first set by default" when chargen has no choice, and receipt-new-module-scope is a suite-gate tooling bug outside this task.

### Verifier fail 2 (2026-12-05)

Reasons: Main has moved on since the merge commit f67ebb0 (e8759df and others), and `git merge-tree --write-tree HEAD main` reports "CONFLICT (content): Merge conflict in .okf/tasks/index.md", so `session.py finish` will abort again as it did in verifier fail 1. In the worktree, run `git merge main`, resolve `.okf/tasks/index.md`, rerun `pc_voice_sets` and `chargen_rules`, commit, and finish straight away. The feature itself checked out: build OK, 2/2 scenarios pass, clips are valid.

- check-done-when: pass - My rebuild exited 0 and built 21 female clips, `harness.py --all pc_voice_sets chargen_rules` gave "2/2 passed", and the sampled `female1`–`female3` WAVs are valid 16-bit 44.1 kHz files (not played in-game: my scratch run was blocked).
- check-scenarios: pass - `pc_voice_sets` checks the party the game's own new-game setup creates, and `chargen_rules` checks voices through `FinalizePC`/`ValidateDraft` (a voice picker is filed as pc-voice-choice-ui) and checks that all 21 clips exist as resources.
- check-loosened: pass - `git diff main...HEAD -- tests/` only tightens `v3 != 'male001'` into an exact `('male001','female1','female3')` match plus clip checks, and changes `pc_voice_sets`' "about" text.
- check-todo-delta: n/a - This is not a translator task: it changes chargen rules and the build's voice import.
- check-followups: pass - pc-voice-choice-ui (a chargen voice picker) is new scope, since the answers allow women the first set by default, and receipt-new-module-scope is a tooling bug outside this task.

**Question (workers.py):** the verifier sent this task back 2 times. Fix it by hand, rewrite its "Done when", or merge it anyway (`session.py finish --force`, yours alone)?
