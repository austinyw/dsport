"""Generate 16:9 4-view @dark_fantasy_oil turnaround sheets locally via ComfyUI (Qwen-Image-Edit-2509 FP8).

Reads art/style.json's `turnaround_qwen` job and runs Qwen-Image-Edit-2509 + Qwen2.5-VL-7B + Lightning 8-step LoRA
over the ComfyUI HTTP API, using the upscaled DS pixel-art sprite(s) as image1 and an existing @dark_fantasy_oil
reference sheet as image2.

Examples (run from the repo root with ComfyUI running at http://127.0.0.1:8188):
    .venv/Scripts/python.exe tools/art_turnarounds.py --trial
    .venv/Scripts/python.exe tools/art_turnarounds.py --sprites extract/ds1/img/segobjex/bmp/00278.png \\
        --kind prop --subject "tall rounded oblong dark purple-grey desert boulder leaning slightly right in ochre sand" \\
        --out art/turnaround_sheets/ds1_00278_boulder.jpg
    .venv/Scripts/python.exe tools/art_turnarounds.py --sprites extract/ds1/img/segobjex/bmp/00384_0.png \\
        extract/ds1/img/segobjex/bmp/00384_1.png extract/ds1/img/segobjex/bmp/00384_2.png \\
        --kind character --mode twostage --subject "Athasian desert human woman" \\
        --out art/turnaround_sheets/ds1_00384_human_woman.jpg
"""
import argparse
import html
import os
import sys
import tempfile
import time

from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, '..'))
sys.path.insert(0, HERE)
import art_style  # noqa: E402

MAGENTA_NOTE = (
    ' The bright magenta pixels in the pixel-art reference are dark shadow/shading placeholders '
    'from an unloaded game palette—render them as dark umber shadows and earth tones, never pink or magenta.'
)

DEFAULT_CHAR_STYLE_REF = os.path.join(ROOT, 'art', 'turnaround_sheets', 'ds1_00150_human_male.jpg')
DEFAULT_PROP_STYLE_REF = os.path.join(ROOT, 'art', 'turnaround_sheets', 'ds1_00150_human_male.jpg')

TRIAL_CASES = (
    {
        'id': 'ds1_00278_boulder',
        'kind': 'prop',
        'sprites': ('extract/ds1/img/segobjex/bmp/00278.png',),
        'subject': (
            'tall, smooth-contoured rounded oblong dark purplish-grey desert boulder leaning slightly '
            'to the right, rising out of a small mound of warm burnt-ochre desert sand at its base'
        ),
    },
    {
        'id': 'ds1_00384_human_woman',
        'kind': 'character',
        'sprites': (
            'extract/ds1/img/segobjex/bmp/00384_0.png',
            'extract/ds1/img/segobjex/bmp/00384_1.png',
            'extract/ds1/img/segobjex/bmp/00384_2.png',
        ),
        'subject': (
            'Athasian desert human woman with shoulder-length golden-blonde hair, tanned skin, '
            'dark charcoal leather warrior top and loincloth/briefs, green-and-silver wrist bracers, '
            'silver knee guards, and dark brown leather boots'
        ),
    },
)


def _resolve(path):
    if os.path.isabs(path):
        return path
    p = os.path.join(ROOT, path)
    if os.path.exists(p):
        return p
    # Fallback to main checkout when running inside a git worktree where gitignored art/ or extract/ lives in main
    git_dir = os.path.join(ROOT, '.git')
    if os.path.isfile(git_dir):
        txt = open(git_dir, encoding='utf-8').read().strip()
        if txt.startswith('gitdir:'):
            gd = txt.split(':', 1)[1].strip()
            if not os.path.isabs(gd):
                gd = os.path.normpath(os.path.join(ROOT, gd))
            main_root = os.path.normpath(os.path.join(gd, '..', '..', '..'))
            mp = os.path.join(main_root, path)
            if os.path.exists(mp):
                return mp
    return p


def build_sprite_strip(sprite_paths, out_path, scale=8, bg_rgb=(181, 158, 122), pre_upscale='xbrz'):
    """Upscale one or more DS sprites into a padded horizontal strip.
    pre_upscale='xbrz' smooths jagged pixel stairs (4x xBRZ + 2x Lanczos) so Qwen doesn't copy pixel blocks.
    Returns (out_path, has_magenta)."""
    imgs = []
    has_magenta = False
    for sp in sprite_paths:
        im = Image.open(_resolve(sp)).convert('RGBA')
        for r, g, b, a in im.getdata():
            if a > 0 and r > 240 and g < 20 and b > 240:
                has_magenta = True
                break
        bg = Image.new('RGBA', im.size, bg_rgb + (255,))
        comp = Image.alpha_composite(bg, im)
        w, h = comp.size
        if pre_upscale == 'xbrz':
            import xbrz
            up = xbrz.scale_pillow(comp, 4).convert('RGB')
            if scale != 4:
                up = up.resize((w * scale, h * scale), Image.Resampling.LANCZOS)
            imgs.append(up)
        else:
            imgs.append(comp.convert('RGB').resize((w * scale, h * scale), Image.Resampling.NEAREST))

    pad = 24
    total_w = sum(im.width for im in imgs) + pad * (len(imgs) + 1)
    max_h = max(im.height for im in imgs) + pad * 2
    strip = Image.new('RGB', (total_w, max_h), bg_rgb)
    x = pad
    for im in imgs:
        y = (max_h - im.height) // 2
        strip.paste(im, (x, y))
        x += im.width + pad
    os.makedirs(os.path.dirname(os.path.abspath(out_path)), exist_ok=True)
    strip.save(out_path, 'PNG')
    return out_path, has_magenta


def prepare_style_crop(ref_path, out_path):
    """Take a square brushwork/texture crop from a wide turnaround sheet for Stage 1 hero painting."""
    im = Image.open(_resolve(ref_path)).convert('RGB')
    w, h = im.size
    side = min(w, h)
    # Crop the left quarter (one clean figure + canvas wash)
    crop = im.crop((0, 0, side, side))
    crop.resize((768, 768), Image.Resampling.LANCZOS).save(out_path, 'PNG')
    return out_path


def run_qwen(j, prompt, image1_path, image2_path, out_path, spec, width, height, seed):
    url = spec['comfyui']['url']
    job_run = dict(j)
    job_run['prompt'] = prompt
    job_run['width'] = width
    job_run['height'] = height
    job_run['seed'] = seed
    up1 = art_style._upload(url, image1_path)
    up2 = art_style._upload(url, image2_path) if image2_path else None
    g = art_style.qwen_edit_graph(job_run, up1, style_ref=up2)
    return art_style.run_graph(url, g, out_path, timeout=600)


def generate_turnaround(
    sprites,
    kind,
    subject,
    out_path,
    mode='single',
    style_ref=None,
    seed=18071995,
    steps=None,
    upscale=False,
    hero_out=None,
    pre_upscale='xbrz',
):
    spec = art_style.load()
    j = art_style.job('turnaround_qwen', spec=spec)
    if steps is not None:
        j['steps'] = steps
    if style_ref:
        style_ref = _resolve(style_ref)

    with tempfile.TemporaryDirectory(prefix='dsport_turnaround_') as tmp:
        strip_path, has_magenta = build_sprite_strip(
            sprites, os.path.join(tmp, 'strip.png'), pre_upscale=pre_upscale,
        )
        magenta_note = MAGENTA_NOTE if has_magenta else ''
        t_total = 0.0
        raw_out = os.path.join(tmp, 'sheet.png')

        if mode == 'single':
            tmpl = j['prompt_character'] if kind == 'character' else j['prompt_prop']
            prompt = tmpl.format(subject=subject, magenta_note=magenta_note)
            t_total += run_qwen(
                j, prompt, strip_path, style_ref, raw_out, spec,
                int(j['width']), int(j['height']), seed,
            )
        elif mode == 'twostage':
            crop_ref = prepare_style_crop(style_ref, os.path.join(tmp, 'style_crop.png')) if style_ref else None
            hero_path = hero_out or os.path.join(tmp, 'hero.png')
            tmpl1 = j['prompt_hero_character'] if kind == 'character' else j['prompt_hero_prop']
            prompt1 = tmpl1.format(subject=subject, magenta_note=magenta_note)
            t_total += run_qwen(j, prompt1, strip_path, crop_ref, hero_path, spec, 1024, 1024, seed)

            views = 'Front | 3/4 | Left Profile facing left | Back' if kind == 'character' else 'Front | 3/4 | Side Profile | Back'
            prompt2 = j['prompt_expand'].format(kind=kind, views=views)
            t_total += run_qwen(
                j, prompt2, hero_path, style_ref, raw_out, spec,
                int(j['width']), int(j['height']), seed + 1,
            )
        else:
            raise ValueError(f'Unknown mode: {mode}')

        if upscale:
            up_out = os.path.join(tmp, 'sheet_up.png')
            t_total += art_style.upscale('RealESRGAN_x4plus.pth', raw_out, up_out, spec)
            im = Image.open(up_out).convert('RGB').resize((2720, 1530), Image.Resampling.LANCZOS)
        else:
            im = Image.open(raw_out).convert('RGB')

        os.makedirs(os.path.dirname(os.path.abspath(out_path)), exist_ok=True)
        if out_path.lower().endswith(('.jpg', '.jpeg')):
            im.save(out_path, 'JPEG', quality=93)
        else:
            im.save(out_path, 'PNG')
    return t_total, has_magenta


def write_trial_sheet(out_dir, entries):
    cards = []
    for e in entries:
        strip_rel = f"{os.path.basename(e['strip'])}?v={int(os.path.getmtime(e['strip']))}"
        out_rel = f"{os.path.basename(e['out'])}?v={int(os.path.getmtime(e['out']))}"
        hero_html = ''
        if e.get('hero') and os.path.exists(e['hero']):
            h_rel = f"{os.path.basename(e['hero'])}?v={int(os.path.getmtime(e['hero']))}"
            hero_html = f'<img class="hero" src="{html.escape(h_rel)}" alt="hero">'
        cards.append(
            f'<div class="card">'
            f'<div class="hdr">{html.escape(e["label"])} — {e["secs"]:.1f}s</div>'
            f'<div class="row">'
            f'<img class="px" src="{html.escape(strip_rel)}" alt="src">'
            f'{hero_html}'
            f'<img class="sheet" src="{html.escape(out_rel)}" alt="turnaround">'
            f'</div></div>'
        )
    page = f"""<!doctype html>
<html><head><meta charset="utf-8"><title>Turnaround Qwen Trial</title>
<style>
  body {{ background:#1a1613; color:#e6dccf; font-family:system-ui,sans-serif; margin:20px; }}
  h1 {{ font-size:18px; margin:0 0 12px; }}
  .card {{ background:#26201b; border:1px solid #3c3128; border-radius:6px; padding:12px; margin-bottom:16px; }}
  .hdr {{ font-weight:600; font-size:14px; color:#d4bc96; margin-bottom:8px; }}
  .row {{ display:flex; gap:12px; align-items:center; flex-wrap:wrap; }}
  .px {{ max-height:220px; image-rendering:pixelated; border:1px solid #4a3d32; }}
  .hero {{ max-height:220px; border:1px solid #4a3d32; }}
  .sheet {{ max-height:360px; border:1px solid #4a3d32; }}
</style></head><body>
<h1>Qwen-Image-Edit-2509 Turnaround Trial ({len(cards)} runs)</h1>
{''.join(cards)}
</body></html>
"""
    path = os.path.join(out_dir, 'contact_sheet.html')
    with open(path, 'w', encoding='utf-8') as f:
        f.write(page)
    return path


def main(argv=None):
    ap = argparse.ArgumentParser(description='Generate @dark_fantasy_oil turnaround sheets via local ComfyUI Qwen.')
    ap.add_argument('--trial', action='store_true', help='Run single vs twostage trial on 00278 boulder and 00384 woman')
    ap.add_argument('--sprites', nargs='+', help='Source DS sprite PNG path(s)')
    ap.add_argument('--kind', choices=('character', 'prop'), default='prop')
    ap.add_argument('--subject', default='', help='Subject description for the prompt')
    ap.add_argument('--mode', choices=('single', 'twostage'), default='twostage')
    ap.add_argument('--trial-modes', nargs='+', choices=('single', 'twostage'), default=['twostage'])
    ap.add_argument('--style-ref', default=None, help='Optional @dark_fantasy_oil reference turnaround sheet')
    ap.add_argument('--seed', type=int, default=18071995)
    ap.add_argument('--steps', type=int, default=None)
    ap.add_argument('--upscale', action='store_true', help='Upscale with RealESRGAN_x4plus and resize to 2720x1530')
    ap.add_argument('--out', default=None, help='Output image path (.jpg or .png)')
    ap.add_argument('--trial-dir', default=os.path.join('work', 'turnaround_trial'))
    args = ap.parse_args(argv)

    if args.trial:
        out_dir = _resolve(args.trial_dir) if os.path.isabs(args.trial_dir) else os.path.abspath(args.trial_dir)
        os.makedirs(out_dir, exist_ok=True)
        entries = []
        for case in TRIAL_CASES:
            strip_path = os.path.join(out_dir, f"{case['id']}_strip.png")
            build_sprite_strip(case['sprites'], strip_path)
            for mode in args.trial_modes:
                out_jpg = os.path.join(out_dir, f"{case['id']}_{mode}.jpg")
                hero_png = os.path.join(out_dir, f"{case['id']}_hero.png") if mode == 'twostage' else None
                t0 = time.time()
                secs, mag = generate_turnaround(
                    case['sprites'], case['kind'], case['subject'], out_jpg,
                    mode=mode, style_ref=args.style_ref, seed=args.seed,
                    steps=args.steps, upscale=args.upscale, hero_out=hero_png,
                )
                print(f"{case['id']} [{mode}]: {secs:.1f}s (magenta={mag}) -> {out_jpg}")
                entries.append({
                    'label': f"{case['id']} ({mode})",
                    'strip': strip_path,
                    'hero': hero_png,
                    'out': out_jpg,
                    'secs': secs,
                })
        sheet = write_trial_sheet(out_dir, entries)
        print(f'Contact sheet: {sheet}')
        return 0

    if not args.sprites or not args.out:
        ap.error('Provide --trial, or both --sprites and --out')
    secs, mag = generate_turnaround(
        args.sprites, args.kind, args.subject, args.out,
        mode=args.mode, style_ref=args.style_ref, seed=args.seed,
        steps=args.steps, upscale=args.upscale,
    )
    print(f'Saved {args.out} in {secs:.1f}s (mode={args.mode}, magenta={mag})')
    return 0


if __name__ == '__main__':
    sys.exit(main())
