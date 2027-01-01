"""Cross-region facts of a full Stage A, so a partial Stage A builds its regions as the full build does
(partial-stage-a-cross-region).

A region's area depends on what the other regions add to it: their exits' entrances (computed from the GPL data
for every region, translate_game), the creatures their scripts CLONE/TRANSFORM (an object that is a creature
somewhere runs as an actor, not as an info point), the objects they place as actors, the info points a TRANSFORM
clicks through (ctx.click_host), the hidden cell doors their BLOCK/UNBLOCK_CELL add, and the strings.tra ids
(first-use order over all regions). Its scripts depend on more (partial-stage-a-scripts): the calls of script
dialogs that other regions start but that run in its scripts, the scenery doors other scripts toggle, the objects
placed more than once elsewhere (name-wide actions), and the creatures known when bafbuild translated it. A full Stage A writes these into <src>/cross_region.json; a partial Stage A
reads them from the Stage A it replaces (main's seed or an earlier build), preloads them and carries the file
forward. Facts from a seed older than the branch's translator changes are that seed's: rebuild `--full` when
the change itself is what other regions add.
"""
import ast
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
        # Regions whose scripts create each object, for its palette (spawnpal)
        'spawn_regions': {f'{o:d}': sorted(rs) for o, rs in sorted(getattr(ctx, 'spawn_regions', {}).items())},
        'click_host': {f'{k:d}': v for k, v in sorted(getattr(ctx, 'click_host', {}).items())},
        # object trigger handlers, (letter, oid) -> [(chunk, off, rng, kind, region)]: their numbers (T<letter><oid>)
        # and the region that hosts an info point's handler (the first to register it) are the full build's; in
        # registration order, which bafbuild translates them in (it numbers the hosts' <AREA><nn> scripts)
        'handlers': [[letter, oid, [list(h) for h in hs]] for (letter, oid), hs in ctx.handlers.items()],
        # and every region that registers them: a click handler has an info point in each (bafbuild.second_hosts)
        'handler_regions': [[list(k), rs] for k, rs in ctx.handler_regions.items() if len(rs) > 1],
        'cell_doors': cells(getattr(ctx, 'cell_doors', {})),
        'cell_sights': cells(getattr(ctx, 'cell_sights', {})),
        # objects placed more than once in an area (actors.instance_counts): instances.expand_sources repeats a
        # name-wide action on each copy, also in a built region's script that names an object placed elsewhere
        # scenery doors a REQUEST 5 toggles (driver.Ctx.toggle): their area script gets toggles.blocks
        'toggles': sorted(getattr(ctx, 'toggles', ())),
        'instances': {f'{o:d}': n for o, n in sorted(getattr(ctx, 'instance_counts', {}).items())},
        # per region, the creatures not yet known when bafbuild translated its init and move-trigger scripts
        # (a dialog drained later CLONEs them): a partial Stage A leaves them out there, as the full build did
        'late_creatures': {f'{r:d}': sorted(set(ctx.creatures) - c)
                           for r, c in sorted(getattr(ctx, 'inits_creatures', {}).items()) if set(ctx.creatures) - c},
        # script dialogs' calls (driver.Ctx.dialog_call, GLOBAL) with their hosts: a dialog that another region's
        # script starts can host its calls in a built region (bafbuild.dialog_calls); repr, as keys hold tuples
        'calls': [repr((key, c['var'], dlg, sorted(ctx.dialog_hosts[dlg], key=repr)))
                  for key, c in ctx.dialog_calls.items() if c['scope'] == 'GLOBAL'
                  for dlg in sorted(c['dialogs']) if ctx.dialog_hosts.get(dlg)],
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
    for k, rs in facts.get('handler_regions', ()):
        ctx.handler_regions[tuple(k)] = list(rs)
    # handlers a region not built registered: numbered, but not translated (bafbuild.translate_inits)
    ctx.foreign_handlers = {((letter, oid), i) for letter, oid, hs in facts.get('handlers', ())
                            for i, h in enumerate(hs) if h[4] not in built}
    ctx.outside_actors = frozenset(o for r, oids in facts['actors'].items() if int(r) not in built for o in oids)
    ctx.outside_instances = {int(o): n for o, n in facts.get('instances', {}).items()}   # driver.range_mirror
    ctx.preloaded_creatures = frozenset(facts['creatures'])
    if facts.get('toggles'):
        if not hasattr(ctx, 'toggles'):
            ctx.toggles = set()
        ctx.toggles.update(facts['toggles'])
    ctx.late_creatures = {int(r): frozenset(c) for r, c in facts.get('late_creatures', {}).items()}
    # the calls of dialogs hosted in a built region: [(call key, var, dialog, hosts in built regions)]
    ctx.foreign_calls = []
    for text in facts.get('calls', ()):
        key, var, dlg, hosts = ast.literal_eval(text)
        hosts = {tuple(h) for h in hosts if h[2] in built}
        if hosts:
            ctx.foreign_calls.append((key, var, dlg, hosts))


def collect_rooms(world):
    """DS2 room facts known only after World has rewritten all scripts and dialogs."""
    states = {str(r): sorted([n, what] for n, what in watched if what.startswith('S'))
              for r, watched in world.watch.items()}
    return {'room_mobile': sorted(world.mobile), 'room_states': {r: v for r, v in states.items() if v}}


def preload_rooms(world, facts):
    """Include creatures made beside someone elsewhere and state bits read by omitted scripts."""
    if 'room_mobile' in facts:
        world.mobile.update(facts['room_mobile'])
        for r in world.areas:
            world.watch[r].update(map(tuple, facts['room_states'].get(str(r), ())))
    elif 1 in world.areas and 0x37 not in world.areas:
        # Older seeds: region 37's conch (S246227E) makes 433 beside Player1.
        # Its attack handler calls through S245164E, which tests 434's state 8.
        if 0x37 in facts.get('spawn_regions', {}).get('433', ()):
            world.mobile.add('DS433')
        if any("'S245164E'" in call for call in facts.get('calls', ())):
            world.watch[1].add(('DS434', 'S8'))


def add_cells(ctx, facts, built):
    """After translation: the cell doors (and sight cells) other regions' scripts put in the built regions."""
    for key in ('cell_doors', 'cell_sights'):
        for r, cells in facts[key].items():
            if int(r) in built:
                if not hasattr(ctx, key):
                    setattr(ctx, key, {})
                getattr(ctx, key).setdefault(int(r), set()).update(map(tuple, cells))
