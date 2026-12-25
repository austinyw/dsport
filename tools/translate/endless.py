"""Handlers that never end: an unseen clock object's NOORDERS handler, which starts over as soon as it is through.

DS2's Urn counts down this way (GPL 200@0x0f45 on 3111, 3113 and 3109, one per region). In an area script such a handler
matches on every pass, and only one block a pass runs:

- `endless`: the caller puts it below the region's other handlers. Above them it kept D2RG3F's arrival (3110) from ever
  starting: no page, no foes, no ambush.
- `together`: each value it works out (runtime.py) ends a pass, as the next pass tests it. The Urn works out four in a
  row, all from globals, so one count took six passes. Values a step would go on to without doing anything else are worked
  out with the first one, and their tests stand side by side: two passes.
"""
import re

from translate import core as C

PURE = {'g', 'ne', 'eq', 'gt', 'lt', 'ge', 'le', 'land', 'lor', 'add', 'sub', 'mul', 'div'}   # DSExpr: globals only
MAX_PATHS = 40                  # tests side by side in one step
_SET = re.compile(r'(?:SetGlobal|IncrementGlobal)\("(\w+)","GLOBAL",-?\d+\)$')
_COPY = re.compile(r'AddGlobals\("(\w+)","(\w+)"\)$')
_TEXT = re.compile(r'SetToken\("DSOP",(@\d+)\)$')


def _code(a):
    return a.split('  //')[0].strip()


def _goes_to(acts, pc):
    """The resume point the path goes on at, or None. Orders and side blocks may stand behind the write."""
    for a in reversed(acts):
        m = re.match(rf'SetGlobal\("{pc}","GLOBAL",(\d+)\)', a)
        if m:
            return int(m[1]) or None
    return None


def endless(units, pc, var):
    """Is there a way through the handler, from its first step, that never touches its registration (`var`), opens no
    dialog and comes to an end? A step looked at alone is not enough: D1RG0A's battle (GPL 62@0x00ef on 1297) takes its
    registration back first and does its work in later steps."""
    steps, seen, todo = dict(units), {0}, [0]
    while todo:
        for _f, acts in steps.get(todo.pop(), ()):
            real = [a for a in acts if not a.startswith('//')]
            if not real or real[-1] == 'Continue()' or any(f'"{var}"' in a or 'StartDialog' in a for a in real):
                continue
            to = _goes_to(real, pc)
            if to is None:
                return True
            if to not in seen:
                seen.add(to)
                todo.append(to)
    return False


def _only_works_out(acts, pc, text_of):
    """The actions of a path that does nothing but work out values from globals before it goes on, or None. What it
    keeps of its locals (restored first, saved last, as they were) does not count."""
    body, calls, i = [_code(a) for a in acts[:-1]], [], 0
    kept, saved, reads = set(), set(), set()
    while i < len(body):
        a, b = body[i], body[i + 1] if i + 1 < len(body) else ''
        m, c = _SET.match(a), _COPY.match(b)
        if m and c and m[1] == c[1] and a.endswith(',0)'):
            x, y = c[1], c[2]
            if y == 'DSOV':
                calls += [a, b]
            elif y == f'{pc}_{x}':
                kept.add(x)
            elif x == f'{pc}_{y}':
                saved.add(y)
            else:
                return None
            i += 2
        elif a == 'FixEngineRoom()' or a == 'SetGlobal("EnginInMaze","GLOBAL",1)':
            calls.append(a)
            i += 1
        elif _TEXT.match(a):
            t = text_of(_TEXT.match(a)[1])
            if t is None or set(re.findall(r'(\w+)\(', t)) - PURE:
                return None
            reads |= set(re.findall(r'\bg\((\w+)\)', t))
            calls.append(a)
            i += 1
        else:
            return None
    return calls if calls and saved <= kept and not reads & kept else None


def _plain(acts):
    """Only variables and worked-out values: nothing that takes time, nothing a later pass waits for."""
    return all(a.startswith('//') or _SET.match(_code(a)) or _COPY.match(_code(a)) or _TEXT.match(_code(a))
               or _code(a) == 'FixEngineRoom()' for a in acts)


def together(units, pc, text_of):
    """The units with every value that is certain to be asked for next worked out ahead (see above)."""
    steps = {uid: list(paths) for uid, paths in units}

    def last(acts):
        """The step a path goes on at when nothing stands behind that write, or None."""
        to = _goes_to(acts, pc)
        return to if to in steps and _goes_to(acts[-1:], pc) == to else None

    def into(uid):
        return [acts for paths in steps.values() for _f, acts in paths if _goes_to(acts, pc) == uid]
    for uid in sorted(steps, reverse=True):
        for f, acts in list(steps[uid]) if uid else ():
            to = last(acts)
            calls = _only_works_out(acts, pc, text_of) if to not in (None, uid) else None
            i = next((i for i, p in enumerate(steps[uid]) if p[1] is acts), None)
            if not calls or i is None or len(steps[uid]) + len(steps[to]) > MAX_PATHS or \
                    any(last(b) is None for b in into(uid)) or \
                    any(a[-1:] == ['Continue()'] for u in (uid, to) for _f, a in steps[u]):
                continue
            steps[uid][i:i + 1] = [(C.simplify(('and', [f, g])), list(b)) for g, b in steps[to]]
            for u, paths in steps.items():
                steps[u] = [(g, b[:-1] + calls + b[-1:]) if _goes_to(b, pc) == uid else (g, b) for g, b in paths]
    # a step without a test needs no pass of its own
    for uid, paths in steps.items():
        for i, (f, acts) in enumerate(paths):
            to = last(acts)
            if to not in (None, uid) and len(steps[to]) == 1 and C.simplify(steps[to][0][0]) == ('const', True) \
                    and _plain(acts) and _plain(steps[to][0][1]):
                paths[i] = (f, acts[:-1] + steps[to][0][1])
    used, todo = {0}, [0]
    while todo:
        for _f, acts in steps.get(todo.pop(), ()):
            to = _goes_to(acts, pc)
            if to is not None and to not in used:
                used.add(to)
                todo.append(to)
    out = [(uid, steps[uid]) for uid, _ in units if uid in used]
    lost = {n for _u, paths in out for _f, acts in paths for a in acts
            for n in map(int, re.findall(rf'SetGlobal\("{pc}","GLOBAL",(\d+)\)', a)) if n in steps and n not in used}
    if lost:
        raise SystemExit(f'{pc}: step(s) {sorted(lost)} are gone, but a path goes there (translate/endless.py)')
    return out
