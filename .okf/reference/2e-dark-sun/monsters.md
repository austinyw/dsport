---
type: reference
title: "2e Dark Sun: monster stat-block pages"
description: "Name -> book and PDF page of every 2e stat block in the Dark Sun books (both Monstrous Compendia first), so creature conversion reads one page per monster."
status: draft
tags: [reference, monsters, sources, 2e]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-11-27T12:00:00Z
sources:
  - id: mc
    resource: "Dark Sun Monstrous Compendium (work/2e-text/monstrous-compendium/)"
  - id: mc2
    resource: "Dark Sun Monstrous Compendium Appendix II: Terrors Beyond Tyr (work/2e-text/monstrous-compendium-appendix-ii/)"
---

# 2e Dark Sun: monster stat-block pages

One line per PDF page that holds a 2e stat block (a `CLIMATE/TERRAIN` line), from `tools/pdf_index.py` (kind `monster` in `work/2e-text/index.txt`). Read `work/2e-text/<book>/p####.txt` for the numbers; nothing is transcribed here. Regenerate the list with `python tools/pdf_index.py --monster-list` after re-indexing.

- **Name**: the page's top caption; after the colon, the column headers of a multi-creature block (the variants). Appendix II pages have no caption, so their names come from the book's contents page (book page + 1 = PDF page, found automatically).
- **(cont.)**: a stat block continuing the previous page's entry. **?**: an adventure's unnamed NPC block.
- Pages are PDF pages (the `p####` file), not printed page numbers.

## Not found as a stat block
- **Silk wyrm**: no stat block in any indexed book. Only encounter tables (MC p7) and the Spinewyrm entry (MC2 p103, "closely related to the silk wyrm") mention it; convert from the spinewyrm or the DS1 data.
- **Kank**: wild kank MC p56, mini-kanks MC p55 (insect swarm); the domestic kank is in the Campaign Setting, Animal, Domestic (p125-126, with erdlu, inix, mekillot), not in Appendix II.
- **Undead** (MC2 contents p120): an overview without stat blocks; Kaisharga p63, Wraith p125 and Thinking Zombie p128 have their own.

## Pages by book

### monstrous-compendium

- p8 Animal, Household: Hurrum, Critic, Renk, Ockn
- p10 Animal, Herd: Kip, Ztal, Jankz
- p12 Antloid, Desert: Dynamis, Soldier, Queen, Worker
- p16 Banshee, Dwarf
- p17 Beetle, Agony
- p18 Bog Wader
- p20 Brambleweed (and Tree): Weed, Tree
- p21 Burnflower
- p22 Cat, Psionic: Tagster, Tigone
- p23 Chnthrang
- p24 Cistern Fiend
- p25 Cloud Ray
- p28 Drake, Air
- p29 Drake, Earth
- p30 Drake, Fire
- p31 Drake, Water
- p32 Dune Runner
- p33 Dune Trapper
- p36 Elemental, Greater Air
- p37 Elemental, Greater Earth
- p38 Elemental, Greater Fire
- p39 Elemental, Greater Water
- p40 Elemental, Lesser Air/Earth: Air, Earth
- p41 Elemental, Lesser Fire/Water: Fire, Water
- p42 Erdland
- p43 Esperweed
- p44 Flailer
- p45 Floater
- p46 Giant, Athasian: Desert, Plains, Beasthead
- p49 Golems, Ash/Chitin: Ash, Chitin
- p50 Golems, Obsidian/Rock: Obsidian, Rock
- p51 Golems, Sand/Wood: Sand, Wood
- p52 Halfling, Renegade
- p53 Hej-kin
- p54 Id Fiend
- p55 Insect Swarm, Athasian: Locusts, Mini-kanks
- p56 Kank, Wild
- p57 Kirre
- p58 Megapede
- p59 Mul, Wild
- p60 Nightmare Beast
- p62 Plant, Carnivorous: Blossomkiller, Dew Fronds, Poisonweed, Strangling vines
- p64 Pterran
- p66 Pterrax
- p67 Pulp Bee
- p68 Pyreen (Peace-bringers)
- p70 Rasclinn
- p71 Razorwing
- p72 Roc, Athasian
- p74 Sand Bride: Sand Mother
- p76 Sand Cactus
- p77 Sand Vortex
- p78 Scrab
- p80 Silt Horror: White Horror, Brown Horror, Gray Horror
- p82 Silt Runner
- p83 Sink Worm
- p84 Sloth, Athasian
- p85 So-ut (Rampager)
- p86 Spider Cactus
- p87 Spider, Crystal
- p88 Spirit of the Land
- p90 TChowb
- p91 Thrax
- p92 Tohr-kreen (Mantis Noble)
- p94 Villichi
- p96 Zhackal
- p97 Zombie Plant

### monstrous-compendium-appendix-ii

- p9 Aarakocra, Athasian
- p11 Animal, Domestic: Aprig, Carru, Mulworm, Sygra
- p15 Baazrag
- p16 Baazrag, Boneclaw
- p17 Bloodgrass
- p20 Cilops
- p21 Crodlu: Heavy Crodlu
- p22 Dagorran
- p23 Dhaot
- p25 Drake, Magma
- p26 Drake, Rain
- p27 Drake, Silt
- p28 Drake, Sun
- p29 Dray
- p31 Drik: High Drik
- p33 Dune Reaper: Drone, Warrior
- p35 Dwarf, Athasian
- p39 Elemental Beast, Air
- p40 Elemental Beast, Earth
- p41 Elemental Beast, Fire
- p42 Elemental Beast, Water
- p43 Elf
- p45 Fael
- p46 Feylaar
- p48 Giant, Shadow
- p50 Golem, Magma
- p51 Golem, Salt
- p52 Gorak
- p53 Half-giant
- p54 Halfling
- p55 Human: Ex-slaves, Herdsmen, Dune Traders, Ex-gladiators, Nobles, Templars
- p60 Jhakar
- p63 Kestrekel
- p64 Klar
- p65 Krag
- p67 Kragling
- p68 Lirr
- p71 Meorty
- p73 Mul
- p75 Nikaal
- p78 Paraelemental Beast, Magma
- p79 Paraelemental Beast, Rain
- p80 Paraelemental Beast, Silt
- p81 Paraelemental Beast, Sun
- p82 Psionocus
- p85 Raaig
- p87 Racked Spirit
- p88 Retriever, Obsidian
- p89 Ruktoi
- p90 Ruvoka: Brajeti, Ethilum, Kaltori, Zathosi
- p91 Sand Howler
- p92 Scorpion: Barbed, Gold
- p93 Seed, Brain
- p94 Silt Horror, Black
- p95 Silt Horror, Magma
- p96 Silt Horror, Red
- p97 Silt Spawn
- p99 Slig
- p101 Spider: Dark, Mountain, Silt
- p103 Spinewyrm
- p104 Ssurran
- p105 Stalking Horror
- p107 Tarek
- p109 Tari: Warrior, Chieftain
- p111 Thri-kreen
- p113 Tohr-kreen (Jez & Jhol): Jez, Jhol
- p115 Tohr-kreen (Tkeech & Tondi): Tkeech, Tondi
- p117 Trin
- p118 Tulk
- p119 Tliz
- p125 Wraith, Athasian
- p127 Xerichou
- p128 Zombie, Thinking

### black-spine

- p263 Ankheg
- p264 Basilisk: Lesser, Greater, Dracolisk
- p265 Beetle, Giant: Bombardier, Boring, Fire, Rhinoceros, Stag, Water
- p267 Behir
- p268 Beholder and Beholder-kin: Beholder, Death Kiss, Eye of the Deep, Gauth, Spectator, Undead
- p272 Beholder and Beholder-kin: Hive Mother, Director, Examiner, Lensman, Overseer, Watcher
- p274 Cave Fisher
- p275 Chimera: Gorgimera
- p276 Cockatrice: Pyrolisk
- p277 Displacer Beast
- p278 Githyanki
- p280 Githzerai
- p282 Hell Hound
- p283 Imp: Quasit
- p284 Intellect Devourer: Adult, Larva
- p285 Invisible Stalker
- p286 Kenku
- p287 Kobold: Urd
- p288 Lizard: Fire, Giant, Minotaur, Subterranean
- p289 Mind Flayer (Illithid)
- p290 Owlbear
- p291 Scorpion: Large, Huge, Giant
- p292 Skeleton: Animal, Monster
- p293 Slaad: Red, Blue
- p294 Spider, Giant: Giant

### city-by-the-silt-sea

- p167 Absalom (Unique Morg)
- p169 Caller in Darkness
- p171 Dragon Beetle
- p173 Dray
- p175 Dregoth the Undead Dragon King
- p177 Dwarf Cursed Dead
- p179 Kalin
- p181 Krag
- p183 Kragling (lesser greater)
- p185 Pit Snatchers
- p187 Sharg
- p189 Silt Serpent
- p191 Silt Spawn
- p193 Venger
- p195 Wall-Walker

### dark-sun-campaign-setting-revised-and-expanded

- p125 Animal, Domestic
- p126 Animal, Domestic (cont.)
- p127 Dregoth, the Undead Dragon King
- p129 Giant, Athasian: Beasthead, Desert, Plains

### dragon-kings

- p155 Dragon of Tyr
- p157 Elemental, Clerical
- p159 Avangion

### dune-trader

- p97 Crodlu

### mind-lords-of-the-last-sea

- p80 Dolphin, Athasian
- p82 Giant, Crag
- p86 Kreel
- p89 Lizard Man, Athasian: Lizard Man, Lizard King
- p91 Puddingfish
- p92 Shark, Athasian
- p93 Skyfish
- p94 Squark

### the-ivory-triangle

- p94 Bloodvine
- p95 Cilops
- p96 Treant, Athasian
- p97 Zombie, Salt

### thri-kreen-of-athas

- p126 Trin
- p127 Jalathgak
- p128 Zik-trinak

### valley-of-dust-and-fire

- p83 Golem, Magma
- p84 Jhakar
- p85 Kaisharga
- p86 Men (Draxans)
- p88 Men (KaArdani)
- p89 Silt Drake
- p90 Silt Horror, Black

### wake-of-the-ravager

- p18 ?
- p19 ?

### windriders-of-the-jagged-cliffs

- p127 Life-Shaped Creations: Transport: Ber-ethern, Yihn-eflan, Gon-evauth, Dhev-sahr
