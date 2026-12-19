---
type: task
title: 'Rendered sprites: own textures for the 73 recoloured figures and props'
description: 'Seventy-three DS1/DS2/DSO sprites are recolours of a shape that has a turnaround sheet. They get no sheet of their own; their 3D models reuse the base model''s mesh with a texture of their own colours, taken from the sprite pair.'
status: draft
task_state: later
priority: 7
size: L
depends_on: [/tasks/sprite3d-sheet-model-pipeline.md]
touches: []
verify_none: art tooling and review shots only; no build input changes until a figure is called final
tags: [art, sprites, blender]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-18T00:00:00Z
---

# Rendered sprites: own textures for the 73 recoloured figures and props

**Why (user, 2026-12-18):** the last 73 open turnaround tasks were closed without sheets: each has the same outline as a sprite that has one (`work/gemini-web/tools/outlines.py`), in other colours. "We'll just need a separate texture mesh on those models": the variant's model is the base model's mesh with its own texture.

## Blocked on
A base model for each sheet below. Models come from [sprite3d-sheet-model-pipeline](/tasks/sprite3d-sheet-model-pipeline.md) and the `sprite3d-models-*` batches; the only meshes so far are the two thri-kreen pilots ([sprite3d-image-to-mesh-trellis-run](/tasks/sprite3d-image-to-mesh-trellis-run.md), Pixal3D multi-view in ComfyUI, texture from the sheet). Start a group as soon as its base model exists.

## Approach (suggested)
- The base and variant sprites share their outline frame for frame, so pair their pixels: each base colour maps to the variant colour at the same place. Cluster the pairs (Lab) into a small palette map per figure (skin, hair, cloth, metal...).
- Apply the map to the base model's texture: per texel, nearest base cluster, then shift to the variant colour keeping the texel's own light and detail (move the cluster mean, not replace the texel).
- Check every variant by rendering it with `render_sprites.py` at the sprite camera next to its DS sprite; a region whose colours collide (two base clusters map apart) needs a hand mask.
- 13003 bag is the 13002 chest's outline: check whether it is a recolour or another object before texturing it.

## Variants (73, in 31 groups)
| Base task | Shared sheet | Variants |
|---|---|---|
| [ds1-01563-turban-mage](/tasks/turnaround-ds1-01563-turban-mage.md) | `ds1_01563_turban_mage.jpg` | [02219](/tasks/turnaround-ds1-02219-green-desert-mage.md) |
| [ds1-01691-red-slaad](/tasks/turnaround-ds1-01691-red-slaad.md) | `ds1_01691_red_slaad.jpg` | [02076](/tasks/turnaround-ds1-02076-green-slaad.md), [02081](/tasks/turnaround-ds1-02081-blue-slaad.md) |
| [ds2-00025-creature](/tasks/turnaround-ds2-00025-creature.md) | `ds2_00025_creature.jpg` | [02408](/tasks/turnaround-ds2-02408-creature.md), [02412](/tasks/turnaround-ds2-02412-creature.md), [02414](/tasks/turnaround-ds2-02414-creature.md), [02419](/tasks/turnaround-ds2-02419-creature.md), [02439](/tasks/turnaround-ds2-02439-creature.md), [02558](/tasks/turnaround-ds2-02558-creature.md) |
| [ds2-00448-creature](/tasks/turnaround-ds2-00448-creature.md) | `ds2_00448_creature.jpg` | [02416](/tasks/turnaround-ds2-02416-creature.md), [02430](/tasks/turnaround-ds2-02430-creature.md), [02462](/tasks/turnaround-ds2-02462-creature.md), [02463](/tasks/turnaround-ds2-02463-creature.md) |
| [ds2-00592-creature](/tasks/turnaround-ds2-00592-creature.md) | `ds2_00592_creature.jpg` | [02422](/tasks/turnaround-ds2-02422-creature.md), [02423](/tasks/turnaround-ds2-02423-creature.md), [02434](/tasks/turnaround-ds2-02434-creature.md) |
| [ds2-00594-creature](/tasks/turnaround-ds2-00594-creature.md) | `ds2_00594_creature.jpg` | [00651](/tasks/turnaround-ds2-00651-creature.md), [02451](/tasks/turnaround-ds2-02451-creature.md), [02452](/tasks/turnaround-ds2-02452-creature.md) |
| [ds2-00595-creature](/tasks/turnaround-ds2-00595-creature.md) | `ds2_00595_creature.jpg` | [00650](/tasks/turnaround-ds2-00650-creature.md), [02454](/tasks/turnaround-ds2-02454-creature.md), [02455](/tasks/turnaround-ds2-02455-creature.md) |
| [ds2-00596-creature](/tasks/turnaround-ds2-00596-creature.md) | `ds2_00596_creature.jpg` | [02421](/tasks/turnaround-ds2-02421-creature.md), [02428](/tasks/turnaround-ds2-02428-creature.md), [02436](/tasks/turnaround-ds2-02436-creature.md) |
| [ds2-00598-creature](/tasks/turnaround-ds2-00598-creature.md) | `ds2_00598_creature.jpg` | [02429](/tasks/turnaround-ds2-02429-creature.md), [02437](/tasks/turnaround-ds2-02437-creature.md) |
| [ds2-00599-creature](/tasks/turnaround-ds2-00599-creature.md) | `ds2_00599_creature.jpg` | [02426](/tasks/turnaround-ds2-02426-creature.md) |
| [ds2-00692-creature](/tasks/turnaround-ds2-00692-creature.md) | `ds2_00692_creature.jpg` | [02022](/tasks/turnaround-ds2-02022-creature.md) |
| [ds2-00780-creature](/tasks/turnaround-ds2-00780-creature.md) | `ds2_00780_creature.jpg` | [02411](/tasks/turnaround-ds2-02411-creature.md) |
| [ds2-01755-creature](/tasks/turnaround-ds2-01755-creature.md) | `ds2_01755_creature.jpg` | [02843](/tasks/turnaround-ds2-02843-creature.md), [02844](/tasks/turnaround-ds2-02844-creature.md), [02845](/tasks/turnaround-ds2-02845-creature.md), [02846](/tasks/turnaround-ds2-02846-creature.md), [02847](/tasks/turnaround-ds2-02847-creature.md), [02849](/tasks/turnaround-ds2-02849-creature.md), [02895](/tasks/turnaround-ds2-02895-creature.md) |
| [ds2-01756-creature](/tasks/turnaround-ds2-01756-creature.md) | `ds2_01756_creature.jpg` | [01757](/tasks/turnaround-ds2-01757-creature.md), [01758](/tasks/turnaround-ds2-01758-creature.md) |
| [ds2-02410-creature](/tasks/turnaround-ds2-02410-creature.md) | `ds2_02410_creature.jpg` | [02456](/tasks/turnaround-ds2-02456-creature.md) |
| [ds2-02415-creature](/tasks/turnaround-ds2-02415-creature.md) | `ds2_02415_creature.jpg` | [02435](/tasks/turnaround-ds2-02435-creature.md), [02536](/tasks/turnaround-ds2-02536-creature.md) |
| [ds2-02417-creature](/tasks/turnaround-ds2-02417-creature.md) | `ds2_02417_creature.jpg` | [02438](/tasks/turnaround-ds2-02438-creature.md) |
| [ds2-02420-creature](/tasks/turnaround-ds2-02420-creature.md) | `ds2_02420_creature.jpg` | [02427](/tasks/turnaround-ds2-02427-creature.md) |
| [ds2-02432-creature](/tasks/turnaround-ds2-02432-creature.md) | `ds2_02432_creature.jpg` | [02433](/tasks/turnaround-ds2-02433-creature.md) |
| [ds2-02453-creature](/tasks/turnaround-ds2-02453-creature.md) | `ds2_02453_creature.jpg` | [02466](/tasks/turnaround-ds2-02466-creature.md) |
| [ds2-02457-creature](/tasks/turnaround-ds2-02457-creature.md) | `ds2_02457_creature.jpg` | [02413](/tasks/turnaround-ds2-02413-creature.md), [02459](/tasks/turnaround-ds2-02459-creature.md) |
| [ds2-02458-creature](/tasks/turnaround-ds2-02458-creature.md) | `ds2_02458_creature.jpg` | [02460](/tasks/turnaround-ds2-02460-creature.md) |
| [ds2-02464-creature](/tasks/turnaround-ds2-02464-creature.md) | `ds2_02464_creature.jpg` | [00691](/tasks/turnaround-ds2-00691-creature.md), [02409](/tasks/turnaround-ds2-02409-creature.md), [02431](/tasks/turnaround-ds2-02431-creature.md) |
| [ds2-02470-creature](/tasks/turnaround-ds2-02470-creature.md) | `ds2_02470_creature.jpg` | [02471](/tasks/turnaround-ds2-02471-creature.md) |
| [ds2-02475-creature](/tasks/turnaround-ds2-02475-creature.md) | `ds2_02475_creature.jpg` | [02476](/tasks/turnaround-ds2-02476-creature.md) |
| [ds2-02539-creature](/tasks/turnaround-ds2-02539-creature.md) | `ds2_02539_creature.jpg` | [03893](/tasks/turnaround-ds2-03893-creature.md) |
| [ds2-02850-creature](/tasks/turnaround-ds2-02850-creature.md) | `ds2_02850_creature.jpg` | [02852](/tasks/turnaround-ds2-02852-creature.md), [02853](/tasks/turnaround-ds2-02853-creature.md), [02854](/tasks/turnaround-ds2-02854-creature.md), [02855](/tasks/turnaround-ds2-02855-creature.md), [02858](/tasks/turnaround-ds2-02858-creature.md), [02859](/tasks/turnaround-ds2-02859-creature.md), [02860](/tasks/turnaround-ds2-02860-creature.md), [02861](/tasks/turnaround-ds2-02861-creature.md), [02863](/tasks/turnaround-ds2-02863-creature.md) |
| [ds2-02884-creature](/tasks/turnaround-ds2-02884-creature.md) | `ds2_02884_creature.jpg` | [02885](/tasks/turnaround-ds2-02885-creature.md), [02887](/tasks/turnaround-ds2-02887-creature.md), [02888](/tasks/turnaround-ds2-02888-creature.md), [02889](/tasks/turnaround-ds2-02889-creature.md), [02890](/tasks/turnaround-ds2-02890-creature.md), [02891](/tasks/turnaround-ds2-02891-creature.md) |
| [ds2-03605-creature](/tasks/turnaround-ds2-03605-creature.md) | `ds2_03605_creature.jpg` | [03606](/tasks/turnaround-ds2-03606-creature.md) |
| [ds2-03918-creature](/tasks/turnaround-ds2-03918-creature.md) | `ds2_03918_creature.jpg` | [03917](/tasks/turnaround-ds2-03917-creature.md) |
| [dso-13002-box](/tasks/turnaround-dso-13002-box.md) | `dso_13002_box_closed.jpg` | [13003](/tasks/turnaround-dso-13003-bag.md) |

## Done when
Every variant above has a texture file for its base mesh and a review render next to its sprite, checked by eye.
