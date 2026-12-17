---
type: reference
title: 'Free 3D art assets: candidates and licences'
description: 'Survey (2026-12-10) of free meshes, rigs, animations, creatures, gear and materials for the rendered sprites, with each licence as read on the asset''s own page and what it lets us ship (committed BAMs in a CC BY-SA 4.0 repo); verdicts per role.'
status: draft
tags: [art, sprites, blender, licence, reference]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-10T12:00:00Z
sources:
  - id: quaternius-ual
    resource: https://quaternius.com/packs/universalanimationlibrary.html
    title: 'Quaternius: Universal Animation Library (read 2026-12-10), plus itch page and UAL2 page'
  - id: quaternius-qal
    resource: https://quaternius.com/license.html
    title: 'Quaternius Asset License QAL v1.0 (read 2026-12-10, last updated 2026-08-28)'
  - id: kaykit-anims
    resource: https://kaylousberg.itch.io/kaykit-character-animations
    title: 'KayKit Character Animations (read 2026-12-10)'
  - id: cmu-mocap-readme
    resource: https://github.com/una-dinosauria/cmu-mocap/blob/master/READMEFIRST.txt
    title: 'cgspeed BVH conversion of the CMU database, README quoting the CMU terms (read 2026-12-10; mocap.cs.cmu.edu failed its TLS check)'
  - id: mpfb-docs
    resource: https://static.makehumancommunity.org/mpfb/docs/rigging_posing.html
    title: 'MPFB docs: rigging and posing, Mixamo, BVH poses news, selling FAQ (read 2026-12-10)'
  - id: style100
    resource: https://www.ianxmason.com/100style/
    title: '100STYLE dataset page (read 2026-12-10)'
---

# Free 3D art assets: candidates and licences

Survey for [art-free-assets-survey](/tasks/art-free-assets-survey.md), read 2026-12-10. Nothing was downloaded. Each licence was read on the asset's own page (or the creator's licence page), not from a store tag; contents that a page does not list are marked unverified.

## What we would ship, and what that allows
- **Route:** committed BAMs rendered from the models ([sprite3d-build-route](/tasks/sprite3d-build-route.md)); the models, rigs and clips stay outside the repo (like the voice pack zip in `extract/voices/`). The repo's own non-code assets are **CC BY-SA 4.0** (README "Licensing"), so the rendered BAMs would be released under it.
- **CC0** (Quaternius older packs, KayKit, Kenney, Poly Haven, ambientCG, MPFB core assets): no conditions. Fine.
- **CC BY / CC BY 4.0** (Sketchfab and Poly Pizza items, 100STYLE): fine; credit each in a README line or an attribution file, as for the voices.
- **CC BY-SA**: fine (same terms as the repo; BY-SA 3.0 adaptations may use 4.0).
- **Non-commercial (NC)**: excluded. CC BY-SA 4.0 lets anyone reuse the BAMs commercially, which an NC source forbids.
- **QAL** (Quaternius Asset License v1.0, the newer Quaternius kits such as Characters - Fantasy Races): use, modify, commercial use, no credit; renders count as a "Product" that may be distributed and sublicensed; forbids redistributing the assets themselves "regardless of how much the Assets have been modified". Rendered BAMs look allowed, but the licence does not say whether CC BY-SA on the renders is fine: ask the author before using a QAL kit. No AI-training clause.
- **AI training** (a style LoRA on our own samples): no source above forbids it; recheck any non-CC0 asset whose renders would go into training.
- **Excluded:** Mixamo (needs an Adobe account, declined 2026-12-02); Bandai Namco Research Motion dataset (CC BY-NC 4.0); Sketchfab "Mutant Mantis" (CC BY-NC-SA); paid packs (Synty and others).

## Bodies and rigs (humans, elves, dwarves...)
| Candidate | Licence | Contents | Fit |
|---|---|---|---|
| MPFB / MakeHuman (in use) | core assets CC0 ("Yes" to selling); community clothes/hair keep their own licence | parametric bodies, `default` / `default no toes` rig, Rigify, a Mixamo route | already wired (`--body mpfb`); realistic proportions suit the IE look |
| [Quaternius Universal Base Characters](https://quaternius.com/packs/universalbasecharacters.html) (Aug 2025) | CC0 | 6 bases (superhero/regular/teen, m/f), 20 hairstyles, ~13k tris, humanoid rig matching the UAL clips; free portion, rest via Patreon | untextured bases; only useful as the UAL's native rig |
| [Quaternius Characters - Fantasy Races](https://quaternius.com/packs/charactersfantasyraces.html) (Nov 2026) | QAL | 12 rigged models, 5 races (not named on the page) | stylised; QAL question above |
| [KayKit Adventurers](https://kaylousberg.itch.io/kaykit-adventurers) | CC0 ("please don't resell unmodified copies") | free tier: 5 rigged chibi characters + weapons; FBX/glTF | chibi proportions: wrong for IE sprites |

**Verdict:** keep MPFB for humanoid bodies. Free stylised characters would change the look and gain nothing.

## Animations (the weak spot today)
| Candidate | Licence | Contents | Retarget to MPFB |
|---|---|---|---|
| [KayKit Character Animations](https://kaylousberg.itch.io/kaykit-character-animations) | CC0 | free tier 150+ clips (14 MB, FBX/glTF): idle, walk, run, hit, death, 1H/2H/unarmed/dual melee, block, bow/shoot, spellcast, sit, lie down; Rig_Medium / Rig_Large | clip names unverified; covers nearly every IE stance except get-up; stylised timing |
| [Quaternius Universal Animation Library](https://quaternius.com/packs/universalanimationlibrary.html) 1 (2025, v3.0 2026-06) | CC0 | 120+ clips; free Standard = 45; full $9.99, .blend source $14.99: 8-way locomotion, combat, death, sitting, emotes | "universal humanoid rig", Mixamo-compatible naming per itch (bone names unverified) |
| [Quaternius UAL 2](https://quaternius.com/packs/universalanimationlibrary2.html) (Jan 2026) | CC0 | 130+ clips; free portion: melee 3- and 4-hit combos split into hits with recoveries | same rig |
| [CMU mocap, cgspeed BVH](https://sites.google.com/a/cgspeed.com/cgspeed/motion-capture) | "free for use in research and commercial projects worldwide"; credit appreciated | 2500 motions, BVH 120 fps, T-pose frame 0, MotionBuilder names (Hips, LeftUpLeg, LeftArm, LeftForeArm...) | realistic; little weapon combat; needs cleanup (noise, finger joints) |
| [100STYLE](https://www.ianxmason.com/100style/) | CC BY 4.0 | 4M frames, 100 locomotion styles (walk/run/sidestep/idle), BVH 60 fps; retargeted FBX at github.com/orangeduck/100style-retarget | locomotion only (stride, limp, proud, sneaky...) |

- **Retargeting:** MPFB documents no general BVH or clip retargeting: only static MakeHuman BVH poses (default skeleton, "well enough for static posing") and a Mixamo round trip (excluded). We would sample a clip's bone rotations per frame onto MPFB's bones ourselves, as `render_sprites.py`'s `Retarget` class already does for the mannequin, or use a Blender retarget add-on (e.g. BVH Retargeter, formerly MakeWalk, GPL). Bone maps from cgspeed and UAL names to `MPFB_BONES` are short.
- **Verdict:** a real win. KayKit's free set alone covers stand, ready, walk, attacks, cast, hit, die and lie down; UAL2 adds better melee; CMU/100STYLE give realistic walks. Get-up can be the lie-down clip played backwards. Trial one clip set on MPFB before committing to it.

### Trial on MPFB (art-trial-free-animations, 2026-12-11)
- **Downloads** (in `extract/art-free/<pack>/`, never committed): KayKit free 1.1 (14.9 MB), UAL1 Standard (15.9 MB), UAL2 Standard (18.7 MB), all three from itch.io's free "no thanks, just take me to the downloads" flow (scriptable: POST `<game>/download_url` with the page's `csrf_token`, open the returned page in the same cookie session, then POST `<game>/file/<upload_id>?source=game_download` with that page's token; no `key` parameter, the session carries it, and the page key expires in about 16 s). CMU BVH from the github.com/una-dinosauria/cmu-mocap mirror (02_01 walk, 02_07 swordplay, 137_41 strong-man wait, 120_03 cast spell, 90_16 fall on face, 140_06 idle); 100STYLE from Zenodo record 8127870 (`100STYLE.zip` is 1.47 GB; HTTP Range reads fetch single members: Neutral_FW/ID, Proud_FW, Old_FW, Heavyset_FW, `Frame_Cuts.csv`).
- **Clip names (verified):** KayKit Rig_Medium: General (Idle_A/B, Hit_A/B, Death_A/B, Spawn, Throw, Use_Item), MovementBasic (Walking_A/B/C, Running_A/B, Jump_*), CombatMelee (Melee_1H/2H/Dualwield_Attack_Chop/Slice/Stab, Block, Unarmed punch/kick), CombatRanged (Ranged_Magic_Spellcasting...), Special (Skeletons_*). UAL1 Standard (43): Idle_Loop, Walk_Loop, Walk_Formal_Loop, Sword_Attack, Sword_Idle, Spell_Simple_Enter/Shoot/Exit, Hit_Chest, Hit_Head, Death01, Punch_Jab/Cross, Roll, Sitting_*. UAL2 Standard (43): Sword_Regular_A/B/C (+ _Rec recoveries), Sword_Heavy_Combo, Sword_Block, Hit_Knockback, Idle_Shield_*, LayToIdle (a get-up), Zombie_*. No UAL2 death.
- **Bone maps** (canonical: MPFB): hips: `root`, spine: `spine04`, chest: `spine02`, neck: `neck01`, head: `head`, upper arm/forearm/hand: `upperarm01`/`lowerarm01`/`wrist`, thigh/shin/foot: `upperleg01`/`lowerleg01`/`foot` (`.L`/`.R`). UAL (Unreal names): pelvis, spine_01, spine_03, neck_01, Head, upperarm_l, lowerarm_l, hand_l, thigh_l, calf_l, foot_l, toes ball_l. KayKit: hips, spine, chest, head (no neck), upperarm.l, lowerarm.l, wrist.l, upperleg.l, lowerleg.l, foot.l, toes.l. CMU: Hips, Spine, Spine1, Neck, Head, LeftArm, LeftForeArm, LeftHand, LeftUpLeg, LeftLeg, LeftFoot, LeftToeBase. 100STYLE: Hips, Chest2, Chest4, Neck, Head, LeftShoulder (upper arm; LeftCollar is the clavicle), LeftElbow, LeftWrist, LeftHip, LeftKnee, LeftAnkle, LeftToe. All in `tools/blender/clip_trial.py` (`RIGS`, `MPFB`).
- **Retarget** (`clip_trial.py`): world orientation deltas with a rest swing on the limbs (sources rest in a T-pose, MPFB in an A-pose); limb directions taken joint to joint, because a glTF bone keeps its node axes (its Y need not run along the limb: the first try with bone Y axes threw KayKit's arms overhead). Check: every limb's direction on MPFB matches the source's to 0.0 degrees in all 21 clips (`limb_miss_deg` in clips.json), so what the sheets show is the source motion.
- **Findings** (sheets in `work/review/art-trial-free-animations/`, d1 SW and d6 E, today's MPFB renders on top):
  - KayKit is stylised for its chunky rig: arms held out and swung far back in the walk, idle and attack; on MPFB's realistic proportions they read as flailing. Its death (Death_A, a fall onto the back) is clean.
  - UAL1 reads natural: Walk_Loop, Idle_Loop and Death01 (a twisting fall that ends flat on the back) are the best of the trial; Sword_Attack is played from a sideways fencing stance (the hips turn about 90 degrees), so the swing faces off-screen in some directions.
  - UAL2 Sword_Regular_A is a short low lunge (6 source frames, stretched to 10); Hit_Knockback is strong.
  - CMU 02_01 gives a natural walk; the 90_16 fall window (auto-detected from the hips' drop) includes the jump before the fall, so it needs a hand-picked window; 137_41's 2 s idle is not a closed loop.
  - 100STYLE: the Neutral_FW stride drifts in heading within one cycle (the figure turns about 45 degrees), Old_FW raises one arm; Proud_FW is usable. Locomotion only.
  - Timing: a clip squeezed into today's frame counts plays faster (clips.json `speed`: walks 1.4-1.8x, UAL1 Death01 4x, CMU fall 2.9x); idles played at their own length (16-37 frames) because 12 frames made them 2.5-5x fast. Adopting a clip means letting stand (and maybe die) have more frames.
- **Credit lines** (in the credits if adopted): "The data used in this project was obtained from mocap.cs.cmu.edu. The database was created with funding from NSF EIA-0196217." (CMU's requested wording, READMEFIRST.txt) (appreciated, BVH conversion by Bruce Hahne / cgspeed); "100STYLE dataset, Ian Mason, Sebastian Starke, Taku Komura (2022), CC BY 4.0" (required). KayKit and UAL are CC0 (credit to Kay Lousberg and Quaternius optional).

**User decision (2026-12-12):** no free clip is adopted; all trial clips were judged very bad, and the figures keep the hand-keyed poses ([art-adopt-free-animations](/tasks/art-adopt-free-animations.md), rejected).

## Non-humans (thri-kreen, desert beasts)
Nothing named thri-kreen or "mantis warrior" exists free; no rigged upright four-armed mantis man was found.
| Candidate | Licence | Notes |
|---|---|---|
| [Sketchfab "walking reptisect"](https://sketchfab.com/models/1aff07ce7a2149f6a2603a151d4923af) (Stan_Vanhoof) | CC BY | lizard/mantis humanoid with a humanoid walk, 1 animation, ~45k faces; two arms; closest fit |
| [Sketchfab "Humanoid Mantis"](https://sketchfab.com/3d-models/3d17ec872ff8478f81520567ece561d8) (Gabriel.G.Mora) | CC BY | ~4.8k faces, static, low poly student model |
| [Sketchfab "Molting Husk"](https://sketchfab.com/3d-models/0e666090f6fd45b280730db98f287e65) (Pigcraft) | CC BY | four thin arms, upright, static, 1.9M faces; made "with AI assistance" and also sold on Fab: provenance doubtful |
| [Quaternius Ultimate Monsters](https://quaternius.com/packs/ultimatemonsters.html) (2022) | CC0 | 50 animated monsters; species not listed: check for insects/scorpions in the download |
| [Quaternius Ultimate Animated Animals](https://quaternius.com/packs/ultimateanimatedanimals.html) | CC0 | 12 animals, 12+ clips each (attack, death, walk); likely mammals |
| [Poly Pizza "Praying Mantis"](https://poly.pizza/m/bm9Q0hKjcVC), ["Giant Spider"](https://poly.pizza/m/9fqCbuOA75f) | CC BY 3.0 | static low poly insects |

**Verdict:** the thri-kreen stays our own model ([sprite3d-thrikreen-model-rework](/tasks/sprite3d-thrikreen-model-rework.md) or image-to-mesh); the CC BY mantis models are at most a sculpt reference or a base to rework. Desert beasts: check Ultimate Monsters first. Sketchfab downloads need a (free) account.

### Ultimate Monsters checked (art-trial-free-creatures, 2026-12-11)
**Getting it:** quaternius.com's button opens a Google Drive folder (`18m4KpzpEzhC9wl7jzr6dUc0N8Jozr79C`: `Big/`, `Blob/`, `Flying/`, each with Blends, FBX, glTF, OBJ), but Drive answered "Quota exceeded" for every file. Poly Pizza hosts the same models one by one (CC0, creator Quaternius): its search page embeds `__SERVER_APP_STATE__` JSON whose `previewUrl` `static.poly.pizza/<uuid>.webp` gives the model at `<uuid>.glb`. 41 of the 50 were found by exact title and are in `extract/art-free/ultimate-monsters/` (`polypizza_ids.json` maps file to Poly Pizza id); same-named models from other Quaternius packs came along and are told apart by their clip set. Sheet: `work/review/ultimate-monsters.png`.

**The 50 (Drive listing) and their clips:** one clip set per group, every model in a group has the same clips.
- *Big* (16, humanoid-ish, 43-98 joints, 5-8k tris; Death, Duck, HitReact, Idle, Jump, Jump_Idle, Jump_Land, No, Punch, Run, Walk, Wave, Weapon, Yes): Alien, Birb, BlueDemon (+Run2), Bunny, Cactoro, Demon, Dino, Fish, Frog, Monkroose, MushroomKing, Ninja, Orc, Orc_Skull, Tribal, Yeti.
- *Blob* (17, a head on feet, 4-12 joints, 1.2-5k tris; Bite_Front, Dance, Death, HitRecieve, Idle, Jump, No, Walk, Yes): Alien, Birb, Cactoro, Cat, Chicken, Dog, Fish, GreenBlob, GreenSpikyBlob, Mushnub, Mushnub_Evolved, Ninja, Orc, Pigeon, PinkBlob, Wizard, Yeti.
- *Flying* (17, hovering, 13-129 joints, 2.3-7.4k tris; Death, Fast_Flying, Flying_Idle, Headbutt, HitReact, No, Punch, Yes): Alpaking, Alpaking_Evolved, Armabee, Armabee_Evolved, Demon, Dragon, Dragon_Evolved, Ghost, Ghost_Skull, Glub, Glub_Evolved, Goleling, Goleling_Evolved, Hywirl, Pigeon, Squidle, Tribal.
- Not on Poly Pizza (only on Drive): Big Birb, Fish, Orc_Skull, Tribal; Blob Dog, Fish, Orc, PinkBlob; Flying Pigeon. None is a desert beast.

**Fit for DS:** none as it is. The whole pack is chibi: big round heads, huge cartoon eyes, toy proportions (see the sheet). There is no insect walker, scorpion, spider, mantis, beetle, worm or lizard. The nearest DS creature for each plausible one, as a *rig/clip donor* (re-sculpted body) only:

| Model (group) | Would stand in for | Why / problem |
|---|---|---|
| Dino (Big) | ssurran (DS1 type 19) | the only reptile: upright, tail, Weapon/Punch/Death clips; chibi dinosaur head |
| Dragon, Dragon_Evolved (Flying) | wyvern (DS1 type 26) | winged reptile with flying attack clips; no tail sting, cute face |
| GreenBlob, GreenSpikyBlob (Blob) | Dagolar / Tyrian slime (type 22) | shapeless blob with Bite_Front/Death; remove the eye |
| Ghost, Ghost_Skull (Flying) | shadow (types 13/15) | dark floating silhouette; DS1's shadows walk |
| Armabee, Armabee_Evolved (Flying) | insect swarm (type 0) | the only insect, a round cartoon bee; a swarm is better as particles |
| Demon (Big), Demon (Flying) | babau (3), vrock (25) | horned humanoid / winged imp; small and cute |

Nothing for the thri-kreen, kank, scorpions, spiders, mastyrial, bulette or dune reaper. **Verdict:** Ultimate Monsters does not supply DS desert beasts; at most the Dino rig as a start for a ssurran. Desert beasts stay our own models or image-to-mesh. Ultimate Animated Animals (mammals) was not checked.

**User decision (2026-12-12):** Ultimate Monsters dropped (no ssurran from its Dino rig); the Sketchfab reptisect is not used, since Sketchfab needs an Epic account the user won't make ([art-reptisect-thrikreen-reference](/tasks/art-reptisect-thrikreen-reference.md), rejected).

## Gear (weapons, shields, helmets)
| Candidate | Licence | Contents |
|---|---|---|
| [KayKit Fantasy Weapons Bits](https://kaylousberg.itch.io/fantasy-weapons-bits) | CC0 | free tier 25+: swords, axes, hammers, bows, staves, spears, fist weapons, shields; one gradient atlas; OBJ/FBX/glTF |
| [Quaternius Modular Weapons Pack](https://quaternius.com/packs/medievalweapons.html) | CC0 | 24: swords, daggers, bows, shields, hammers; untextured |
| [Quaternius Fantasy Props MegaKit](https://quaternius.com/packs/fantasypropsmegakit.html) | CC0 | 211 props incl. weapons and tools; free portion not itemised |
| Quaternius "Bone", "Large Bone", "Skull" on [Poly Pizza](https://poly.pizza/search/bone) | CC0 (Bone, on its page) | single bones: parts for bone clubs or trophies |

No obsidian, bone-sword, sling, chitin or hide-shield models found. **Verdict:** partial. The shapes (sword, axe, spear, bow, shield) can replace our primitive placeholders, re-materialed as bone, obsidian or wood; slings and Athasian specials stay hand-made.

**Gear trialled** ([art-trial-free-gear](/tasks/art-trial-free-gear.md), 2026-12-11): Fantasy Weapons Bits sits behind itch.io's download button (not fetched by the worker); the CC0 [KayKit Adventurers Character Pack 1.0](https://github.com/KayKit-Game-Assets/KayKit-Character-Pack-Adventures-1.0) on GitHub has the same style's swords, axes, dagger, four shields, staff and crossbow (no spear or bow). Quaternius' Drive was over quota; its weapons are on Poly Pizza one by one (CC0: Sword, Axe, Axe Double, Spear, Wooden Bow, Shield, Shield Round). Fitted and re-materialed by `tools/blender/gear_trial.py`; sheet `work/review/art-trial-free-gear/gear-sheet.png`. KayKit's chunky shapes read best at sprite size; Quaternius blades are 2-3 px thin. Pick: [art-free-gear-adopt](/tasks/art-free-gear-adopt.md).

**User picks (2026-12-12):** sword quat_b (bone), axe quat_b (double obsidian), spear quat_a (obsidian), shield quat_b (obsidian); bow quat_a (wooden recurve). No KayKit pick ([art-free-gear-adopt](/tasks/art-free-gear-adopt.md)).

**Adopted (2026-12-12):** the five picked GLBs are committed in `art/gear3d/` (CC0, credits in `art/gear3d/CREDITS.md`), so a render needs no download. `render_sprites.py` `FREE_GEAR` names them; `gear_object` builds the primitive placeholder, fits the mesh into its frame and re-materials it (`tools/blender/free_gear.py`, shared with `gear_trial.py`): obsidian in the `metal` role, bone `minor`, wood `leather` (`FREE_MATS`), with a bone/wood grain when there is no grime or paint pass. The item's hard-class material keeps the item's material name, so `render_items.py`'s recolours still reach it. The other GEAR items (shortsword, dagger, mace, halberd, staff, crossbow, sling, chatkcha, helmet) stay primitives.

## Materials
- [Poly Haven](https://polyhaven.com/license) ("all licensed as CC0"): `aerial_sand`, `coast_sand_02`/`_04`, `brown_mud_dry`, `aerial_rocks_01`/`_02`, `bark_willow_02`, `bark_brown_02`, `beam_wall_01`, `brown_leather`, `clay_plaster`, `clay_block_wall`.
- [ambientCG](https://docs.ambientcg.com/license/) ("CC0 1.0 Universal"): sand grounds (`Ground054`, `Ground080`, `Ground093C`...), `Leather026`-`Leather039`, `Clay005`-`Clay009`, `Wood092`-`Wood099`, sandstone bricks (`Bricks083`, `Bricks084`).
- None on either site for bone, obsidian, chitin or hide; those stay procedural shaders. At sprite size (~100 px figures) a texture matters less than its colour; useful mainly for leather, wood and props.
- Trial (art-trial-free-materials, 2026-12-11; sheet `work/review/art-trial-free-materials/`, `tools/blender/material_trial.py`): `brown_leather`, `Leather026`, `bark_brown_02`, `Wood092`, `aerial_sand`, `clay_plaster` (1k, in `extract/art-free/materials/`). On the figure the grain is invisible and the clown palette (sprite3d.clown: role shades by luminance, hue from the CRE) erases nearly every difference from the flat colour, gear included; `Leather026` renders near black, `bark_brown_02` grey and mottled, `Wood092` clean; `aerial_sand` is pale grey (needs a tint), `clay_plaster` a featureless slab beside the kit's mudbrick. Adoption waits on the user: [art-free-materials-adopt](/tasks/art-free-materials-adopt.md).
- Procedural wear (sprite3d-grime-pass, 2026-12-12): `render_sprites.py --grime G` (dust film, sun bleach on faces turned up, noise patches and scuffs on a `rest` position attribute, dirt at the feet and hands from a `grime` vertex attribute, duller metal). The clown palette keeps only luminance, stretched per role, so an even film or tint vanishes: only contrast within a role shows (patches, scuffs, dark boots). G 1 is visible at game zoom, 0.5 barely; sheets `work/review/sprite3d-grime-pass/` (`tools/grime_review.py`), level pending [sprite3d-grime-choice](/tasks/sprite3d-grime-choice.md).

**User decision (2026-12-12):** keep all procedural materials for figures, gear and areas; no CC0 textures adopted ([art-free-materials-adopt](/tasks/art-free-materials-adopt.md), done).

## Not covered
itch.io browse pages, OpenGameArt search and Blender Studio returned HTTP 403 to the fetcher; the CMU FAQ failed its TLS check (its terms are quoted from the cgspeed mirror). itch.io was covered only through the KayKit and Quaternius pack pages. Clip names, bone names and creature species need the downloads.

## Answer
Free assets replace **animation** (most of it) and the **shapes of most gear**, and give **materials**. They do not replace the **human bodies** (MPFB stays; it is CC0 too) or the **thri-kreen** (nothing fits). Downloads worth trying: [art-free-assets-downloads](/tasks/art-free-assets-downloads.md).
