"""DS2 REQUEST(21, who, 0, 0): the difficulty the player has set (task gpl-sites-objects).

DSUN.EXE, REQUEST dispatcher (overlay 35) +0x466: `mov di, [0x143A]`, the returned value, nothing else. [0x143A] is the
options panel's difficulty: its two buttons step it and clamp it to 0..3 (file 0x8b610), the panel prints name
[0x26B9 + 4n] = EASY, BALANCED, HARD, HIDEOUS, and it starts as 1, BALANCED (DGROUP, file 0x4D000 + 0x143A). The scripts
take it as a number: how many creatures an ambush CLONEs (`lnum[4] = REQUEST(21)`, `REQUEST(21) + 2`), or how
many guards wake (GPL 188 `REQUEST(21) < 2`).

The port has the same four levels plus Story below them (tools/difficulty.py, DSOptions.DIFFICULTIES) on GemRB's slider
"Difficulty Level" 0..4, which the Difficulty* triggers read as 1..5, whenever they run. So the value follows a change
in the options, as in DS2:
    slider 0 Story, 1 Easy -> 0;  2 Balanced (the port's default, as DS2's) -> 1;  3 Hard -> 2;  4 Hideous -> 3

`SET v = <expression with it>` splits into one path per level (core.set_alternatives), so what follows knows v (a CLONE's
count); a test becomes the levels it holds at (core.formula). `env[KEY]` is the level of the path: a second read in the
same script pass, or before the next page of a dialog, is the same level.
"""
CODE = 21
LEVELS = (0, 1, 2, 3)
KEY = '_gamelevel'
# False: no path per level, the game computes what follows from the level (DSExpr level(), make()). For a dialog too big
# with the paths: GPL 21's ambushes read the level again and again, S016661F was 310 MB (driver.build_tries).
FORK = True
MET = False         # alternatives() split on the level since the driver cleared this


def is_level(ins):
    """Is the instruction REQUEST(21, ..)?"""
    from translate import core as C
    return C.GAME == 'ds2' and ins.name == 'REQUEST' and bool(ins.args) and C.unwrap(ins.args[0]) == ('num', CODE)


def reads(e):
    """Does expression `e` take the level, through arithmetic only?"""
    from translate import core as C
    e = C.unwrap(e)
    if e[0] == 'call':
        return is_level(e[1])
    return e[0] == 'bin' and any(reads(x) for x in e[1][::2])


def at_level(e, level):
    """`e` with every REQUEST(21) in it replaced by `level`."""
    from translate import core as C
    u = C.unwrap(e)
    if u[0] == 'call' and is_level(u[1]):
        return ('num', level)
    if u[0] == 'bin':
        return ('bin', tuple(at_level(x, level) if i % 2 == 0 else x for i, x in enumerate(u[1])))
    return e


def test(levels):
    """Formula `the level is one of levels`: one trigger for a run of levels."""
    levels = sorted(levels)
    if len(levels) == len(LEVELS):
        return ('const', True)
    if not levels:
        return ('const', False)
    lo, hi = levels[0], levels[-1]
    if hi - lo + 1 != len(levels):
        return ('or', [test([n]) for n in levels])
    if lo == LEVELS[0]:
        return ('lit', f'DifficultyLT({hi + 3})')
    if hi == LEVELS[-1]:
        return ('lit', f'DifficultyGT({lo + 1})')
    return ('lit', f'Difficulty({lo + 2})') if lo == hi else ('or', [test([n]) for n in levels])


def alternatives(val, env, chunk):
    """SET v = val with the level in it -> [(formula, value, level)], one per level; None: not such a value, or one
    that something else in it leaves unknown."""
    from translate import core as C
    global MET
    if not FORK or C.GAME != 'ds2' or env.get(KEY) is not None or not reads(val):
        return None
    MET = True
    out = [(test([n]), C.static(at_level(val, n), env, chunk), n) for n in LEVELS]
    return out if all(type(v) is int for _, v, _ in out) else None


def known(val, env, i):
    """What path `i` of `alternatives` of `val` adds to the env."""
    from translate import core as C
    return {KEY: LEVELS[i]} if C.GAME == 'ds2' and env.get(KEY) is None and reads(val) else {}


def formula(e, env, chunk):
    """A comparison (or bare value) with the level in it -> the levels it holds at; None: not one."""
    from translate import core as C
    if C.GAME != 'ds2' or not reads(e) or (e[0] == 'bin' and any(op in ('&&', '||') for op in e[1][1::2])):
        return None
    known = env.get(KEY)
    parts = [(n, C.formula(at_level(e, n), env, chunk)) for n in (LEVELS if known is None else (known,))]
    if known is not None:
        return parts[0][1]
    if all(f[0] == 'const' for _, f in parts):
        return test([n for n, f in parts if f[1]])
    return C.simplify(('or', [('and', [test([n]), f]) for n, f in parts]))
