"""Long runs of variable arithmetic in a dialog's actions, done by one Python call (task gpl-runtime-expressions).

condstore computes conditional assignments with instant actions, up to 80 for one condition, and every transition into the
page repeats them: they were most of the 57 MB of DS2's G1280001. Just before a dialog is written, a run of MIN or more of
them becomes one call of DSExpr's seq(), which does the same steps in the same order. Everything that analyses a
dialog's actions has run by then. Only runs with condstore's scratch globals: other variables stay readable for the
passes that read the .d files.
"""
import re

MIN = 12
CALL_LEN = 4                    # about what a call takes instead (runtime._call)
_STEP = re.compile(r'(?:(SetGlobal|GlobalShR)\("(\w+)","GLOBAL",(-?\d+)\)|(AddGlobals)\("(\w+)","(\w+)"\)|'
                   r'(Global(?:Sub|BAnd|BOr)Global)\("(\w+)","GLOBAL","(\w+)","GLOBAL"\)|'
                   r'(BitGlobal)\("(\w+)","GLOBAL",(-?\d+),(\d+)\))')
OPS = {'SetGlobal': 's', 'GlobalShR': 'r', 'AddGlobals': 'a', 'GlobalSubGlobal': 'd', 'GlobalBAndGlobal': 'n',
       'GlobalBOrGlobal': 'o', 'BitGlobal': 'b'}
_PLAIN = ('SetGlobal("', 'GlobalShR("', 'AddGlobals("', 'GlobalSubGlobal("', 'GlobalBAndGlobal("', 'GlobalBOrGlobal("',
          'BitGlobal("')
SWITCH = 'EnginInMaze'          # FixEngineRoom looks at it: not a variable of ours


def step(action):
    """The text of one arithmetic action, None for any other."""
    m = _STEP.fullmatch(action.strip())
    if not m:
        return None
    op, *args = [g for g in m.groups() if g is not None]
    return None if SWITCH in args else f'{OPS[op]}({",".join(args)})'


def runs(actions):
    """[(start, end)] of the runs to fold."""
    out, start, scratch = [], None, False
    for i, a in enumerate([*actions, '']):
        if a.lstrip().startswith(_PLAIN) and SWITCH not in a and _STEP.fullmatch(a.strip()):
            if start is None:
                start, scratch = i, False
            scratch = scratch or '"DSCOND' in a
        elif start is not None:
            if scratch and i - start >= MIN:
                out.append((start, i))
            start = None
    return out


def size(actions):
    """How many actions are left of `actions` once folded."""
    n = len(actions)
    return n - sum(b - a - CALL_LEN for a, b in runs(actions)) if n >= MIN else n


class _Strings:
    def __init__(self, tra):
        self.tra = tra

    def string_ref(self, text):
        return f'@{self.tra.ref(text)}'


def fold(actions, tra):
    """`actions` with each long run as one call."""
    from translate import runtime
    for a, b in reversed(runs(actions)):
        text = f'seq({",".join(step(x) for x in actions[a:b])})'
        actions = actions[:a] + runtime._call([], text, _Strings(tra)) + actions[b:]
    return actions


def fold_states(states, tra):
    for s in states:
        for t in s['trans']:
            if t.get('actions') and len(t['actions']) >= MIN:
                t['actions'] = fold(t['actions'], tra)
