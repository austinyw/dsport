"""art-concept-sheets: txt2img concept sheets (front, side, back) through the art/style.json 'concept' job.

    python art/concept/make_sheets.py OUTDIR [subject ...] [--control PNG [--cn-type depth|canny] [--strengths 0.6,0.8]
                                         [--cn-end 0.55]]

--control conditions the sheets on a pose image through the union ControlNet (art-concept-thrikreen-four-arms:
tools/blender/kreen_blockout.py renders kreen_blockout_depth.png for type depth and kreen_blockout_shade.png for
type canny, which goes through ComfyUI's Canny first). Each strength gives its own sheets, NAME_TYPE0.7_SEED.png.
--cn-end lets go of the ControlNet after that fraction of the sampling steps (default 1.0, the whole run), so the late
steps paint free of the blockout's shapes; the sheets are then named NAME_TYPE0.7_end0.55_SEED.png.

Run from the repo root with ComfyUI up (tools/art_style.py --check). No IE game art goes in: IP-Adapter weight 0
(the spec's style_refs are BG/IWD/PST crops). Each sheet NAME_SEED.png gets NAME_SEED.json beside it with the
exact ComfyUI API graph (prompt, negative, seed, models, sampler), which ComfyUI can queue again as is.
"""
import json
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'tools'))
import art_style  # noqa: E402

UNION_TYPES = {'depth': 'depth', 'canny': 'canny/lineart/anime_lineart/mlsd'}  # SetUnionControlNetType names
SEEDS = [18071995, 424242, 1066]
VIEWS = 'three views side by side: front view, side view, back view, same pose in each, A-pose, arms away from body'
BODY_NEG = ('wings, insect wings, multiple characters, crowd, extra people, background figures, scenery, landscape, '
            'dynamic pose, action pose, cropped, cut off feet, cut off head, text, caption, lettering, doodles')
GEAR_NEG = 'person, hands, character, scenery, landscape, cropped, cut off'
# The briefs: DS1 sprite and box-art traits (silhouette, colours), in words only.
SUBJECTS = {
    'thrikreen': ('body', 'a thri-kreen warrior, a tall mantis-like insectoid humanoid with exactly four arms '
                  '(two upper arms and two lower arms) and two digitigrade legs, sandy yellow-green chitin '
                  'exoskeleton, triangular insect head with large compound eyes and mandibles, antennae, '
                  'no wings, no clothing, carrying a bone gythka polearm'),
    'templar_guard': ('body', 'a human templar guard of a desert city-state, bald head, bronze tanned skin, '
                      'sleeveless rust-red and ochre tabard over a leather harness, hide bracers and sandals, '
                      'bone and leather shoulder guard, holding a wooden spear'),
    'bone_shield': ('gear', 'a round bone shield made of lashed giant-beast bones and a stretched hide face, '
                    'bleached bone white and tan hide, leather straps'),
    'obsidian_sword': ('gear', 'a wooden-hafted sword with a row of black glassy obsidian shards set as its edge, '
                       'wrapped leather grip, bone pommel'),
}


def prompt(kind, subject, s):
    light, palette = s['light']['prompt'], s['palette']['keywords']
    if kind == 'body':
        return (f'character concept sheet of {subject}, {VIEWS}, full body, plain light grey background, '
                f'hand-painted fantasy RPG concept art, {light}, {palette}')
    return (f'item concept sheet of {subject}, three views side by side: front view, side view, back view, '
            f'single object, isolated on plain light grey background, hand-painted fantasy RPG concept art, '
            f'{light}, {palette}')


def opt(argv, name, default):
    """Pop '--NAME VALUE' out of ARGV; return VALUE (DEFAULT when absent)."""
    if name not in argv:
        return default
    i = argv.index(name)
    val = argv[i + 1]
    del argv[i:i + 2]
    return val


def main(argv):
    argv = list(argv)
    control = opt(argv, '--control', None)
    cn_type = opt(argv, '--cn-type', 'depth')
    strengths = [float(x) for x in opt(argv, '--strengths', '0.7').split(',')] if control else [0.0]
    cn_end = float(opt(argv, '--cn-end', '1.0'))
    if not 0.0 < cn_end <= 1.0:
        sys.exit('--cn-end takes a fraction of the steps: above 0, at most 1')
    out = argv[0]
    os.makedirs(out, exist_ok=True)
    s = art_style.load()
    ctl = art_style._upload(s['comfyui']['url'], control) if control else None
    for name in argv[1:] or SUBJECTS:
        kind, subject = SUBJECTS[name]
        for strength, seed in ((st, sd) for st in strengths for sd in SEEDS):
            j = art_style.job('concept', subject, s)
            j.update(prompt=prompt(kind, subject, s), seed=seed, ipadapter_weight=0.0, width=1344, height=768,
                     negative=j['negative'] + ', ' + (BODY_NEG if kind == 'body' else GEAR_NEG))
            tag = ''
            if control:
                j.update(controlnet_strength=strength, controlnet_type=UNION_TYPES[cn_type],
                         controlnet_end=cn_end,
                         controlnet_preprocess='canny' if cn_type == 'canny' else None)
                tag = f'_{cn_type}{strength:g}' + (f'_end{cn_end:g}' if cn_end < 1.0 else '')
            g = art_style.graph(j, control=ctl)
            base = os.path.join(out, f'{name}{tag}_{seed}')
            with open(base + '.json', 'w') as f:
                json.dump({'prompt': g, 'subject': name, 'seed': seed, 'control': control}, f, indent=1)
            secs = art_style.run_graph(s['comfyui']['url'], g, base + '.png')
            print(f'{base}.png  {secs:.0f} s', flush=True)
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
