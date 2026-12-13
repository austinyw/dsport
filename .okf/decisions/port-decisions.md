---
type: decision
title: "Port decisions"
description: "The user's standing decisions for the port: scope order, combat, art, psionics, scripts, plaintext sources, rules direction, licensing."
status: draft
tags: [decisions, scope, rules, licensing]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-11-24T07:51:15Z
sources:
  - id: plan-md
    resource: git:77ea09f:PLAN.md
    title: "PLAN.md §1 (removed; content moved here)"
  - id: features-md
    resource: git:77ea09f:FEATURES.md
    title: "FEATURES.md (removed; ideas moved to /ideas/)"
  - id: session-items
    resource: session:24741933-6db6-4803-9c9f-581007d2c142
    title: "Session 6: item rules"
---

# Port decisions

Decisions made by the user. Change them only when the user does.

| Topic | Decision | Date |
|---|---|---|
| Order | DS1 and DS2 in parallel: agents take DS2 tasks now, not after DS1. DS2 is the more advanced game, and what its port teaches should shape the DS1 port (user, 2026-12-03; was "DS1 first, then DS2", 2026-11-23) ([Phase 5](/tasks/phase-5-ds2.md)) | 2026-12-03 |
| Combat | Real-time with pause ([Combat model](/decisions/combat-model.md)) | 2026-11-23 |
| Art | Upscaled original art (3x) as placeholders | 2026-11-23 |
| Psionics | Faked with innate SPLs and variables | 2026-11-23 |
| Scripts | Translate GPL → native BCS + DLG, because native files can be hand-extended later ([GPL script translation](/translation/gpl-script-translation.md)) | 2026-11-23 |
| Sources | All generated text and scripts come from plaintext source files; end goal: a game owner runs one script → working GemRB files → plays ([Plaintext sources pipeline](/pipeline/plaintext-sources-pipeline.md)) | 2026-11-23 |
| Interaction | BG2-style clicks: talk, else USE, else LOOK; no new UI modes ([Click interaction model](/decisions/click-interaction-model.md)) | 2026-11-24 |
| Items | Keep Dark Sun item stats; convert items and icons; USEWITH handlers become item-gated dialogue replies ([Item conversion](/conversion/item-conversion.md)) | 2026-11-24 |
| Rules direction | Where GemRB/BG and DS interpret 2e differently, lean to BG1/BG2 rules; DS setting content (items, races, classes) is ported as it is; the result should be deadlier than BG for careless players ([idea](/ideas/bg2-like-rules.md), [idea](/ideas/setting-content-as-is.md)) | 2026-11-23 |
| Movement | Jog by default ([Movement run mode](/gameplay/movement-run-mode.md)) | 2026-11-24 |
| Party start | Pre-generated parties first: five parties of four, mixing races, stats, single/multi/dual-class builds and equipment; the player picks one; full chargen later ([DS1 party creation](/tasks/ds1-party-chargen.md)) | 2026-11-26 |
| Chargen rules | DS1's race/class options (incl. multi-class), built the BG2 way (BG2-style rolling, limits and screens) ([DS rule tables](/tasks/ds-rule-tables.md)) | 2026-11-26 |
| Party size | At most 4 (user, 2026-11-27): the cfg sets `MaxPartySize=4` (`build_game.py` `write_cfgs`; darksun `Game.py` passes it to `GameSetPartySize`); scenario `party_size`. GemRB's JoinParty never refuses: past the limit it opens the shared BG `PartyReform` window, which is not styled for Dark Sun. No DS1 script joins an NPC, so that path is unreached. DS1 has no fifth member (user, who has played it, 2026-11-27): there is no way to manage a fifth character, and NPCs at most follow the party for a while, which the port does with follow orders (OR<oid> = 11, e.g. Mow), not JoinParty. The fifth party record and the six-cell ADD/DROP picker in the opends notes do not mean a fifth playable slot. | 2026-11-27 |
| Level cap | DS1 keeps its level-9 cap ([Character rules](/gameplay/character-rules.md)) | 2026-11-26 |
| Chargen psionics | Psionic choices are part of chargen and must be choosable now; their effects may be stubbed until Phase 4 | 2026-11-26 |
| Skills | BG1/BG2 model: thief skills plus weapon proficiencies. Fighter classes get the most proficiency slots; only thief classes get thief skill points; everyone else gets a few slots for one weapon, capped ([Proficiencies and thief skills](/tasks/ds-proficiencies-skills.md)) | 2026-11-26 |
| Art sets | All art offers both DS1 and DS2 versions, even in the DS1 game (portraits first) ([Portraits](/tasks/ds-portraits.md)) | 2026-11-26 |
| DS vs GemRB | Content and look: DS; rules numbers: DS where DS1 has them, BG2 systems fill the gaps; controls and engine mechanics: GemRB/BG2 ([Dark Sun way or GemRB way](/decisions/ds-vs-gemrb.md)) | 2026-11-27 |
| Party display | Every party member is shown on the map (GemRB), not DS's single leader figure | 2026-11-27 |
| Kill XP share | GemRB's rule: the living members split a kill's full XP. DS1 divides by every occupied slot, dead included, and pays only the living, so a dead member's share is lost; the port does not copy that (user, 2026-12-07; [xp-share-ds-divisor](/tasks/xp-share-ds-divisor.md)) | 2026-12-07 |
| DS2 portraits | A DS2 PC's portrait is a face (D2Pnnn), not DS2's full-figure picture; the in-world model follows race, class and sex, but the player may pick any face, however incongruous (user, 2026-12-07; [ds2-pc-figure-portraits](/tasks/ds2-pc-figure-portraits.md)) | 2026-12-07 |
| GemRB version | Players run a released GemRB, never one we ship (user, 2026-12-05: "we will not ship our own gemrb, definitely not"). The port may require a minimum release ("only works with 0.9.6 or newer"); by the time it is playable the next release is out. Fixes we land upstream are validated now on our `ship` build (0.9.5 plus cherry-picked merged upstream commits), and the port-side workarounds for merged fixes are dropped then, not kept until a release. An engine bug with an upstream fix is fixed for players by that fix, never by a port-side workaround: players will not run 0.9.5, and the release may say "you need 0.9.7" (user, 2026-12-07); a fix the user wants before upstream merges it (the fade fix, PR #2653) also goes onto `ship`. | 2026-12-07 |
| DS bugs | Clear DS1 bugs in rules data or scripts are fixed and noted in their concept | 2026-11-27 |
| Click distance | A click on a far object walks the PC there, then the handler runs (GemRB way) | 2026-11-27 |
| Dialog history | DS1/DS2 show only the current dialog page; the port keeps GemRB's scroll-back history in the dialog panel (user, 2026-11-27) ([Dialog continue window](/engine/dialog-continue-window.md)) | 2026-11-27 |
| Game over | **The port's choice, not yet checked against the originals** (agent, 2026-12-12; the user may overrule): the game ends only when every PC is dead (GemRB protagonist mode 2; a dead Player1 alone or an all-unconscious party goes on), and the death screen (DSDeathScreen) reads "Your party has perished." with Load game (when saves exist) / Main menu / Exit game. The DS1/DS2 manuals state no game-over rule and show no death screen; a user play in DOSBox is filed as [ds-party-death-originals-check](/tasks/ds-party-death-originals-check.md) ([ds-party-death-followup](/tasks/ds-party-death-followup.md)) | 2026-12-12 |
| Dialog portraits | Every dialog speaker gets a portrait: DS's own where its dialog sets one, else a new one or a reused one the user picks ([Dialog portrait gaps](/tasks/dialog-portrait-gaps.md)) | 2026-11-27 |

## Licensing
Never ship SSI data: `build/`, `work/` and `extract/` stay local. The demo placeholder UI is CC-BY-SA/OFL. OpenDS and yuan-ti code reused here is MIT (vendored in `tools/vendor`, with its licence). darksun-recompiled has no licence: reference only.
