"""Cross-region facts of a full Stage A, so a partial Stage A builds its regions as the full build does
(partial-stage-a-cross-region).

A region's area depends on what the other regions add to it: their exits' entrances (computed from the GPL data
for every region, translate_game), the creatures their scripts CLONE/TRANSFORM (an object that is a creature
somewhere runs as an actor, not as an info point), the objects they place as actors, the info points a TRANSFORM
clicks through (ctx.click_host), the hidden cell doors their BLOCK/UNBLOCK_CELL add, and the strings.tra ids
(first-use order over all regions). A full Stage A writes these into <src>/cross_region.json; a partial Stage A
reads them from the Stage A it replaces (main's seed or an earlier build), preloads them and carries the file
forward. Facts from a seed older than the branch's translator changes are that seed's: rebuild `--full` when
the change itself is what other regions add.
"""
import json
import os

NAME = 'cross_region.json'


def collect_actors(areas):
    """The objects each region places as actors, before translation (bafbuild.translate_inits' placed_in)."""
    return {f'{r:d}': sorted({act['oid'] for act in a.actors if act.get('oid', 0) > 0}) for r, a in areas.items()}


def collect(ctx, actors):
    """The facts of a full Stage A, after translate_game's translation (before the cell doors are added);
    actors: collect_actors' from before it."""
    cells = lambda d: {f'{r:d}': sorted(map(list, c)) for r, c in sorted(d.items())}
    return {
        'actors': actors,
        'creatures': sorted(ctx.creatures),
        'click_host': {f'{k:d}': v for k, v in sorted(getattr(ctx, 'click_host', {}).items())},
        # object trigger handlers, (letter, oid) -> [(chunk, off, rng, kind, region)]: their numbers (T<letter><oid>)
        # and the region that hosts an info point's handler (the first to register it) are the full build's; in
        # registration order, which bafbuild translates them in (it numbers the hosts' <AREA><nn> scripts)
        'handlers': [[letter, oid, [list(h) for h in hs]] for (letter, oid), hs in ctx.handlers.items()],
        'cell_doors': cells(getattr(ctx, 'cell_doors', {})),
        'cell_sights': cells(getattr(ctx, 'cell_sights', {})),
    }


def load(srcdir):
    """The facts in a Stage A output folder, or None (no full Stage A behind it)."""
    p = os.path.join(srcdir, NAME)
    if not os.path.isfile(p):
        return None
    return json.load(open(p, encoding='utf-8'))


def write(srcdir, facts):
    with open(os.path.join(srcdir, NAME), 'w', encoding='utf-8', newline='\n') as f:
        json.dump(facts, f, indent=0, sort_keys=True)


def preload(ctx, facts, built):
    """Before translation: what the regions not built (`built`: the region ids being built) add."""
    ctx.creatures.update(facts['creatures'])
    if facts['click_host']:
        if not hasattr(ctx, 'click_host'):
            ctx.click_host = {}
        for k, v in facts['click_host'].items():
            ctx.click_host.setdefault(int(k), v)
    for letter, oid, hs in facts.get('handlers', ()):
        ctx.handlers[(letter, oid)] = [tuple(h) for h in hs]
    # handlers a region not built registered: numbered, but not translated (bafbuild.translate_inits)
    ctx.foreign_handlers = {((letter, oid), i) for letter, oid, hs in facts.get('handlers', ())
                            for i, h in enumerate(hs) if h[4] not in built}
    ctx.outside_actors = frozenset(o for r, oids in facts['actors'].items() if int(r) not in built for o in oids)


def add_cells(ctx, facts, built):
    """After translation: the cell doors (and sight cells) other regions' scripts put in the built regions."""
    for key in ('cell_doors', 'cell_sights'):
        for r, cells in facts[key].items():
            if int(r) in built:
                if not hasattr(ctx, key):
                    setattr(ctx, key, {})
                getattr(ctx, key).setdefault(int(r), set()).update(map(tuple, cells))
