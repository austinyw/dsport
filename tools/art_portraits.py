"""Batch-convert extracted DS1/DSO portraits into impressionistic 90s dark-fantasy oil paintings via local ComfyUI.

Uses art/style.json's `portrait` job (SDXL base + IP-Adapter in 'style transfer' mode + soft Canny structure
lock + low CFG + DPM++ 2M SDE Karras + optional oil LoRA) to preserve the original DS facial geometry and
avoid the glossy "AI-pretty" look.

Examples (run from the repo root with ComfyUI running at http://127.0.0.1:8188):
    .venv/Scripts/python.exe tools/art_portraits.py --check
    .venv/Scripts/python.exe tools/art_portraits.py --trial
    .venv/Scripts/python.exe tools/art_portraits.py --trial --denoise 0.62 --cfg 4.5 --lora oil_impasto_sdxl.safetensors
    .venv/Scripts/python.exe tools/art_portraits.py --all
    .venv/Scripts/python.exe tools/art_portraits.py --game ds1 --all
"""
import argparse
import glob
import html
import os
import sys
import tempfile
import time

from PIL import Image, ImageFilter

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, '..'))
sys.path.insert(0, HERE)
import art_style  # noqa: E402

DEFAULT_TRIAL_IDS = ('00001', '00012', '00035', '00068', '00110', '00155')
FALLBACK_OIL_REFS = (
    os.path.join(ROOT, 'art', 'turnaround_sheets', 'Gemini_Generated_Image_4adtoq4adtoq4adt.jpeg'),
    os.path.join(ROOT, 'art', 'turnaround_sheets', 'Gemini_Generated_Image_7dxkze7dxkze7dxk.jpeg'),
)
IMAGE_EXTS = ('.png', '.jpg', '.jpeg', '.webp')


def portrait_style_refs(cli_refs=None):
    """Pick style references for IP-Adapter 'style transfer' mode:
    1) --style-ref CLI paths if given,
    2) any images placed in art/portraits/style_refs/ (e.g. real Sargent/Zorn/Brom/Frazetta oil refs),
    3) existing @dark_fantasy_oil reference sheets in art/turnaround_sheets/."""
    if cli_refs:
        return [os.path.abspath(p) for p in cli_refs]
    custom_dir = os.path.join(ROOT, 'art', 'portraits', 'style_refs')
    if os.path.isdir(custom_dir):
        found = sorted(
            os.path.join(custom_dir, f) for f in os.listdir(custom_dir)
            if os.path.splitext(f)[1].lower() in IMAGE_EXTS
        )
        if found:
            return found
    return [p for p in FALLBACK_OIL_REFS if os.path.exists(p)]


def prepare_style_ref(ref_path, tmp_dir, idx):
    """If a style reference is a wide turnaround sheet (aspect > 1.3), take a close-up 512x512 square
    brushwork crop so IP-Adapter ViT-H (224x224) reads crisp oil strokes instead of squashed tiny figures."""
    im = Image.open(ref_path).convert('RGB')
    w, h = im.size
    if max(w, h) / max(1, min(w, h)) > 1.3:
        side = int(min(w, h) * 0.65)
        left = w // 6 if w > h else (w - side) // 2
        top = h // 8 if w > h else (h - side) // 2
        im = im.crop((left, top, min(w, left + side), min(h, top + side)))
        out = os.path.join(tmp_dir, f'style_ref_{idx}.png')
        im.resize((512, 512), Image.Resampling.LANCZOS).save(out, 'PNG')
        return out
    return ref_path


def preprocess(src_path, dst_path, width=1024, height=1024, blur=0.0, border=0, pre_upscale='esrgan', spec=None):
    """Crop built-in stone UI border (8px on DSO 72x72 portraits), pre-upscale with Real-ESRGAN x4plus
    (so SDXL starts from crisp painted shapes instead of blurry Lanczos mush), and resize to 1024x1024."""
    im = Image.open(src_path).convert('RGB')
    if border > 0 and im.width > 2 * border and im.height > 2 * border:
        im = im.crop((border, border, im.width - border, im.height - border))
    w, h = im.size
    if w != h:
        side = min(w, h)
        left = (w - side) // 2
        top = (h - side) // 2
        im = im.crop((left, top, left + side, top + side))
    if pre_upscale == 'xbrz':
        import xbrz
        rgba = Image.open(src_path).convert('RGBA')
        if border > 0 and rgba.width > 2 * border and rgba.height > 2 * border:
            rgba = rgba.crop((border, border, rgba.width - border, rgba.height - border))
        rw, rh = rgba.size
        if rw != rh:
            side = min(rw, rh)
            rgba = rgba.crop(((rw - side) // 2, (rh - side) // 2, (rw + side) // 2, (rh + side) // 2))
        bg = Image.new('RGBA', rgba.size, (32, 24, 18, 255))
        im = xbrz.scale_pillow(Image.alpha_composite(bg, rgba), 4).convert('RGB')
    elif pre_upscale == 'esrgan':
        raw_in = dst_path + '.raw.png'
        esr_out = dst_path + '.esr.png'
        im.save(raw_in, 'PNG')
        art_style.upscale('RealESRGAN_x4plus.pth', raw_in, esr_out, spec)
        im = Image.open(esr_out).convert('RGB')
    resample = Image.Resampling.NEAREST if pre_upscale == 'nearest' else Image.Resampling.LANCZOS
    im = im.resize((width, height), resample)
    if blur > 0:
        im = im.filter(ImageFilter.GaussianBlur(radius=blur))
    im.save(dst_path, 'PNG')
    return dst_path


def write_contact_sheet(src_dir, out_dir, ids, job_info):
    """Write a side-by-side HTML contact sheet (4x nearest-neighbor source vs painted output)."""
    rows = []
    for pid in ids:
        src = os.path.join(src_dir, f'{pid}.png')
        out = os.path.join(out_dir, f'{pid}.jpg')
        if not os.path.exists(out):
            continue
        rel_src = os.path.relpath(src, out_dir).replace('\\', '/')
        rel_out = f'{os.path.basename(out)}?v={int(os.path.getmtime(out))}'
        rows.append(
            f'<div class="card"><div class="id">{html.escape(pid)}</div>'
            f'<div class="pair">'
            f'<img class="px" src="{html.escape(rel_src)}" alt="{html.escape(pid)} src">'
            f'<img class="paint" src="{html.escape(rel_out)}" alt="{html.escape(pid)} painted">'
            f'</div></div>'
        )
    if 'qwen_models' in job_info:
        meta = (
            f"engine=qwen | steps={job_info['steps']} | cfg={job_info['cfg']} | "
            f"lora={job_info['models'].get('lora') or 'none'} | "
            f"sampler={job_info['sampler']} {job_info['scheduler']}"
        )
    elif 'kontext_models' in job_info:
        meta = (
            f"engine=kontext | guidance={job_info.get('guidance', 2.5)} | "
            f"lora={job_info['models'].get('lora') or 'none'} | "
            f"sampler={job_info['sampler']} {job_info['scheduler']} ({job_info['steps']} steps)"
        )
    else:
        meta = (
            f"engine=sdxl | denoise={job_info['denoise']} | cfg={job_info['cfg']} | "
            f"cn={job_info['controlnet_strength']} | ipa={job_info['ipadapter_weight']} "
            f"({job_info.get('ipadapter_weight_type', 'linear')}) | "
            f"lora={job_info['models'].get('lora') or 'none'} | "
            f"sampler={job_info['sampler']} {job_info['scheduler']} ({job_info['steps']} steps)"
        )
    page = f"""<!doctype html>
<html><head><meta charset="utf-8"><title>Portrait Contact Sheet</title>
<style>
  body {{ background:#1a1613; color:#e6dccf; font-family:system-ui,sans-serif; margin:20px; }}
  h1 {{ font-size:18px; margin:0 0 6px; }}
  .meta {{ color:#b59e7a; font-size:13px; margin-bottom:16px; }}
  .grid {{ display:grid; grid-template-columns:repeat(auto-fill,minmax(360px,1fr)); gap:14px; }}
  .card {{ background:#26201b; border:1px solid #3c3128; border-radius:6px; padding:10px; }}
  .id {{ font-weight:600; font-size:13px; color:#d4bc96; margin-bottom:6px; }}
  .pair {{ display:flex; gap:10px; align-items:center; }}
  .px {{ width:144px; height:144px; image-rendering:pixelated; border:1px solid #4a3d32; }}
  .paint {{ width:192px; height:192px; object-fit:cover; border:1px solid #4a3d32; }}
</style></head><body>
<h1>DS Portrait Conversion Contact Sheet ({len(rows)} portraits)</h1>
<div class="meta">{html.escape(meta)}</div>
<div class="grid">{''.join(rows)}</div>
</body></html>
"""
    sheet = os.path.join(out_dir, 'contact_sheet.html')
    with open(sheet, 'w', encoding='utf-8') as f:
        f.write(page)
    return sheet


def check_ready(spec, j, refs, engine='kontext'):
    """Verify required model files and ComfyUI reachability for the chosen engine ('qwen', 'kontext', 'sdxl')."""
    models = os.path.join(spec['comfyui']['root'], 'ComfyUI', 'models')
    probs = []
    if engine == 'qwen':
        qm = j['qwen_models']
        for name, sub in ((qm['unet'], 'diffusion_models'), (qm['clip'], 'text_encoders'), (qm['vae'], 'vae')):
            if not os.path.exists(os.path.join(models, sub, name)):
                probs.append(f'model missing: {sub}/{name}')
        lora = j['models'].get('lora')
        if lora and not os.path.exists(os.path.join(models, 'loras', lora)):
            probs.append(f'model missing: loras/{lora}')
    elif engine == 'kontext':
        km = j['kontext_models']
        for name, sub in ((km['unet'], 'diffusion_models'), (km['clip_l'], 'text_encoders'),
                          (km['t5xxl'], 'text_encoders'), (km['vae'], 'vae')):
            if not os.path.exists(os.path.join(models, sub, name)):
                probs.append(f'model missing: {sub}/{name}')
        lora = j['models'].get('lora')
        if lora and not os.path.exists(os.path.join(models, 'loras', lora)):
            probs.append(f'model missing: loras/{lora}')
    else:
        for key, sub in (('checkpoint', 'checkpoints'), ('controlnet', 'controlnet'),
                         ('ipadapter', 'ipadapter'), ('clip_vision', 'clip_vision'), ('lora', 'loras')):
            name = j['models'].get(key)
            if name and not os.path.exists(os.path.join(models, sub, name)):
                probs.append(f'model missing: {sub}/{name}')
        if j['ipadapter_weight'] > 0 and not refs:
            probs.append('no style references found (add images to art/portraits/style_refs/ or pass --style-ref)')
        for r in refs:
            if not os.path.exists(r):
                probs.append(f'style reference missing: {r}')
    try:
        import urllib.request
        urllib.request.urlopen(spec['comfyui']['url'] + '/system_stats', timeout=3).read()
    except OSError as e:
        probs.append(f"ComfyUI not answering at {spec['comfyui']['url']} ({e}) — start run_nvidia_gpu.bat")
    return probs


def main():
    ap = argparse.ArgumentParser(description='Batch-convert DS1/DSO portraits via local ComfyUI SDXL pipeline.')
    ap.add_argument('--game', choices=('dso', 'ds1'), default='dso', help='Portrait set (default: dso, 183 portraits)')
    ap.add_argument('--engine', choices=('qwen', 'kontext', 'sdxl'), default='qwen',
                    help='Model backend (default: qwen = Qwen-Image-Edit-2509 FP8; or kontext, sdxl)')
    ap.add_argument('--check', action='store_true', help='Verify models, style refs, and ComfyUI server')
    ap.add_argument('--trial', nargs='*', metavar='ID',
                    help=f'Run a small test batch (default IDs: {" ".join(DEFAULT_TRIAL_IDS)})')
    ap.add_argument('--all', action='store_true', help='Convert every portrait in extract/<game>/img/gpldata/port/')
    ap.add_argument('--force', action='store_true', help='Overwrite existing outputs in art/portraits/<game>/')
    ap.add_argument('--out-dir', help='Output directory (default: art/portraits/<game>/)')
    ap.add_argument('--style-ref', action='append', help='Override style reference image(s)')
    ap.add_argument('--prompt', help='Override prompt text')
    ap.add_argument('--guidance', type=float, help='FluxGuidance scale for kontext (default: 2.5)')
    ap.add_argument('--denoise', type=float, help='Override img2img denoise (sdxl default: 0.62; kontext: 1.0)')
    ap.add_argument('--cfg', type=float, help='Override CFG scale (sdxl: 4.5, kontext: 1.0)')
    ap.add_argument('--steps', type=int, help='Override sampler steps (kontext: 20, sdxl: 30)')
    ap.add_argument('--cn-strength', type=float, help='Override ControlNet Canny structure lock (sdxl only)')
    ap.add_argument('--cn-end', type=float, help='Stop ControlNet at this fraction of steps (sdxl only)')
    ap.add_argument('--ipa-weight', type=float, help='Override IP-Adapter style transfer weight (sdxl only)')
    ap.add_argument('--lora', help='Optional oil/impressionist LoRA filename in ComfyUI/models/loras/')
    ap.add_argument('--lora-strength', type=float, help='LoRA strength (default: 0.85)')
    ap.add_argument('--border', type=int, help='Crop N px built-in border frame before upscaling (default: 8 for dso, 0 for ds1)')
    ap.add_argument('--pre-upscale', choices=('xbrz', 'esrgan', 'lanczos', 'nearest'),
                    help='Pre-upscaler before diffusion (default: xbrz for qwen, lanczos for kontext, esrgan for sdxl)')
    ap.add_argument('--blur', type=float, default=0.0, help='Optional Gaussian blur radius on 1024px base (default: 0.0)')
    ap.add_argument('--seed', type=int, help='Override base seed')
    ap.add_argument('--quality', type=int, default=94, help='Output JPEG quality (default: 94)')
    args = ap.parse_args()

    spec = art_style.load()
    job_key = {'qwen': 'portrait_qwen', 'kontext': 'portrait_kontext', 'sdxl': 'portrait'}[args.engine]
    j = art_style.job(job_key, spec=spec)
    if args.prompt is not None:
        j['prompt'] = args.prompt
    if args.guidance is not None:
        j['guidance'] = args.guidance
    if args.denoise is not None:
        j['denoise'] = args.denoise
    if args.cfg is not None:
        j['cfg'] = args.cfg
    if args.steps is not None:
        j['steps'] = args.steps
    if args.cn_strength is not None:
        j['controlnet_strength'] = args.cn_strength
    if args.cn_end is not None:
        j['controlnet_end'] = args.cn_end
    if args.ipa_weight is not None:
        j['ipadapter_weight'] = args.ipa_weight
    if args.lora is not None:
        j['models']['lora'] = args.lora or None
    if args.lora_strength is not None:
        j['lora_strength'] = args.lora_strength
    if args.seed is not None:
        j['seed'] = args.seed

    refs = portrait_style_refs(args.style_ref) if (args.engine == 'sdxl' or args.style_ref) else []
    j['style_refs'] = refs
    pre_upscale = args.pre_upscale or {'qwen': 'xbrz', 'kontext': 'lanczos', 'sdxl': 'esrgan'}[args.engine]

    if args.check:
        probs = check_ready(spec, j, refs, engine=args.engine)
        print(f"Engine     : {args.engine}")
        if args.engine == 'qwen':
            qm = j['qwen_models']
            print(f"UNET       : {qm['unet']} (steps={j['steps']}, cfg={j['cfg']}, shift={j.get('shift', 3.0)})")
            print(f"VL Encoder : {qm['clip']} | VAE: {qm['vae']}")
        elif args.engine == 'kontext':
            km = j['kontext_models']
            print(f"UNET       : {km['unet']} (guidance={j.get('guidance', 2.5)}, steps={j['steps']})")
            print(f"Encoders   : {km['clip_l']} + {km['t5xxl']} | VAE: {km['vae']}")
        else:
            print(f"Checkpoint : {j['models']['checkpoint']}")
            print(f"ControlNet : {j['models']['controlnet']} (strength={j['controlnet_strength']}, canny)")
            print(f"IP-Adapter : {j['models']['ipadapter']} (weight={j['ipadapter_weight']}, mode={j.get('ipadapter_weight_type')})")
        print(f"LoRA       : {j['models'].get('lora') or 'none (optional: drop into ComfyUI/models/loras/)'}")
        if refs:
            print(f"Style refs : {len(refs)} ({', '.join(os.path.basename(r) for r in refs)})")
        if probs:
            for p in probs:
                print('PROBLEM:', p)
            sys.exit(1)
        print(f'OK: ComfyUI portrait pipeline ({args.engine}) ready.')
        return

    src_dir = os.path.join(ROOT, 'extract', args.game, 'img', 'gpldata', 'port')
    if not os.path.isdir(src_dir):
        sys.exit(f'Source directory not found: {src_dir}')
    all_ids = [os.path.splitext(os.path.basename(p))[0] for p in sorted(glob.glob(os.path.join(src_dir, '*.png')))]
    if args.trial is not None:
        ids = [f'{int(x):05d}' if x.isdigit() else x for x in (args.trial or DEFAULT_TRIAL_IDS)]
        ids = [i for i in ids if os.path.exists(os.path.join(src_dir, f'{i}.png'))]
    elif args.all:
        ids = all_ids
    else:
        ap.error('specify --check, --trial [ID ...], or --all')

    probs = check_ready(spec, j, refs, engine=args.engine)
    if probs:
        for p in probs:
            print('PROBLEM:', p)
        sys.exit(1)

    out_dir = os.path.abspath(args.out_dir) if args.out_dir else os.path.join(ROOT, 'art', 'portraits', args.game)
    os.makedirs(out_dir, exist_ok=True)
    url = spec['comfyui']['url']

    border = args.border if args.border is not None else (8 if args.game == 'dso' else 0)
    print(f"Running {len(ids)} {args.game.upper()} portrait(s) [{args.engine}] -> {out_dir}")
    if args.engine == 'qwen':
        print(f"  steps={j['steps']} cfg={j['cfg']} shift={j.get('shift', 3.0)} lora={j['models'].get('lora') or 'none'} pre={pre_upscale} border={border}px")
    elif args.engine == 'kontext':
        print(f"  guidance={j.get('guidance', 2.5)} steps={j['steps']} lora={j['models'].get('lora') or 'none'} pre={pre_upscale} border={border}px")
    else:
        print(f"  denoise={j['denoise']} cfg={j['cfg']} cn={j['controlnet_strength']} (end={j.get('controlnet_end', 1.0)}) "
              f"ipa={j['ipadapter_weight']} ({j.get('ipadapter_weight_type')}) "
              f"lora={j['models'].get('lora') or 'none'} pre={pre_upscale} border={border}px")

    done, skipped, t0 = 0, 0, time.time()
    with tempfile.TemporaryDirectory(prefix='dsport_port_') as tmp:
        uploaded_refs = ([art_style._upload(url, prepare_style_ref(r, tmp, i)) for i, r in enumerate(refs)]
                         if refs and (args.engine in ('qwen', 'kontext') or j['ipadapter_weight'] > 0) else [])
        for idx, pid in enumerate(ids, 1):
            out_jpg = os.path.join(out_dir, f'{pid}.jpg')
            if os.path.exists(out_jpg) and not args.force:
                skipped += 1
                continue
            src_png = os.path.join(src_dir, f'{pid}.png')
            prep_png = os.path.join(tmp, f'{pid}_prep.png')
            out_png = os.path.join(tmp, f'{pid}_out.png')
            preprocess(src_png, prep_png, j['width'], j['height'],
                       blur=args.blur, border=border, pre_upscale=pre_upscale, spec=spec)
            up_img = art_style._upload(url, prep_png)
            if args.engine == 'qwen':
                g = art_style.qwen_edit_graph(j, up_img, uploaded_refs[0] if uploaded_refs else None)
            elif args.engine == 'kontext':
                g = art_style.kontext_graph(j, up_img, uploaded_refs[0] if uploaded_refs else None)
            else:
                g = art_style.graph(j, up_img, uploaded_refs)
            dt = art_style.run_graph(url, g, out_png)
            Image.open(out_png).convert('RGB').save(out_jpg, 'JPEG', quality=args.quality, subsampling=0)
            done += 1
            elapsed = time.time() - t0
            rem = (elapsed / done) * (len(ids) - idx) if done else 0
            print(f'[{idx}/{len(ids)}] {pid}.jpg ({dt:.1f}s, ~{rem/60:.1f}m left)')

    sheet = write_contact_sheet(src_dir, out_dir, ids, j)
    print(f'Done: {done} rendered, {skipped} skipped. Contact sheet: {sheet}')


if __name__ == '__main__':
    main()
