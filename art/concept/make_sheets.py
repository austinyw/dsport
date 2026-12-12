"""art-concept-sheets: txt2img concept sheets (front, side, back) through the art/style.json 'concept' job.

    python art/concept/make_sheets.py OUTDIR [subject ...]

Run from the repo root with ComfyUI up (tools/art_style.py --check). No IE game art goes in: IP-Adapter weight 0
(the spec's style_refs are BG/IWD/PST crops). Each sheet NAME_SEED.png gets NAME_SEED.json beside it with the
exact ComfyUI API graph (prompt, negative, seed, models, sampler), which ComfyUI can queue again as is.
"""
import json
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'tools'))
import art_style  # noqa: E402

SEEDS = [18071995, 424242, 1066]
VIEWS = 'three views side by side: front view, side view, back view, same pose in each, A-pose, arms away from body'
BODY_NEG = ('wings, insect wings, multiple characters, crowd, extra people, background figures, scenery, landscape, '
            'dynamic pose, action pose, cropped, cut off feet, cut off head')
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


def main(argv):
    out = argv[0]
    os.makedirs(out, exist_ok=True)
    s = art_style.load()
    for name in argv[1:] or SUBJECTS:
        kind, subject = SUBJECTS[name]
        for seed in SEEDS:
            j = art_style.job('concept', subject, s)
            j.update(prompt=prompt(kind, subject, s), seed=seed, ipadapter_weight=0.0, width=1344, height=768,
                     negative=j['negative'] + ', ' + (BODY_NEG if kind == 'body' else GEAR_NEG))
            g = art_style.graph(j)
            base = os.path.join(out, f'{name}_{seed}')
            with open(base + '.json', 'w') as f:
                json.dump({'prompt': g, 'subject': name, 'seed': seed}, f, indent=1)
            secs = art_style.run_graph(s['comfyui']['url'], g, base + '.png')
            print(f'{base}.png  {secs:.0f} s', flush=True)
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
