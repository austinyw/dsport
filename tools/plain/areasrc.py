"""Plaintext sources for areas: <src>/areas/<AREA>.yaml -> <AREA>.ARE.

Stage A (extract) writes one file per area with everything the ARE holds (entrances, actors, trigger and
travel regions, doors, containers, script, songs); Stage B (compile) reads it back and builds the ARE.

The files are a small YAML subset that the standard library can read (no PyYAML dependency), and every
file is still valid YAML for other tools:
    # comment                     (whole lines only)
    key: <JSON value>             scalars, strings and short lists
    key:                          a list, one JSON item per line
      - <JSON value>
JSON strings and flow collections are YAML 1.2 flow scalars/collections, so a YAML reader agrees.
Lists come back as lists where Stage A had tuples; ie.formats.Area.build accepts both.
Text fields (door locked_str, region strref) hold "@id" strings of text/strings.tra, never TLK strrefs;
compile_dir resolves them through a strref callable.
"""
import json
import os

from ie import formats as F

# fields that hold a string: "@id" in the source, a strref in the ARE
TEXT_FIELDS = {'doors': 'locked_str', 'regions': 'strref'}

# ARE fields, in file order; the rest of an Area object (region, crop, door groups, ...) is build state
SCALARS = ('name', 'size', 'crop', 'flags', 'area_type', 'script', 'songs')
LISTS = ('entrances', 'actors', 'regions', 'doors', 'containers')


def _json(v):
    def plain(o):                                       # numpy integers from the converters
        if hasattr(o, 'item'):
            return o.item()
        raise TypeError(f'not serialisable in an area source: {type(o).__name__}')
    return json.dumps(v, default=plain, separators=(', ', ': '))


def dump(area, path):
    """Write the ARE fields of an ie.formats.Area as an area source."""
    vals = {'name': area.name, 'size': [area.w, area.h], 'crop': list(getattr(area, 'crop', ()) or ()),
            'flags': area.flags, 'area_type': area.area_type, 'script': area.script, 'songs': area.songs}
    out = [f'# {area.name}: area source (tools/plain/areasrc.py). Coordinates are area pixels;',
           '# crop is the original region box (DS pixels) the area was cut from.']
    out += [f'{k}: {_json(vals[k])}' for k in SCALARS]
    for k in LISTS:
        items = getattr(area, k)
        if not items:
            out.append(f'{k}: []')
            continue
        out.append(f'{k}:')
        out += [f'  - {_json(it)}' for it in items]
    os.makedirs(os.path.dirname(path), exist_ok=True)
    open(path, 'w', encoding='utf-8', newline='\n').write('\n'.join(out) + '\n')


def parse(text, path='<area>'):
    vals, key = {}, None
    for n, line in enumerate(text.split('\n'), 1):
        s = line.strip()
        if not s or s.startswith('#'):
            continue
        try:
            if line.startswith((' ', '\t')):
                if key is None or not s.startswith('- '):
                    raise ValueError('expected "  - <item>" under a list key')
                vals[key].append(json.loads(s[2:]))
            else:
                k, sep, v = line.partition(':')
                if not sep:
                    raise ValueError('expected "key: value"')
                k, v = k.strip(), v.strip()
                if v:
                    vals[k], key = json.loads(v), None
                else:
                    vals[k], key = [], k
        except ValueError as e:
            raise ValueError(f'{path}:{n}: {e}') from None
    return vals


def load(path, strref=None):
    """Area source -> ie.formats.Area (with .crop set); strref: @id (int) -> TLK strref."""
    v = parse(open(path, encoding='utf-8').read(), path)
    w, h = v['size']
    a = F.Area(v['name'], w, h)
    a.crop = tuple(v.get('crop', ()))
    for k in ('flags', 'area_type', 'script', 'songs'):
        if k in v:
            setattr(a, k, v[k])
    for k in LISTS:
        setattr(a, k, v.get(k, []))
    a.entrances = [tuple(e) for e in a.entrances]
    for k, f in TEXT_FIELDS.items():
        for it in getattr(a, k):
            v = it.get(f)
            if isinstance(v, str):
                if not (v.startswith('@') and v[1:].isdigit() and strref):
                    raise ValueError(f'{path}: {k} {it.get("name")}: {f} must be "@id" (and needs a strref), not {v!r}')
                it[f] = strref(int(v[1:]))
            elif v is not None and v != -1:
                raise ValueError(f'{path}: {k} {it.get("name")}: {f} is a TLK strref ({v}); write "@id"')
    return a


def compile_dir(src_dir, out_dir, strref=None):
    """Stage B: <src_dir>/*.yaml -> <out_dir>/<NAME>.ARE (strref: @id -> TLK strref). Returns the area names."""
    names = []
    for fn in sorted(os.listdir(src_dir)):
        if fn.lower().endswith('.yaml'):
            a = load(os.path.join(src_dir, fn), strref)
            open(os.path.join(out_dir, a.name + '.ARE'), 'wb').write(a.build())
            names.append(a.name)
    return names
