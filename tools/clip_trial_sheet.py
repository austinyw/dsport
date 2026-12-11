"""Review sheets for the free-animation trial (tools/blender/clip_trial.py), beside today's MPFB renders.

usage: clip_trial_sheet.py TODAY_DIR TRIAL_DIR OUT_DIR [--scale N]

TODAY_DIR: render_sprites.py --body mpfb frames (<seq>_d<dir>_<k>.png); TRIAL_DIR: clip_trial.py's frames and
clips.json. Per stance, OUT_DIR gets <stance>.png (one row per set and direction, today's first, the frames left
to right, every cell cropped to the same box) and <stance>.gif (every row's cell side by side, playing at 15 fps,
the GemRB creature rate, each row looping at its own length).
"""
import argparse, json, os

from PIL import Image, ImageDraw

GROUND = (112, 98, 80, 255)                 # a sand-coloured ground, as the figure stands on in DS1
LABEL_W = 120


def load(path):
    return Image.open(path).convert('RGBA') if os.path.exists(path) else None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('today'), ap.add_argument('trial'), ap.add_argument('out')
    ap.add_argument('--scale', type=int, default=2)
    a = ap.parse_args()
    info = json.load(open(os.path.join(a.trial, 'clips.json'), encoding='utf-8'))
    os.makedirs(a.out, exist_ok=True)
    stances = {}
    for c in info['clips']:
        stances.setdefault(c['stance'].split('_')[0], []).append(c)
    for stance, clips in stances.items():
        today = json.load(open(os.path.join(a.today, 'frames.json'), encoding='utf-8'))['seqs'][stance]
        rows = []                                    # (label, [frames]); a stand row runs at its clip's own length
        for d in info['dirs']:
            rows.append((f'today d{d}', [load(os.path.join(a.today, f'{stance}_d{d}_{k:02d}.png'))
                                         for k in range(today)]))
            for c in clips:
                rows.append((f'{c["set"]}{c["stance"][len(stance):]} d{d}',
                             [load(os.path.join(a.trial, f'{c["set"]}_{c["stance"]}_d{d}_{k:02d}.png'))
                              for k in range(c['frames'])]))
        n = max(len(fr) for _, fr in rows)
        boxes = [im.getbbox() for _, fr in rows for im in fr if im and im.getbbox()]
        x0, y0 = min(b[0] for b in boxes) - 4, min(b[1] for b in boxes) - 4
        x1, y1 = max(b[2] for b in boxes) + 4, max(b[3] for b in boxes) + 4
        cw, ch = (x1 - x0) * a.scale, (y1 - y0) * a.scale

        def cell(im):
            c = Image.new('RGBA', (x1 - x0, y1 - y0), GROUND)
            if im:
                c.alpha_composite(im.crop((x0, y0, x1, y1)))
            return c.resize((cw, ch), Image.NEAREST)
        sheet = Image.new('RGBA', (LABEL_W + n * cw, len(rows) * ch), (40, 40, 40, 255))
        dr = ImageDraw.Draw(sheet)
        for r, (label, fr) in enumerate(rows):
            dr.text((4, r * ch + ch // 2 - 6), label, fill=(255, 255, 255, 255))
            for k, im in enumerate(fr):
                sheet.paste(cell(im), (LABEL_W + k * cw, r * ch))
        sheet.save(os.path.join(a.out, f'{stance}.png'))
        # the GIF: one column per row of the sheet, labels on top
        gw = len(rows) * cw
        frames = []
        for k in range(n):
            g = Image.new('RGBA', (gw, ch + 14), (40, 40, 40, 255))
            gd = ImageDraw.Draw(g)
            for r, (label, fr) in enumerate(rows):
                gd.text((r * cw + 2, 1), label, fill=(255, 255, 255, 255))
                g.paste(cell(fr[k % len(fr)]), (r * cw, 14))
            frames.append(g.convert('RGB'))
        frames[0].save(os.path.join(a.out, f'{stance}.gif'), save_all=True, append_images=frames[1:],
                       duration=1000 // 15, loop=0)
        print('sheet', stance, len(rows), 'rows', n, 'frames')


if __name__ == '__main__':
    main()
