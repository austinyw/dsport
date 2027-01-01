"""BAF (IE script source) -> BCS compiler, plus a BCS reader/decompiler for round-trip checks.

Mirrors GemRB b33f0e7 exactly where it matters:
  - parameters: GameScript/ParseText.cpp (GenerateActionCore / GenerateTriggerCore / ParseObject):
    signature letters from action.ids / trigger.ids (I S O P A), ints -> int0/int1/int2 in order,
    strings -> string0/string1, objects -> objects[1], objects[2] (objects[0] only for ActionOverride),
    'merge strings' actions/triggers (SetGlobal, Global, ...): "<area[:6] over '******'><name>",
    lower-cased; nested object functions (LastTalkedToBy(Myself)) push outward: innermost first;
    [a.b.c] object specifiers map to script.2da's OBJECT_IDS_COUNT ids in order.
  - layout: GameScript/ParseBCS.cpp (each element on its own line; the action parameter line is
    `i0 x y i1 i2"s0" "s1" AC` with no space before the first quote).
  - objects: 7 fields (ea general race class specific gender alignmen) + 5 filters + "name"OB
    (no space before OB, or DecodeObject warns), no extra parameters. Our script.2da sets
    ADDITIONAL_RECT = 1: an object may carry a rectangle, written in BAF as <object>[l.t.r.b]
    (area px, right/bottom exclusive) and in BCS as `<fields> <filters> [l.t.r.b] "name"OB`;
    objects without one are written as before (DecodeObject tolerates the missing rect).
    The DLG text parser has no rectangles: they work in BCS only.
  - a response needs at least one action (an empty one gets NoAction()).
  - the action parameter line is read by sscanf: if string0 is empty, string1 is never read.
Verified in-game: tests/scenarios/baf_roundtrip.json runs tests/baf/dstest.baf.

BAF accepted:
    IF
      [!]Trigger(args)        one per line; OR(n) groups the next n triggers
    THEN
      RESPONSE #<weight>
        Action(args)
    END
Comments: // to end of line, /* ... */. Symbols in I parameters with an ids table (I:Value*Boolean)
resolve from the ids search path; bare numbers always work. Object names: "DS318", Myself,
Player1, LastTalkedToBy(Myself), [0.0.0.0.0.0.0] / [PC] (symbolic specifiers need ea.ids etc.).

usage:
  baf.py compile <in.baf> <out.bcs>      [--ids DIR ...]
  baf.py decompile <in.bcs>              [--ids DIR ...]   (readable dump, for diffs)
  baf.py check <in.baf>                  compile, read back, compare structure
"""
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
import paths
DEFAULT_IDS = [os.path.join(paths.SRC, 'override'), paths.OVR, os.path.join(paths.DEMO, 'override')]
FLAGS_JSON = os.path.join(os.path.dirname(HERE), 'ie', 'gsflags.json')
GS_CPP = os.path.join(paths.REF, 'gemrb-src', 'gemrb', 'core', 'GameScript', 'GameScript.cpp')

OBJ_FIELDS = 7
OBJ_IDS = ['ea', 'general', 'race', 'class', 'specific', 'gender', 'alignmen']
NESTING = 5
ACTION_OVERRIDE = 1
OR_TRIGGER = 0x4089 & 0x3fff


class BafError(Exception):
    pass


# ---------------------------------------------------------------- tables

def gs_flags():
    """{'actions': [...merge-strings names], 'triggers': [...], 'direct': [...]} from GemRB's
    GameScript.cpp (cached in tools/ie/gsflags.json so the compiler works without ref/)."""
    if os.path.exists(GS_CPP):
        src = open(GS_CPP, encoding='utf-8', errors='replace').read()
        out = {'actions': [], 'triggers': [], 'direct': []}
        for name, flags in re.findall(r'\{\s*"(\w+)"\s*,\s*[\w:]+\s*,\s*([^}]*)\}', src):
            if 'AF_MERGESTRINGS' in flags:
                out['actions'].append(name)
            if 'TF_MERGESTRINGS' in flags:
                out['triggers'].append(name)
            if 'AF_DIRECT' in flags:
                out['direct'].append(name)
        old = json.load(open(FLAGS_JSON, encoding='utf-8')) if os.path.exists(FLAGS_JSON) else None
        if old != out:
            json.dump(out, open(FLAGS_JSON, 'w', encoding='utf-8', newline='\r\n'), indent=1)
        return out
    return json.load(open(FLAGS_JSON, encoding='utf-8'))


class Ids:
    """IDS lookup over a search path (first file found wins, like an override directory)."""

    def __init__(self, dirs=None):
        self.dirs = dirs or DEFAULT_IDS
        self.cache = {}

    def path(self, name):
        for d in self.dirs:
            for n in (name.lower() + '.ids', name.upper() + '.IDS', name.upper() + '.ids'):
                p = os.path.join(d, n)
                if os.path.exists(p):
                    return p
        return None

    def lines(self, name):
        p = self.path(name)
        if not p:
            return None
        out = []
        for ln in open(p, encoding='latin-1').read().splitlines():
            m = re.match(r'\s*(-?(?:0x[0-9a-fA-F]+|\d+))\s+(.+?)\s*$', ln)
            if m:
                out.append((int(m.group(1), 0), m.group(2)))
        return out

    def symbols(self, name):
        key = name.lower()
        if key not in self.cache:
            ls = self.lines(name)
            self.cache[key] = None if ls is None else {}
            for v, s in ls or []:
                self.cache[key].setdefault(s.lower(), v)
        return self.cache[key]

    def value(self, table, sym):
        t = self.symbols(table)
        if t is None:
            raise BafError(f'symbol {sym!r} needs {table}.ids, which is not on the ids path')
        if sym.lower() not in t:
            raise BafError(f'{sym!r} is not in {table}.ids')
        return t[sym.lower()]

    def functions(self, table):
        """action/trigger ids -> {lowername: (id, [(letter, name, idsname)], signature)}; first wins, except over
        a line with more strings than an action has room for (gen_ids.EXTRA_ACTIONS gives a name of those a line of
        its own, which GemRB takes too)."""
        key = '#f' + table
        if key not in self.cache:
            ls = self.lines(table)
            if ls is None:
                raise BafError(f'{table}.ids not found on {self.dirs}')
            out = {}
            for v, s in ls:
                m = re.match(r'(\w+)\((.*)\)$', s)
                if not m:
                    continue
                params = []
                for p in filter(None, m.group(2).split(',')):
                    pm = re.match(r'\s*([A-Za-z]):([^*]*)\*?(\w*)', p)
                    if not pm:
                        params = None  # malformed ids line (GemRB would choke on it too): skip it
                        break
                    params.append((pm.group(1).lower(), pm.group(2), pm.group(3)))
                if params is not None:
                    name = m.group(1).lower()
                    # Explicit BAF alias for gen_ids' instant resref overload.
                    # Keep ApplySpell(O,I) and queued ApplySpellRES on 160.
                    if name == 'applyspell' and v == 414:
                        out['applyspellinstant'] = (v, params, s)
                    if name in out and v >= 400 and [q[0] for q in out[name][1]] == ['s'] * 3:
                        del out[name]
                    out.setdefault(name, (v, params, s))
            self.cache[key] = out
        return self.cache[key]


# ---------------------------------------------------------------- source parsing

def strip_comments(src):
    out, i, n, q = [], 0, len(src), False
    while i < n:
        c = src[i]
        if q:
            out.append(c)
            if c == '"':
                q = False
            i += 1
        elif c == '"':
            q = True; out.append(c); i += 1
        elif src.startswith('//', i):
            while i < n and src[i] != '\n':
                i += 1
        elif src.startswith('/*', i):
            j = src.find('*/', i + 2)
            seg = src[i:(n if j < 0 else j + 2)]
            out.append('\n' * seg.count('\n'))
            i = n if j < 0 else j + 2
        else:
            out.append(c); i += 1
    return ''.join(out)


TOKEN = re.compile(r'\s*(?:(IF|THEN|END|RESPONSE)\b|(#\s*-?\d+)|(!?\s*\w+\s*\())', re.I)


def calls(src, pos):
    """Read one `name(...)` call with balanced parens and quoted strings starting at pos."""
    depth, i, q = 0, pos, False
    while i < len(src):
        c = src[i]
        if q:
            if c == '"':
                q = False
        elif c == '"':
            q = True
        elif c == '(':
            depth += 1
        elif c == ')':
            depth -= 1
            if depth == 0:
                return src[pos:i + 1], i + 1
        i += 1
    raise BafError(f'unbalanced parentheses at: {src[pos:pos + 60]!r}')


def parse_baf(src, where='<baf>'):
    """-> [ {'triggers': [str], 'responses': [(weight, [str])]} ]"""
    src = strip_comments(src)
    blocks, i, n = [], 0, len(src)

    def line_of(p):
        return src.count('\n', 0, p) + 1

    def expect(word):
        nonlocal i
        m = TOKEN.match(src, i)
        if not m or (m.group(1) or '').upper() != word:
            raise BafError(f'{where}:{line_of(i)}: expected {word}, got {src[i:i + 40].strip()!r}')
        i = m.end()

    # Don't slice and strip the remaining megabytes again for every block.
    nonspace = re.compile(r'\S')
    while nonspace.search(src, i):
        expect('IF')
        trig = []
        while True:
            m = TOKEN.match(src, i)
            if not m:
                raise BafError(f'{where}:{line_of(i)}: bad trigger near {src[i:i + 40].strip()!r}')
            if m.group(1):
                break
            if not m.group(3):
                raise BafError(f'{where}:{line_of(i)}: unexpected {m.group(0).strip()!r}')
            start = m.start(3)
            text, i = calls(src, start)
            trig.append(re.sub(r'^!\s*', '!', text))
        expect('THEN')
        resp = []
        while True:
            m = TOKEN.match(src, i)
            if m and (m.group(1) or '').upper() == 'END':
                i = m.end(); break
            if not m or (m.group(1) or '').upper() != 'RESPONSE':
                raise BafError(f'{where}:{line_of(i)}: expected RESPONSE or END')
            i = m.end()
            m = TOKEN.match(src, i)
            if not m or not m.group(2):
                raise BafError(f'{where}:{line_of(i)}: expected #weight after RESPONSE')
            weight = int(m.group(2)[1:].strip()); i = m.end()
            acts = []
            while True:
                m = TOKEN.match(src, i)
                if not m or m.group(1) or m.group(2):
                    break
                text, i = calls(src, m.start(3))
                if text.startswith('!'):
                    raise BafError(f'{where}:{line_of(i)}: actions cannot be negated: {text}')
                acts.append(text)
            resp.append((weight, acts))
        blocks.append({'triggers': trig, 'responses': resp})
    return blocks


def split_args(s):
    """Top-level comma split of the text between the outer parens (quotes, [] and () respected)."""
    out, cur, depth, q = [], [], 0, False
    for c in s:
        if q:
            cur.append(c)
            if c == '"':
                q = False
            continue
        if c == '"':
            q = True
        elif c in '([':
            depth += 1
        elif c in ')]':
            depth -= 1
        elif c == ',' and depth == 0:
            out.append(''.join(cur).strip()); cur = []
            continue
        cur.append(c)
    if ''.join(cur).strip() or out:
        out.append(''.join(cur).strip())
    return out


# ---------------------------------------------------------------- encoding

def new_obj():
    return {'fields': [0] * OBJ_FIELDS, 'filters': [0] * NESTING, 'name': ''}


def is_null(o):
    return o is None or (not any(o['fields']) and not any(o['filters']) and not o['name'] and not o.get('rect'))


class Compiler:
    def __init__(self, ids=None, strref=None):
        """strref: optional callback @id (int) -> TLK strref, for integer arguments written @<id>
        (strings from <src>/text/strings.tra, like the D compiler)."""
        self.ids = ids or Ids()
        self.strref = strref
        f = gs_flags()
        self.merge_act = set(f['actions'])
        self.merge_trig = set(f['triggers'])
        self.direct = set(f['direct'])
        self.actions = self.ids.functions('action')
        self.triggers = self.ids.functions('trigger')

    # -- parameters
    def obj(self, a):
        o = new_obj()
        a = a.strip()
        if a == '':
            return None
        # object rectangle (script.2da ADDITIONAL_RECT = 1): <object>[left.top.right.bottom], area pixels,
        # right/bottom exclusive. Only objects inside it match (GemRB Targets::FilterObjectRect).
        m = re.fullmatch(r'(.+?)\s*\[\s*(-?\d+)\s*\.\s*(-?\d+)\s*\.\s*(-?\d+)\s*\.\s*(-?\d+)\s*\]', a, re.S)
        if m:
            o = self.obj(m.group(1)) or new_obj()
            o['rect'] = tuple(int(m.group(k)) for k in range(2, 6))
            return o
        if a.startswith('"'):
            if not a.endswith('"'):
                raise BafError(f'bad object name {a}')
            o['name'] = a[1:-1][:32]
            return o
        if a.startswith('['):
            self.specifier(a, o)
            return o
        # nested functions: Outer(Inner(...)) -> filters [inner, ..., outer]
        chain, rest = [], a
        while True:
            m = re.match(r'(\w+)\s*(?:\((.*)\))?\s*$', rest, re.S)
            if not m:
                raise BafError(f'bad object {a!r}')
            chain.append(m.group(1))
            inner = (m.group(2) or '').strip()
            if m.group(2) is None or inner == '':
                break
            if inner.startswith('['):
                self.specifier(inner, o)
                break
            if re.fullmatch(r'"[^"]*"', inner):            # LastHitter("DS5"): GemRB filters the actor of that name
                o['name'] = inner[1:-1][:32]
                break
            rest = inner
        if len(chain) > NESTING:
            raise BafError(f'object nesting deeper than {NESTING}: {a}')
        for k, fn in enumerate(reversed(chain)):
            o['filters'][k] = self.ids.value('object', fn) if not re.fullmatch(r'-?\d+', fn) else int(fn)
        return o

    def specifier(self, a, o):
        body = a.strip()[1:].rstrip(']')
        for k, part in enumerate(body.split('.')):
            if k >= OBJ_FIELDS:
                raise BafError(f'too many object specifier fields: {a}')
            part = part.strip()
            if re.fullmatch(r'-?\d+', part):
                o['fields'][k] = int(part)
            elif part.lower().startswith('anyone') or part == '':
                o['fields'][k] = 0
            else:
                o['fields'][k] = self.ids.value(OBJ_IDS[k], part)

    def integer(self, a, idsname):
        a = a.strip()
        if re.fullmatch(r'-?(0x[0-9a-fA-F]+|\d+)', a):
            return int(a, 0)
        if re.fullmatch(r'@\d+', a):
            if not self.strref:
                raise BafError(f'{a}: string reference without a .tra table')
            return self.strref(int(a[1:]))
        if not idsname:
            raise BafError(f'{a!r}: a symbol needs an ids table in the signature')
        # GemRB allows OR-ing symbols with | (Flags1|Flags2)
        return sum(self.ids.value(idsname, s.strip()) for s in a.split('|'))

    @staticmethod
    def string(a):
        a = a.strip()
        if not (len(a) >= 2 and a[0] == a[-1] and a[0] in '"#'):
            raise BafError(f'expected a quoted string, got {a!r}')
        return a[1:-1]

    def encode(self, text, table, merge):
        """Common action/trigger parameter encoding. -> (id, record, name)"""
        neg = text.startswith('!')
        body = text[1:] if neg else text
        m = re.match(r'\s*(\w+)\s*\((.*)\)\s*$', body, re.S)
        if not m:
            raise BafError(f'bad call {text!r}')
        name = m.group(1).lower()
        if name not in table:
            raise BafError(f'unknown {"trigger" if table is self.triggers else "action"} {m.group(1)}')
        fid, params, sig = table[name]
        args = split_args(m.group(2))
        if len(args) > len(params):
            raise BafError(f'{m.group(1)}: {len(args)} arguments, signature has {len(params)} ({sig})')
        args += [''] * (len(params) - len(args))
        r = {'id': fid, 'neg': neg, 'ints': [0, 0, 0], 'strs': ['', ''], 'objs': [None, None, None],
             'point': (0, 0), 'name': name}
        ni = ns = 0
        no = 0 if (table is self.actions and fid == ACTION_OVERRIDE) else 1
        k = 0
        while k < len(params):
            letter, pname, idsn = params[k]
            a = args[k]
            if letter == 'i':
                if ni > 2:
                    raise BafError(f'{name}: more than 3 integers')
                r['ints'][ni] = self.integer(a, idsn) if a else 0
                ni += 1
            elif letter == 's':
                if ns > 1:
                    raise BafError(f'{name}: more than 2 strings')
                s = self.string(a) if a else ''
                # merge with the following S parameter (the area/context) when flagged
                if name in merge and k + 1 < len(params) and params[k + 1][0] == 's':
                    ctx = self.string(args[k + 1]) if args[k + 1] else ''
                    val = ('******' + s.lower())[:40]
                    val = ctx.lower()[:6] + val[len(ctx[:6]):]
                    r['strs'][ns] = val
                    k += 1
                else:
                    r['strs'][ns] = s.lower()[:40]
                ns += 1
            elif letter == 'o':
                if no > 2:
                    raise BafError(f'{name}: too many objects')
                r['objs'][no] = self.obj(a) if a else None
                no += 1
            elif letter == 'p':
                pm = re.fullmatch(r'\[\s*(-?\d+)\s*[.,]\s*(-?\d+)\s*\]', a.strip()) if a else None
                if a and not pm:
                    raise BafError(f'{name}: bad point {a!r}')
                r['point'] = (int(pm.group(1)), int(pm.group(2))) if pm else (0, 0)
            elif letter == 'a':
                inner = self.action(a)
                inner['objs'][0] = r['objs'][0]
                return inner
            else:
                raise BafError(f'{name}: unsupported parameter type {letter}')
            k += 1
        return r

    def trigger(self, text):
        r = self.encode(text, self.triggers, self.merge_trig)
        r['type'] = 'trigger'
        return r

    def action(self, text):
        if text.strip().startswith('!'):
            raise BafError(f'actions cannot be negated: {text}')
        r = self.encode(text, self.actions, self.merge_act)
        if r['name'] in self.direct:
            raise BafError(f'{r["name"]} is an engine-internal action (AF_DIRECT)')
        r['type'] = 'action'
        return r

    def compile(self, src, where='<baf>'):
        blocks = []
        for b in parse_baf(src, where):
            trig = []
            for t in b['triggers']:
                try:
                    trig.append(self.trigger(t))
                except BafError as e:
                    raise BafError(f'{where}: {t}: {e}')
            ors = [t for t in trig if t['id'] & 0x3fff == OR_TRIGGER]
            for k, t in enumerate(trig):
                if t['id'] & 0x3fff == OR_TRIGGER and k + t['ints'][0] >= len(trig):
                    raise BafError(f'{where}: OR({t["ints"][0]}) has too few triggers after it')
            resp = []
            for w, acts in b['responses']:
                out = []
                for a in acts:
                    try:
                        out.append(self.action(a))
                    except BafError as e:
                        raise BafError(f'{where}: {a}: {e}')
                if not out:
                    # GemRB's reader can't take a response without actions (it stops at a weight
                    # line without AC and then misreads the closing RE)
                    out.append(self.action('NoAction()'))
                resp.append((w, out))
            blocks.append({'triggers': trig, 'responses': resp})
        return blocks


# ---------------------------------------------------------------- BCS text

def obj_line(o):
    o = o or new_obj()
    nums = ' '.join(str(v) for v in o['fields'] + o['filters'])
    if o.get('rect'):                  # DecodeObject: '[' right after the last filter's separator
        nums += ' [%d.%d.%d.%d]' % o['rect']
    return f'{nums} "{o["name"]}"OB'  # no space: DecodeObject expects OB right after the quote


def write_bcs(blocks):
    L = ['SC']
    for b in blocks:
        L += ['CR', 'CO']
        for t in b['triggers']:
            flags = 1 if t['neg'] else 0
            i0, i1, i2 = t['ints']
            L += ['TR', f'{t["id"]} {i0} {flags} {i1} {i2} "{t["strs"][0]}" "{t["strs"][1]}" OB',
                  obj_line(t['objs'][1]), 'TR']
        L += ['CO', 'RS']
        for w, acts in b['responses']:
            L.append('RE')
            first = True
            for a in acts:
                L.append(f'{w}AC' if first else 'AC')
                first = False
                L.append(f'{a["id"]}OB')
                L += [obj_line(a['objs'][0]), 'OB', obj_line(a['objs'][1]), 'OB', obj_line(a['objs'][2])]
                i0, i1, i2 = a['ints']
                x, y = a['point']
                L.append(f'{i0} {x} {y} {i1} {i2}"{a["strs"][0]}" "{a["strs"][1]}" AC')
            if first:
                raise BafError('empty response (compile() gives it NoAction())')
            L.append('RE')
        L += ['RS', 'CR']
    L.append('SC')
    return '\n'.join(L) + '\n'


def read_bcs(text):
    """Structural reader with GemRB's line discipline (ParseBCS.cpp). -> blocks like Compiler.compile
    (names unresolved). Raises BafError on anything GemRB would misread."""
    lines = text.split('\n')
    k = 0

    def nxt():
        nonlocal k
        if k >= len(lines):
            raise BafError('unexpected end of BCS')
        k += 1
        return lines[k - 1].rstrip('\r')

    def dec_obj(ln):
        m = re.fullmatch(r'((?:-?\d+ ){%d})(?:\[(-?\d+)\.(-?\d+)\.(-?\d+)\.(-?\d+)\] )?"([^"]*)"OB'
                         % (OBJ_FIELDS + NESTING), ln)
        if not m:
            raise BafError(f'bad object line: {ln!r}')
        nums = [int(v) for v in m.group(1).split()]
        o = {'fields': nums[:OBJ_FIELDS], 'filters': nums[OBJ_FIELDS:], 'name': m.group(6)}
        if m.group(2) is not None:
            o['rect'] = tuple(int(m.group(k)) for k in range(2, 6))
        return None if is_null(o) and not o.get('rect') else o

    if nxt() != 'SC':
        raise BafError('missing SC')
    blocks = []
    while True:
        ln = nxt()
        if ln == 'SC':
            break
        if ln != 'CR' or nxt() != 'CO':
            raise BafError(f'expected CR/CO at line {k}')
        trig = []
        while True:
            ln = nxt()
            if ln == 'CO':
                break
            if ln != 'TR':
                raise BafError(f'expected TR at line {k}: {ln!r}')
            m = re.fullmatch(r'(\d+) (-?\d+) (\d+) (-?\d+) (-?\d+) "([^"]*)" "([^"]*)" OB', nxt())
            if not m:
                raise BafError(f'bad trigger line {k}: {lines[k - 1]!r}')
            o = dec_obj(nxt())
            if nxt() != 'TR':
                raise BafError(f'missing closing TR at line {k}')
            trig.append({'id': int(m.group(1)), 'neg': bool(int(m.group(3)) & 1),
                         'ints': [int(m.group(2)), int(m.group(4)), int(m.group(5))],
                         'strs': [m.group(6), m.group(7)], 'objs': [None, o, None], 'point': (0, 0)})
        if nxt() != 'RS':
            raise BafError(f'expected RS at line {k}')
        resp = []
        while True:
            ln = nxt()
            if ln == 'RS':
                break
            if ln != 'RE':
                raise BafError(f'expected RE at line {k}: {ln!r}')
            m = re.fullmatch(r'(\d+)AC', nxt())
            if not m:
                raise BafError(f'bad response weight line {k}')
            w, acts = int(m.group(1)), []
            while True:
                ln = nxt()
                if ln == 'RE':
                    break
                am = re.fullmatch(r'(\d+)OB', ln)
                if not am:
                    raise BafError(f'bad action id line {k}: {ln!r}')
                o0 = dec_obj(nxt()); assert nxt() == 'OB'
                o1 = dec_obj(nxt()); assert nxt() == 'OB'
                o2 = dec_obj(nxt())
                pm = re.fullmatch(r'(-?\d+) (-?\d+) (-?\d+) (-?\d+) (-?\d+)"([^"]*)" "([^"]*)" AC', nxt())
                if not pm:
                    raise BafError(f'bad action parameter line {k}: {lines[k - 1]!r}')
                v = [int(pm.group(j)) for j in range(1, 6)]
                acts.append({'id': int(am.group(1)), 'objs': [o0, o1, o2], 'ints': [v[0], v[3], v[4]],
                             'point': (v[1], v[2]), 'strs': [pm.group(6), pm.group(7)], 'neg': False})
                ln = nxt()
                if ln == 'RE':
                    break
                if ln != 'AC':
                    raise BafError(f'expected AC or RE at line {k}: {ln!r}')
            resp.append((w, acts))
        if nxt() != 'CR':
            raise BafError(f'expected CR at line {k}')
        blocks.append({'triggers': trig, 'responses': resp})
    return blocks


def same(a, b):
    """Structural equality of two compiled block lists (ignores names/types)."""
    keys = ('id', 'neg', 'ints', 'strs', 'point')

    def norm(r, trig):
        d = {k: (r[k] & 0x3fff if (k == 'id' and trig) else r[k]) for k in keys}
        d['ints'] = list(d['ints']); d['strs'] = list(d['strs']); d['point'] = tuple(d['point'])
        d['objs'] = [None if is_null(o) else o for o in r['objs']]
        return d
    if len(a) != len(b):
        return False
    for x, y in zip(a, b):
        if [norm(t, 1) for t in x['triggers']] != [norm(t, 1) for t in y['triggers']]:
            return False
        if [(w, [norm(r, 0) for r in acts]) for w, acts in x['responses']] != \
           [(w, [norm(r, 0) for r in acts]) for w, acts in y['responses']]:
            return False
    return True


# ---------------------------------------------------------------- decompile (for reading/diffing)

def decompile(blocks, ids=None):
    ids = ids or Ids()
    acts = {v: s for s, (v, p, sig) in ((s, t) for s, t in ids.functions('action').items())}
    trig = {v & 0x3fff: s for s, (v, p, sig) in ids.functions('trigger').items()}
    asig = {v: sig for s, (v, p, sig) in ids.functions('action').items()}
    tsig = {v & 0x3fff: sig for s, (v, p, sig) in ids.functions('trigger').items()}
    objn = {}
    for v, s in ids.lines('object') or []:
        objn.setdefault(v, s)

    def o(x):
        if x and x.get('rect'):
            base = o(dict(x, rect=None))
            return (base if base != '""' else '[0]') + '[%d.%d.%d.%d]' % x['rect']
        if is_null(x):
            return '""'
        f = [objn.get(v, str(v)) for v in x['filters'] if v]
        s = f'"{x["name"]}"' if x['name'] else ''
        for fn in f:                    # filters run innermost first (Compiler.obj): [Myself, NearestEnemyOf]
            s = f'{fn}({s})' if s else fn
        if any(x['fields']):
            spec = '[' + '.'.join(str(v) for v in x['fields']) + ']'
            s = f'{s}({spec})' if s else spec
        return s or '""'

    def call(r, sig):
        m = re.match(r'(\w+)\((.*)\)', sig)
        name, params = m.group(1), [p for p in m.group(2).split(',') if p]
        out, ni, ns, no = [], 0, 0, (0 if r.get('_ao') else 1)
        merged = False
        for p in params:
            t = p.split(':')[0].lower()
            if t == 'i':
                out.append(str(r['ints'][ni])); ni += 1
            elif t == 's':
                if merged:
                    merged = False; continue
                s = r['strs'][ns]; ns += 1
                if re.match(r'^(global|locals|myarea|\*{6}|[a-z0-9]{6})', s) and len(s) > 6 and \
                        name.lower() in _MERGED:
                    out.append(f'"{s[6:]}"'); out.append(f'"{s[:6].upper()}"'); merged = True
                else:
                    out.append(f'"{s}"')
            elif t == 'o':
                out.append(o(r['objs'][no])); no += 1
            elif t == 'p':
                out.append(f'[{r["point"][0]}.{r["point"][1]}]')
        return f'{name}({",".join(out)})'

    L = []
    for b in blocks:
        L.append('IF')
        for t in b['triggers']:
            L.append('  ' + ('!' if t['neg'] else '') + call(t, tsig.get(t['id'] & 0x3fff, f'Trigger{t["id"]}()')))
        L.append('THEN')
        for w, a in b['responses']:
            L.append(f'  RESPONSE #{w}')
            for r in a:
                c = call(r, asig.get(r['id'], f'Action{r["id"]}()'))
                if not is_null(r['objs'][0]):
                    c = f'ActionOverride({o(r["objs"][0])},{c})'
                L.append('    ' + c)
        L.append('END\n')
    return '\n'.join(L)


_MERGED = set()


class _MissStrref(Exception):
    pass


def _compile_baf_chunk(args):
    """Top-level worker for compile_dir: compile a chunk of .baf files whose @ids are all in known_strrefs."""
    paths, out_dir, ids_dirs, known_strrefs = args
    if known_strrefs is None:
        sref = None
    else:
        def sref(tid):
            if tid not in known_strrefs:
                raise _MissStrref(tid)
            return known_strrefs[tid]
    c = Compiler(Ids(ids_dirs) if ids_dirs else None, sref)
    done = []
    for path in paths:
        fn = os.path.basename(path)
        name = os.path.splitext(fn)[0].upper()
        if len(name) > 8:
            raise BafError(f'{path}: script name {name} is longer than 8 characters')
        try:
            blocks = c.compile(open(path, encoding='utf-8').read(), path)
        except _MissStrref:
            done.append((path, None))
            continue
        text = write_bcs(blocks)
        if not same(blocks, read_bcs(text)):
            raise BafError(f'{path}: internal: BCS does not read back the same')
        with open(os.path.join(out_dir, name + '.BCS'), 'w', encoding='latin-1', newline='\n') as f:
            f.write(text)
        done.append((path, name))
    return done


def compile_dir(src_dir, out_dir, ids=None, strref=None, pool=None, known_strrefs=None):
    """Stage B: <src>/*.baf -> <out>/<NAME>.BCS (name = file stem, upper case). Returns the names.
    Every script is checked to read back the same before it is written. strref: see Compiler."""
    c = Compiler(ids, strref)
    _MERGED.update(c.merge_act | c.merge_trig)
    files = [os.path.join(src_dir, fn) for fn in sorted(os.listdir(src_dir)) if fn.lower().endswith('.baf')]
    names = []
    if pool is None or len(files) < 16 or (strref is not None and known_strrefs is None):
        for path in files:
            blocks = c.compile(open(path, encoding='utf-8').read(), path)
            text = write_bcs(blocks)
            if not same(blocks, read_bcs(text)):
                raise BafError(f'{path}: internal: BCS does not read back the same')
            name = os.path.splitext(os.path.basename(path))[0].upper()
            if len(name) > 8:
                raise BafError(f'{path}: script name {name} is longer than 8 characters')
            with open(os.path.join(out_dir, name + '.BCS'), 'w', encoding='latin-1', newline='\n') as f:
                f.write(text)
            names.append(name)
        return names
    ids_dirs = ids.dirs if ids is not None else None
    step = max(1, (len(files) + 31) // 32)
    chunks = [(files[i:i + step], out_dir, ids_dirs, known_strrefs) for i in range(0, len(files), step)]
    for chunk_res in pool.map(_compile_baf_chunk, chunks):
        for path, name in chunk_res:
            if name is None:
                blocks = c.compile(open(path, encoding='utf-8').read(), path)
                text = write_bcs(blocks)
                if not same(blocks, read_bcs(text)):
                    raise BafError(f'{path}: internal: BCS does not read back the same')
                name = os.path.splitext(os.path.basename(path))[0].upper()
                with open(os.path.join(out_dir, name + '.BCS'), 'w', encoding='latin-1', newline='\n') as f:
                    f.write(text)
            names.append(name)
    return names


def main(argv):
    ids_dirs = []
    while '--ids' in argv:
        i = argv.index('--ids'); ids_dirs.append(argv[i + 1]); del argv[i:i + 2]
    ids = Ids(ids_dirs or None)
    if not argv:
        print(__doc__); return 2
    cmd = argv[0]
    c = Compiler(ids)
    _MERGED.update(c.merge_act | c.merge_trig)
    if cmd == 'compile':
        blocks = c.compile(open(argv[1], encoding='utf-8').read(), argv[1])
        text = write_bcs(blocks)
        if not same(blocks, read_bcs(text)):
            raise BafError('internal: BCS does not read back the same')
        open(argv[2], 'w', encoding='latin-1', newline='\n').write(text)
        print(f'{argv[2]}: {len(blocks)} blocks')
    elif cmd == 'decompile':
        print(decompile(read_bcs(open(argv[1], encoding='latin-1').read()), ids))
    elif cmd == 'check':
        blocks = c.compile(open(argv[1], encoding='utf-8').read(), argv[1])
        text = write_bcs(blocks)
        print('round trip:', 'ok' if same(blocks, read_bcs(text)) else 'MISMATCH')
        print(text)
    else:
        print(__doc__); return 2
    return 0


if __name__ == '__main__':
    try:
        sys.exit(main(sys.argv[1:]))
    except BafError as e:
        print('error:', e, file=sys.stderr)
        sys.exit(1)
