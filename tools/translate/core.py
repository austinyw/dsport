"""GPL -> IE translation core: naming, static evaluation, conditions -> triggers, ops -> actions.

Everything the translator cannot express is reported as a TODO (with the original GPL) so it can be
hand-ported; generated IE text stays readable and editable.
"""
import os, re, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import gplir

# ------------------------------------------------------------------ naming
# Variables. All GLOBAL scope (IE names <= 32 chars). GPL locals are per-chunk -> prefixed by chunk.
def var_name(kind, idx, chunk):
    return {
        'gflag': f'GF{idx:03d}', 'gnum': f'GN{idx:03d}', 'gbignum': f'GB{idx:02d}',
        'lflag': f'L{chunk:03d}F{idx:02d}', 'lnum': f'L{chunk:03d}N{idx:02d}', 'lbignum': f'L{chunk:03d}B{idx:02d}',
    }.get(kind)


def token_name(kind, idx, chunk):
    return f'GS{idx:02d}' if kind == 'gstr' else f'L{chunk:03d}S{idx:02d}'


def obj_script_name(oid):
    return f'DS{oid}'              # CRE death variable / script name of object `oid`


def cre_name(oid):
    return f'D1C{oid:05d}'         # CRE of object `oid` (built by actors.ActorBuilder.build)


def dlg_name(chunk, offset):
    return f'G{chunk:03d}{offset:04X}'


def order_actions(acts):
    """DestroySelf() ends the actor's queue: nothing queued after it runs. Move it last."""
    return [a for a in acts if 'DestroySelf()' not in a] + [a for a in acts if 'DestroySelf()' in a]


# Engine registers (gname[n], n = slot - 0x20). ASSUMPTIONS (yuan-ti dsun-exe-reference):
#  0 mode, 1-3 GETXY cell, 4 region, 5 active party member, 6/7 the trigger's object, 8 'other',
#  9 time, 10 money, 11 'thing', 12 search result.
GNAME_OBJECT = {5: 'LastTalkedToBy', 6: 'Myself', 7: 'Myself'}
GNAME_STATIC = {0: 0}             # mode register: 0 (exploration) whenever a dialog/trigger runs
GLOBAL_CONST = {}                 # var_key -> value for globals only ever assigned one constant (scan_constants)


def scan_constants(gpldata, field_types):
    """Find global strings assigned exactly one constant value anywhere in GPL/MAS code (e.g. the menu
    title gstr[1] = "What do you say?" set once in MAS 99) so they can be inlined at translation time."""
    import gplir
    seen = {}
    for tag in ('GPL ', 'MAS '):
        for num in sorted(gpldata.types.get(tag, {})):
            try:
                ins_list = gplir.decode(gpldata.get(tag, num), field_types)
            except Exception:
                continue
            for ins in ins_list:
                if ins.name in ('STRING_COPY', 'SET') and ins.args and ins.args[0][0] == 'var' \
                        and ins.args[0][1] == 'gstr':
                    src = ins.args[1]
                    seen.setdefault(('gstr', ins.args[0][2]), set()).add(src[1] if src[0] == 'str' else object())
    GLOBAL_CONST.clear()
    GLOBAL_CONST.update({k: next(iter(v)) for k, v in seen.items() if len(v) == 1 and isinstance(next(iter(v)), str)})
    return dict(GLOBAL_CONST)


# ------------------------------------------------------------------ static evaluation
UNKNOWN = None
_ARITH = {'+': lambda a, b: a + b, '-': lambda a, b: a - b, '*': lambda a, b: a * b,
          '/': lambda a, b: int(a / b) if b else 0, '&': lambda a, b: a & b, '|': lambda a, b: a | b,
          '&~': lambda a, b: a & ~b, '==': lambda a, b: int(a == b), '!=': lambda a, b: int(a != b),
          '>': lambda a, b: int(a > b), '<': lambda a, b: int(a < b), '>=': lambda a, b: int(a >= b),
          '<=': lambda a, b: int(a <= b), '&&': lambda a, b: int(bool(a) and bool(b)),
          '||': lambda a, b: int(bool(a) or bool(b))}


def var_key(e, chunk):
    _, kind, idx = e
    if kind.startswith('l'):
        return (kind, idx, chunk)
    return (kind, idx)


def static(e, env, chunk):
    """Value of expression if statically known, else UNKNOWN."""
    t = e[0]
    if t == 'num':
        return e[1]
    if t == 'str':
        return e[1]
    if t == 'name':
        return ('name', e[1])
    if t == 'accum':
        return env.get('accumv', UNKNOWN)
    if t == 'var':
        if e[1] == 'gname' and e[2] in GNAME_STATIC:
            return GNAME_STATIC[e[2]]
        k = var_key(e, chunk)
        return env.get(k, GLOBAL_CONST.get(k, UNKNOWN))
    if t == 'bin':
        items = e[1]
        acc = static(items[0], env, chunk)
        for i in range(1, len(items), 2):
            op, rhs = items[i], static(items[i + 1], env, chunk)
            if op == '&&' and (acc == 0 or rhs == 0):
                acc = 0; continue
            if op == '||' and ((acc not in (UNKNOWN, 0)) or (rhs not in (UNKNOWN, 0))):
                acc = 1; continue
            if acc is UNKNOWN or rhs is UNKNOWN:
                acc = UNKNOWN; continue
            try:
                acc = _ARITH[op](acc, rhs)
            except TypeError:
                acc = int(acc == rhs) if op == '==' else int(acc != rhs) if op == '!=' else UNKNOWN
        return acc
    return UNKNOWN


# ------------------------------------------------------------------ conditions -> trigger formulas
# formula: ('lit', 'Trigger(...)') | ('not', f) | ('and', [f]) | ('or', [f]) | ('const', bool)
class Untranslatable(Exception):
    pass


def _cmp(var_e, op, c, chunk):
    n = var_name(var_e[1], var_e[2], chunk)
    if n is None:
        raise Untranslatable(f'compare on {var_e}')
    g = lambda trig, v: ('lit', f'{trig}("{n}","GLOBAL",{v})')
    return {'==': g('Global', c), '!=': ('not', g('Global', c)), '>': g('GlobalGT', c), '<': g('GlobalLT', c),
            '>=': ('not', g('GlobalLT', c)), '<=': ('not', g('GlobalGT', c))}[op]


_FLIP = {'==': '==', '!=': '!=', '>': '<', '<': '>', '>=': '<=', '<=': '>='}


def formula(e, env, chunk):
    """Boolean formula for 'e is true' after substituting statically known values."""
    v = static(e, env, chunk)
    if v is not UNKNOWN:
        return ('const', bool(v) if not isinstance(v, tuple) else True)
    t = e[0]
    if t == 'var':
        if e[1] == 'gname':
            raise Untranslatable(f'engine register gname[{e[2]}] as condition')
        return ('not', _cmp(e, '==', 0, chunk))
    if t == 'bin':
        items = e[1]
        if len(items) == 3 and items[1] in _FLIP:
            l, op, r = items
            lv, rv = static(l, env, chunk), static(r, env, chunk)
            if l[0] == 'var' and isinstance(rv, int) and l[1] != 'gname':
                return _cmp(l, op, rv, chunk)
            if r[0] == 'var' and isinstance(lv, int) and r[1] != 'gname':
                return _cmp(r, _FLIP[op], lv, chunk)
            rnd = _rand(l)
            if rnd and isinstance(rv, int) and op == '==':
                if rv >= rnd - 1:            # last value of RAND(n): reached only if all others failed
                    return ('const', True)
                return ('lit', f'RandomNum({rnd},{rv + 1})')
            raise Untranslatable(f'comparison {gpl_text(e)}')
        # left-to-right chain of && / || (GPL has no precedence)
        f = formula(items[0], env, chunk)
        for i in range(1, len(items), 2):
            op = items[i]
            g = formula(items[i + 1], env, chunk)
            if op == '&&':
                f = ('and', [f, g])
            elif op == '||':
                f = ('or', [f, g])
            else:
                raise Untranslatable(f'operator {op} in condition {gpl_text(e)}')
        return simplify(f)
    if t == 'call':
        raise Untranslatable(f'condition on command {e[1].name}')
    raise Untranslatable(f'condition {gpl_text(e)}')


def _rand(e):
    """RAND(n) -> number of outcomes (GPL RAND n = 0..n inclusive, yuan-ti BorlandRandom.Range)."""
    if e[0] == 'call' and e[1].name == 'RAND' and e[1].args and e[1].args[0][0] == 'num':
        return e[1].args[0][1] + 1
    return None


def simplify(f):
    k = f[0]
    if k in ('and', 'or'):
        parts = []
        for p in map(simplify, f[1]):
            if p[0] == 'const':
                if (k == 'and') != p[1]:      # and+False / or+True short-circuit
                    return ('const', k == 'or')
                continue
            parts.extend(p[1] if p[0] == k else [p])
        uniq = []
        for p in parts:                   # dedupe (order kept)
            if p not in uniq:
                uniq.append(p)
        parts = uniq
        for p in parts:                   # x & !x -> False ; x | !x -> True
            if p[0] == 'not' and p[1] in parts:
                return ('const', k == 'or')
        if not parts:
            return ('const', k == 'and')
        return parts[0] if len(parts) == 1 else (k, parts)
    if k == 'not':
        p = simplify(f[1])
        if p[0] == 'const':
            return ('const', not p[1])
        if p[0] == 'not':
            return p[1]
        if p[0] in ('and', 'or'):         # De Morgan
            return simplify(('or' if p[0] == 'and' else 'and', [('not', q) for q in p[1]]))
        return ('not', p)
    return f


def to_triggers(f):
    """Formula -> IE trigger text (CNF with OR(n)); None for 'always'; raises if 'never'."""
    f = simplify(f)
    if f[0] == 'const':
        if f[1]:
            return None
        raise Untranslatable('condition is statically false')
    clauses = f[1] if f[0] == 'and' else [f]
    lines = []
    for c in clauses:
        if c[0] == 'or':
            lits = [_lit(x) for x in c[1]]
            lines.append(f'OR({len(lits)})')
            lines.extend(lits)
        else:
            lines.append(_lit(c))
    return '\r\n'.join(lines)


def _lit(f):
    if f[0] == 'lit':
        return f[1]
    if f[0] == 'not' and f[1][0] == 'lit':
        return '!' + f[1][1]
    raise Untranslatable('condition too complex for CNF')


def negate(f):
    return simplify(('not', f))


# ------------------------------------------------------------------ text helpers
def gpl_text(e):
    t = e[0]
    if t == 'num':
        return str(e[1])
    if t == 'str':
        return repr(e[1])
    if t == 'accum':
        return 'accum'
    if t == 'var':
        return f'{e[1]}[{e[2]}]'
    if t == 'name':
        return f'name(-{e[1]})'
    if t == 'field':
        return f'{e[1]}.{".".join(map(str, e[2]))}'
    if t == 'call':
        return f'{e[1].name}({", ".join(gpl_text(a) for a in e[1].args)})'
    if t == 'bin':
        return '(' + ' '.join(x if isinstance(x, str) else gpl_text(x) for x in e[1]) + ')'
    return str(e)


def instr_text(i):
    return f'{i.name}({", ".join(gpl_text(a) for a in i.args)})'


def obj_ref(e, env, chunk):
    """GPL object expression -> IE object specifier text, or None."""
    if e[0] == 'name':
        return f'"{obj_script_name(e[1])}"'
    if e[0] == 'num' and e[1] == 32766:
        return 'Player1'
    if e[0] == 'var' and e[1] == 'gname' and e[2] in GNAME_OBJECT:
        return GNAME_OBJECT[e[2]]
    return None
