"""The shared art style spec (art/style.json: outside tools/, so tuning it never asks for a build or suite) and a ComfyUI runner every art job uses (art-style-spec).

    python tools/art_style.py --check
    python tools/art_style.py --trial area IMAGE [--crop X,Y,W,H] [--out PNG]
    python tools/art_style.py --trial concept --subject "a thri-kreen warrior" [--out PNG]

--check: every model file the spec names is in the ComfyUI install, every style reference exists (make them
with tools/art_refs.py), and the server answers. --trial: one generation through ComfyUI's HTTP API with the
spec's settings for that job (the server must be running: run_nvidia_gpu.bat in its folder); the result goes
to OUT (default build/art-trial/). Batch scripts import load(), job(), graph() and run().
"""
import json
import os
import sys
import time
import urllib.parse
import urllib.request
import uuid

HERE = os.path.dirname(os.path.abspath(__file__))
SPEC = os.path.join(HERE, '..', 'art', 'style.json')


def load():
    return json.load(open(SPEC, encoding='utf-8'))


def job(kind, subject='', spec=None):
    """The settings of one job kind ('area', 'concept', 'texture'): `sampling` overridden by `jobs[kind]`, with
    {light}, {palette} and {subject} filled into the prompts, plus the spec's models and style reference paths."""
    s = spec or load()
    j = dict(s['sampling'])
    j.update({k: v for k, v in s['jobs'][kind].items() if k != 'about'})
    fill = {'light': s['light']['prompt'], 'palette': s['palette']['keywords'], 'subject': subject}
    j['prompt'] = j['prompt'].format(**fill)
    j['negative'] = j['negative'].format(**fill)
    j['kind'] = kind
    j['models'] = dict(s['models'])
    if 'lora' in j:
        j['models']['lora'] = j['lora']
    j['style_refs'] = j.get('style_refs') or [os.path.join(s['style_ref_dir'], r['file']) for r in s['style_refs']]
    return j


def check(spec=None):
    """Problems with the spec on this PC (an empty list when all is in place)."""
    s = spec or load()
    models = os.path.join(s['comfyui']['root'], 'ComfyUI', 'models')
    probs = []
    for key, sub in (('checkpoint', 'checkpoints'), ('controlnet', 'controlnet'), ('ipadapter', 'ipadapter'),
                     ('clip_vision', 'clip_vision'), ('lora', 'loras')):
        name = s['models'].get(key)
        if name and not os.path.exists(os.path.join(models, sub, name)):
            probs.append(f'model missing: {sub}/{name}')
    for name in s.get('upscale', {}).get('esrgan_models', []):
        if not os.path.exists(os.path.join(models, 'upscale_models', name)):
            probs.append(f'upscale model missing: upscale_models/{name}')
    try:
        import xbrz  # noqa: F401
    except ImportError:
        probs.append('xbrz.py missing from .venv: uv pip install "git+https://github.com/ioistired/xbrz.py" '
                     '(the PyPI sdist lacks xbrz.h)')
    for r in s['style_refs']:
        p = os.path.join(s['style_ref_dir'], r['file'])
        if not os.path.exists(p):
            probs.append(f'style reference missing: {p} (run tools/art_refs.py)')
    for kind in s['jobs']:
        job(kind, 'x', s)    # every prompt template formats
    try:
        urllib.request.urlopen(s['comfyui']['url'] + '/system_stats', timeout=3).read()
    except OSError as e:
        probs.append(f"ComfyUI not answering at {s['comfyui']['url']} ({e}): start run_nvidia_gpu.bat in its folder")
    return probs


def graph(j, image=None, refs=(), control=None):
    """ComfyUI API prompt for job settings J. IMAGE: the uploaded input image name (img2img; None = txt2img at
    width x height); REFS: uploaded style reference names, batched into IP-Adapter (skipped at weight 0);
    CONTROL: an uploaded ControlNet hint image used instead of IMAGE (e.g. a pose blockout for txt2img)."""
    m = j['models']
    g = {'ckpt': {'class_type': 'CheckpointLoaderSimple', 'inputs': {'ckpt_name': m['checkpoint']}}}
    model, clip = ['ckpt', 0], ['ckpt', 1]
    if m.get('lora'):
        ls = float(j.get('lora_strength', 1.0))
        g['lora'] = {'class_type': 'LoraLoader', 'inputs': {'model': model, 'clip': clip, 'lora_name': m['lora'],
                                                             'strength_model': ls, 'strength_clip': ls}}
        model, clip = ['lora', 0], ['lora', 1]
    g['pos'] = {'class_type': 'CLIPTextEncode', 'inputs': {'clip': clip, 'text': j['prompt']}}
    g['neg'] = {'class_type': 'CLIPTextEncode', 'inputs': {'clip': clip, 'text': j['negative']}}
    pos, neg = ['pos', 0], ['neg', 0]
    if refs and j['ipadapter_weight'] > 0:
        for i, r in enumerate(refs):
            g[f'ref{i}'] = {'class_type': 'LoadImage', 'inputs': {'image': r}}
        cur = ['ref0', 0]
        for i in range(1, len(refs)):
            g[f'refb{i}'] = {'class_type': 'ImageBatch', 'inputs': {'image1': cur, 'image2': [f'ref{i}', 0]}}
            cur = [f'refb{i}', 0]
        g['ipa_m'] = {'class_type': 'IPAdapterModelLoader', 'inputs': {'ipadapter_file': m['ipadapter']}}
        g['clipv'] = {'class_type': 'CLIPVisionLoader', 'inputs': {'clip_name': m['clip_vision']}}
        g['ipa'] = {'class_type': 'IPAdapterAdvanced', 'inputs': {
            'model': model, 'ipadapter': ['ipa_m', 0], 'image': cur, 'clip_vision': ['clipv', 0],
            'weight': j['ipadapter_weight'], 'weight_type': j.get('ipadapter_weight_type', 'linear'),
            'combine_embeds': 'average', 'start_at': 0.0, 'end_at': 1.0, 'embeds_scaling': 'V only'}}
        model = ['ipa', 0]
    if image is not None:
        g['img'] = {'class_type': 'LoadImage', 'inputs': {'image': image}}
        g['lat'] = {'class_type': 'VAEEncode', 'inputs': {'pixels': ['img', 0], 'vae': ['ckpt', 2]}}
    else:
        g['lat'] = {'class_type': 'EmptyLatentImage', 'inputs': {'width': j['width'], 'height': j['height'],
                                                                 'batch_size': 1}}
    if control is not None:
        g['ctl'] = {'class_type': 'LoadImage', 'inputs': {'image': control}}
    if (image is not None or control is not None) and j['controlnet_strength'] > 0:
        hint = ['ctl', 0] if control is not None else ['img', 0]
        if j.get('controlnet_preprocess') == 'canny':
            g['hint'] = {'class_type': 'Canny', 'inputs': {'image': hint,
                                                           'low_threshold': j.get('canny_low', 0.2),
                                                           'high_threshold': j.get('canny_high', 0.5)}}
            hint = ['hint', 0]
        g['cn_m'] = {'class_type': 'ControlNetLoader', 'inputs': {'control_net_name': m['controlnet']}}
        g['cn_t'] = {'class_type': 'SetUnionControlNetType', 'inputs': {'control_net': ['cn_m', 0],
                                                                        'type': j.get('controlnet_type', 'tile')}}
        g['cn'] = {'class_type': 'ControlNetApplyAdvanced', 'inputs': {
            'positive': pos, 'negative': neg, 'control_net': ['cn_t', 0], 'image': hint, 'vae': ['ckpt', 2],
            'strength': j['controlnet_strength'], 'start_percent': 0.0,
            'end_percent': float(j.get('controlnet_end', 1.0))}}
        pos, neg = ['cn', 0], ['cn', 1]
    g['ks'] = {'class_type': 'KSampler', 'inputs': {
        'model': model, 'positive': pos, 'negative': neg, 'latent_image': ['lat', 0], 'seed': j['seed'],
        'steps': j['steps'], 'cfg': j['cfg'], 'sampler_name': j['sampler'], 'scheduler': j['scheduler'],
        'denoise': j['denoise'] if image is not None else 1.0}}
    g['dec'] = {'class_type': 'VAEDecode', 'inputs': {'samples': ['ks', 0], 'vae': ['ckpt', 2]}}
    g['save'] = {'class_type': 'SaveImage', 'inputs': {'images': ['dec', 0], 'filename_prefix': 'dsport_' + j['kind']}}
    return g


def kontext_graph(j, image, style_ref=None):
    """ComfyUI API prompt for FLUX.1-Kontext-dev instruction editing.
    IMAGE: uploaded source image name; STYLE_REF: optional uploaded style-reference image chained via ReferenceLatent."""
    km = j['kontext_models']
    g = {
        'unet': {'class_type': 'UNETLoader', 'inputs': {
            'unet_name': km['unet'], 'weight_dtype': 'default'}},
        'clip': {'class_type': 'DualCLIPLoader', 'inputs': {
            'clip_name1': km['clip_l'], 'clip_name2': km['t5xxl'], 'type': 'flux'}},
        'vae': {'class_type': 'VAELoader', 'inputs': {'vae_name': km['vae']}},
    }
    model, clip = ['unet', 0], ['clip', 0]
    if j['models'].get('lora'):
        ls = float(j.get('lora_strength', 0.85))
        g['lora'] = {'class_type': 'LoraLoader', 'inputs': {
            'model': model, 'clip': clip, 'lora_name': j['models']['lora'],
            'strength_model': ls, 'strength_clip': ls}}
        model, clip = ['lora', 0], ['lora', 1]
    g['img'] = {'class_type': 'LoadImage', 'inputs': {'image': image}}
    g['scale'] = {'class_type': 'FluxKontextImageScale', 'inputs': {'image': ['img', 0]}}
    g['ref_lat'] = {'class_type': 'VAEEncode', 'inputs': {'pixels': ['scale', 0], 'vae': ['vae', 0]}}
    g['pos'] = {'class_type': 'CLIPTextEncode', 'inputs': {'clip': clip, 'text': j['prompt']}}
    g['ref'] = {'class_type': 'ReferenceLatent', 'inputs': {
        'conditioning': ['pos', 0], 'latent': ['ref_lat', 0]}}
    cond = ['ref', 0]
    if style_ref:
        g['sref_img'] = {'class_type': 'LoadImage', 'inputs': {'image': style_ref}}
        g['sref_scale'] = {'class_type': 'FluxKontextImageScale', 'inputs': {'image': ['sref_img', 0]}}
        g['sref_lat'] = {'class_type': 'VAEEncode', 'inputs': {'pixels': ['sref_scale', 0], 'vae': ['vae', 0]}}
        g['sref'] = {'class_type': 'ReferenceLatent', 'inputs': {
            'conditioning': cond, 'latent': ['sref_lat', 0]}}
        cond = ['sref', 0]
    g['guid'] = {'class_type': 'FluxGuidance', 'inputs': {
        'conditioning': cond, 'guidance': float(j.get('guidance', 2.5))}}
    g['neg'] = {'class_type': 'ConditioningZeroOut', 'inputs': {'conditioning': ['pos', 0]}}
    g['lat'] = {'class_type': 'EmptySD3LatentImage', 'inputs': {
        'width': int(j['width']), 'height': int(j['height']), 'batch_size': 1}}
    g['ks'] = {'class_type': 'KSampler', 'inputs': {
        'model': model, 'positive': ['guid', 0], 'negative': ['neg', 0], 'latent_image': ['lat', 0],
        'seed': j['seed'], 'steps': int(j['steps']), 'cfg': float(j.get('cfg', 1.0)),
        'sampler_name': j['sampler'], 'scheduler': j['scheduler'], 'denoise': float(j.get('denoise', 1.0))}}
    g['dec'] = {'class_type': 'VAEDecode', 'inputs': {'samples': ['ks', 0], 'vae': ['vae', 0]}}
    g['save'] = {'class_type': 'SaveImage', 'inputs': {'images': ['dec', 0], 'filename_prefix': 'dsport_' + j['kind']}}
    return g


def qwen_edit_graph(j, image, style_ref=None):
    """ComfyUI API prompt for Qwen-Image-Edit-2509 (with Qwen2.5-VL-7B + optional Lightning LoRA).
    IMAGE: uploaded source image name; STYLE_REF: optional uploaded style-reference image as image2."""
    qm = j['qwen_models']
    g = {
        'unet': {'class_type': 'UNETLoader', 'inputs': {
            'unet_name': qm['unet'], 'weight_dtype': 'default'}},
        'clip': {'class_type': 'CLIPLoader', 'inputs': {
            'clip_name': qm['clip'], 'type': 'qwen_image'}},
        'vae': {'class_type': 'VAELoader', 'inputs': {'vae_name': qm['vae']}},
    }
    model = ['unet', 0]
    if j['models'].get('lora'):
        ls = float(j.get('lora_strength', 1.0))
        g['lora'] = {'class_type': 'LoraLoaderModelOnly', 'inputs': {
            'model': model, 'lora_name': j['models']['lora'], 'strength_model': ls}}
        model = ['lora', 0]
    g['aura'] = {'class_type': 'ModelSamplingAuraFlow', 'inputs': {
        'model': model, 'shift': float(j.get('shift', 3.0))}}
    g['cfgn'] = {'class_type': 'CFGNorm', 'inputs': {'model': ['aura', 0], 'strength': 1.0}}
    g['img'] = {'class_type': 'LoadImage', 'inputs': {'image': image}}
    pos_in = {'clip': ['clip', 0], 'prompt': j['prompt'], 'vae': ['vae', 0], 'image1': ['img', 0]}
    neg_in = {'clip': ['clip', 0], 'prompt': j.get('negative', ''), 'vae': ['vae', 0], 'image1': ['img', 0]}
    if style_ref:
        g['sref_img'] = {'class_type': 'LoadImage', 'inputs': {'image': style_ref}}
        pos_in['image2'] = ['sref_img', 0]
        neg_in['image2'] = ['sref_img', 0]
    g['pos'] = {'class_type': 'TextEncodeQwenImageEditPlus', 'inputs': pos_in}
    g['neg'] = {'class_type': 'TextEncodeQwenImageEditPlus', 'inputs': neg_in}
    g['lat'] = {'class_type': 'EmptySD3LatentImage', 'inputs': {
        'width': int(j['width']), 'height': int(j['height']), 'batch_size': 1}}
    g['ks'] = {'class_type': 'KSampler', 'inputs': {
        'model': ['cfgn', 0], 'positive': ['pos', 0], 'negative': ['neg', 0], 'latent_image': ['lat', 0],
        'seed': j['seed'], 'steps': int(j['steps']), 'cfg': float(j.get('cfg', 1.0)),
        'sampler_name': j['sampler'], 'scheduler': j['scheduler'], 'denoise': float(j.get('denoise', 1.0))}}
    g['dec'] = {'class_type': 'VAEDecode', 'inputs': {'samples': ['ks', 0], 'vae': ['vae', 0]}}
    g['save'] = {'class_type': 'SaveImage', 'inputs': {'images': ['dec', 0], 'filename_prefix': 'dsport_' + j['kind']}}
    return g


def _upload(url, path):
    """Upload PATH to ComfyUI's input folder; return the name the graph uses."""
    b = 'dsport' + uuid.uuid4().hex
    name = os.path.basename(path)
    body = (f'--{b}\r\nContent-Disposition: form-data; name="overwrite"\r\n\r\ntrue\r\n'
            f'--{b}\r\nContent-Disposition: form-data; name="image"; filename="{name}"\r\n'
            'Content-Type: image/png\r\n\r\n').encode() + open(path, 'rb').read() + f'\r\n--{b}--\r\n'.encode()
    req = urllib.request.Request(url + '/upload/image', body, {'Content-Type': f'multipart/form-data; boundary={b}'})
    return json.load(urllib.request.urlopen(req))['name']


def run(j, out, image=None, spec=None, timeout=600):
    """Run job settings J through ComfyUI (IMAGE: an input PNG path for img2img) and save the result to OUT.
    Returns the seconds the generation took."""
    url = (spec or load())['comfyui']['url']
    refs = [_upload(url, p) for p in j['style_refs']] if j['ipadapter_weight'] > 0 else []
    img = _upload(url, image) if image else None
    return run_graph(url, graph(j, img, refs), out, timeout)


def upscale_graph(model, image):
    """ComfyUI API prompt: the uploaded IMAGE through upscale model MODEL (models/upscale_models/)."""
    return {'img': {'class_type': 'LoadImage', 'inputs': {'image': image}},
            'um': {'class_type': 'UpscaleModelLoader', 'inputs': {'model_name': model}},
            'up': {'class_type': 'ImageUpscaleWithModel', 'inputs': {'upscale_model': ['um', 0], 'image': ['img', 0]}},
            'save': {'class_type': 'SaveImage', 'inputs': {'images': ['up', 0], 'filename_prefix': 'dsport_upscale'}}}


def upscale(model, image, out, spec=None):
    """IMAGE (a PNG path) through upscale model MODEL, saved to OUT (the model's own factor, e.g. 4x)."""
    url = (spec or load())['comfyui']['url']
    return run_graph(url, upscale_graph(model, _upload(url, image)), out)


def run_graph(url, g, out, timeout=600):
    """Queue API prompt G (its output node named 'save') on the ComfyUI server at URL, save the first image to
    OUT; return the seconds it took."""
    t0 = time.time()
    req = urllib.request.Request(url + '/prompt', json.dumps({'prompt': g}).encode(),
                                 {'Content-Type': 'application/json'})
    try:
        pid = json.load(urllib.request.urlopen(req))['prompt_id']
    except urllib.error.HTTPError as e:
        raise SystemExit(f'ComfyUI refused the graph: {e.read().decode(errors="replace")[:2000]}')
    while time.time() - t0 < timeout:
        h = json.load(urllib.request.urlopen(f'{url}/history/{pid}')).get(pid)
        if h and h.get('status', {}).get('completed'):
            im = h['outputs']['save']['images'][0]
            q = urllib.parse.urlencode({'filename': im['filename'], 'subfolder': im['subfolder'], 'type': im['type']})
            os.makedirs(os.path.dirname(os.path.abspath(out)), exist_ok=True)
            open(out, 'wb').write(urllib.request.urlopen(f'{url}/view?{q}').read())
            return time.time() - t0
        if h and h.get('status', {}).get('status_str') == 'error':
            raise SystemExit(f"ComfyUI failed: {json.dumps(h['status'].get('messages'))[:2000]}")
        time.sleep(1)
    raise SystemExit(f'ComfyUI did not finish in {timeout} s')


def main(argv):
    def arg(name, default=None):
        return argv[argv.index(name) + 1] if name in argv else default
    if '--check' in argv:
        probs = check()
        print('\n'.join(probs) or 'art/style.json: all models, style references and the server are in place')
        return 1 if probs else 0
    kind = arg('--trial')
    if not kind:
        print(__doc__)
        return 2
    j = job(kind, arg('--subject', ''))
    image = None
    if kind != 'concept':
        from PIL import Image
        src = argv[argv.index('--trial') + 2]
        im = Image.open(src).convert('RGB')
        if arg('--crop'):
            x, y, w, h = map(int, arg('--crop').split(','))
            im = im.crop((x, y, x + w, y + h))
        image = os.path.join('build', 'art-trial', f'{kind}_input.png')
        os.makedirs(os.path.dirname(image), exist_ok=True)
        im.save(image)
    out = arg('--out', os.path.join('build', 'art-trial', f'{kind}_trial.png'))
    secs = run(j, out, image)
    print(f'{out}  ({kind}, seed {j["seed"]}, {j["steps"]} steps, denoise {j["denoise"]}, '
          f'IP-Adapter {j["ipadapter_weight"]} x {len(j["style_refs"])} refs, ControlNet {j["controlnet_strength"]}; '
          f'{secs:.0f} s)')
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
