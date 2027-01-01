"""Plaintext sources for dialogs: WeiDU-style .tra string tables and a D-language subset.

Stage A (extract) writes these files; Stage B (compile) reads them and builds DLG/TLK.
No WeiDU dependency, but the files stay WeiDU / NearInfinity readable.

.tra   @<id> = ~text~                      (delimiter ~, ", % or ~~~~~ chosen to avoid clashes)
.d     BEGIN ~NAME~
       IF ~<trigger lines>~ THEN BEGIN <label>
         SAY @<id>
         IF ~<trigger>~ THEN [REPLY @<id>] [DO ~<actions>~] (GOTO <label> | EXIT | EXTERN ~DLG~ <label>)
       END
State order in the file = DLG state order. A state whose trigger is non-empty is a root
(GemRB tries roots in state order). Trigger/action text: one IE statement per line; an
argument written @<id> is replaced by that string's TLK strref (e.g. SetToken("GS01",@12)).
"""
import os
import re

DELIMS = ('~', '"', '%')
# instant in dialogs: gemrb/override/dlginst.ids (scripts have their own list, scrinst.ids, without AddGlobals: their
# translation counts on it being queued, translate/bafbuild.instant_hits)
_INSTANT = re.compile(
    r'(?:SetGlobal\("[^"]+","\w+",-?\d+\)|SetToken\("[^"]+",(?:@?\d+)\)|SetTokenGlobal\("[^"]+","\w+","[^"]+"\)|'
    r'SetTokenObject\("[^"]+",Player\d\)|AddGlobals\("[^"]+","[^"]+"\)|'
    r'SetGlobalRandom\("[^"]+","\w+",-?\d+,-?\d+(?:,-?\d+)?\)|BitGlobal\("[^"]+","\w+",-?\d+,\d+\)|'
    r'Global(?:Sub|BOr|BAnd)Global\("[^"]+","\w+","[^"]+","\w+"\)|GlobalSh[LR]\("[^"]+","\w+",\d+\)|'
    r'ApplySpell\("DSPIC\d{3}",Myself\)|SetName\(@\d+\)|SetRegularNameStrRef\(Myself,@\d+\)|'
    r'SaveObjectLocation\("GLOBAL\w+","",[^()]+\)|GetStat\("GLOBAL\w+",[^()]+,\d+\)|FixEngineRoom\(\)|'
    r'SetScriptName\("DS\d+(?:_P\d+)?","DS\d+(?:_P\d+)?"\))'
)
_PORTRAIT = re.compile(r'ApplySpell\("DSPIC(\d{3})",Myself\)')
_NAMED = re.compile(r'SetName\(@\d+\)|SetRegularNameStrRef\(Myself,@\d+\)')
BREAK = 'BreakInstants()'

# A helper page (gpl-sites-r3-fields): a dialog state no player reads, put where actions must have run before the next
# page's conditions are tested. Its text is one space: GemRB logs no line for that (DisplayMessage::DisplayStringName),
# and no page of the originals has it (core.join_text strips). compile_d marks it for DSDialogUI.py, which passes it:
# the last condition of its continue transitions sets GLOBAL DSPASS, evaluated as the page opens, after the others held.
HELPER = ' '
PASS_NOW, PASS_LATER = 1, 2      # later: a transition into it leaves something running (a fade, another's actions)
_QUEUED = re.compile(            # done when the page is passed: GemRB runs the owner's queue first, and these don't block
    r'(?:IncrementGlobal|GiveObjectGoldGlobal|GivePartyGoldGlobal|GiveGoldForce|DestroyPartyItem|DestroyItem|PlaySound|'
    r'AddXPObject|GiveItemCreate|ChangeEnemyAlly|MoveGlobal|ApplySpellRES|ForceAIScript|CreateCreatureObjectOffset|'
    r'BreakInstants)\([^()]*(?:\([^()]*\)[^()]*)*\)|ActionOverride\("[^"]+",SetDialog\("[^"]*"\)\)')


def pass_trigger(how):
    return f'TriggerSetGlobal("GLOBALDSPASS",{how})'


def quick(actions):
    """Have the actions all run once GemRB takes the next transition? (HELPER)"""
    return all(_INSTANT.fullmatch(a.strip()) or _QUEUED.fullmatch(a.strip()) for a in actions)


def portrait_action(pid):
    """The dialog's owner shows portrait `pid` from the next page on (0: none): the spell DSPIC<pid> (opcode 107,
    translate/dlgportraits.write_spells) through the instant action 414 ApplySpell (gen_ids.py)."""
    return f'ApplySpell("DSPIC{pid:03d}",Myself)'


def portrait_of(action):
    """The `pid` of a portrait_action, None for any other action."""
    m = _PORTRAIT.fullmatch(action.strip())
    return int(m.group(1)) if m else None


def name_actions(ref):
    """The dialog's owner is called string @ref from the next page on (both names: GemRB prints the short one
    while TalkCount is 0, the long one after, Actor::GetDefaultName; an empty string prints no "Name - "). 288
    SetName and 415 SetRegularNameStrRef are in dlginst.ids (gen_ids.py), like portrait_action."""
    return [f'SetName(@{ref})', f'SetRegularNameStrRef(Myself,@{ref})']


def is_name_action(action):
    """True for an action of name_actions."""
    return bool(_NAMED.fullmatch(action.strip()))


def immediate(actions):
    """True for a transition whose actions are all SetGlobal / AddGlobals / SetToken / SetTokenGlobal
    (dlginst.ids). Compiled with IE_DLG_IMMEDIATE: GemRB then skips the BreakInstants() it queues in front of
    transition actions, so they run at once, before the next state's triggers are evaluated and text tokens are
    expanded (DialogHandler::DialogChooseTransition, Scriptable::AddAction). The dialog translator relies on it
    (translate/dlgbuild.stale_writes). Other actions keep the delayed default."""
    return bool(actions) and all(_INSTANT.fullmatch(a.strip()) for a in actions)


def starts_immediate(actions):
    """Compile with IE_DLG_IMMEDIATE? Also a portrait switch in front of delayed actions: [portrait, BreakInstants(),
    rest] under the flag queues what GemRB queues without it, but the portrait runs before the next page shows."""
    acts = [a.strip() for a in actions]
    return immediate(acts[:acts.index(BREAK)] if BREAK in acts else acts)


def quote(s: str) -> str:
    for d in DELIMS:
        if d not in s:
            return d + s + d
    if '~~~~~' not in s:
        return '~~~~~' + s + '~~~~~'
    raise ValueError(f'cannot quote string: {s[:60]!r}')


# ---------------------------------------------------------------- .tra
class TraTable:
    """text <-> @id table; ids are assigned in first-use order (deterministic extraction)."""

    def __init__(self):
        self.text = {}      # id -> text
        self.ids = {}       # text -> id

    def ref(self, text: str) -> int:
        if text not in self.ids:
            i = len(self.text) + 1
            self.ids[text] = i; self.text[i] = text
        return self.ids[text]

    def write(self, path):
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, 'w', encoding='utf-8', newline='\n') as f:
            f.write('// Dark Sun port: extracted strings (generated; hand edits belong in patches/)\n')
            for i, t in self.text.items():
                f.write(f'@{i} = {quote(t)}\n')

    @classmethod
    def read(cls, path):
        t = cls()
        toks =list(_tokens(open(path, encoding='utf-8').read(), path))
        k = 0
        while k < len(toks):
            kind, v = toks[k]
            if kind != 'ref' or toks[k + 1] != ('word', '=') or toks[k + 2][0] != 'str':
                raise SyntaxError(f'{path}: expected @id = ~text~ near token {k}: {toks[k:k+3]}')
            t.text[v] = toks[k + 2][1]; t.ids.setdefault(toks[k + 2][1], v)
            k += 3
        return t


# ---------------------------------------------------------------- tokenizer
_ARG_REF = re.compile(r'(?<=[,(])\s*@(\d+)(?=\s*[,)])')
_WORD = re.compile(r'[^\s~"%@/=]+|=')


def _tokens(src: str, where=''):
    src = src.replace('\r\n', '\n')
    i, n = 0, len(src)
    while i < n:
        c = src[i]
        if c.isspace():
            i += 1; continue
        if src.startswith('//', i):
            j = src.find('\n', i); i = n if j < 0 else j + 1; continue
        if src.startswith('/*', i):
            j = src.find('*/', i + 2)
            if j < 0:
                raise SyntaxError(f'{where}: unterminated comment')
            i = j + 2; continue
        if src.startswith('~~~~~', i):
            j = src.find('~~~~~', i + 5)
            if j < 0:
                raise SyntaxError(f'{where}: unterminated ~~~~~ string')
            yield ('str', src[i + 5:j]); i = j + 5; continue
        if c in DELIMS:
            j = src.find(c, i + 1)
            if j < 0:
                raise SyntaxError(f'{where}: unterminated {c} string at line {src.count(chr(10), 0, i) + 1}')
            yield ('str', src[i + 1:j]); i = j + 1; continue
        if c == '@':
            m = re.compile(r'@(-?\d+)').match(src, i)
            if not m:
                raise SyntaxError(f'{where}: bad @ref at line {src.count(chr(10), 0, i) + 1}')
            yield ('ref', int(m.group(1))); i = m.end(); continue
        m = _WORD.match(src, i)
        if not m:
            raise SyntaxError(f'{where}: unexpected {c!r} at line {src.count(chr(10), 0, i) + 1}')
        yield ('word', m.group(0)); i = m.end()


# ---------------------------------------------------------------- .d
def _lines(code):
    """IE statements: one per line; a list or a CRLF-joined string -> list of lines."""
    if not code:
        return []
    if isinstance(code, str):
        code = code.replace('\r\n', '\n').split('\n')
    return [l.strip() for l in code if l.strip()]


def _code(lines, indent):
    if not lines:
        return '~~'
    if len(lines) == 1:
        return quote(lines[0])
    pad = '\n' + ' ' * indent
    return quote(pad + pad.join(lines) + '\n' + ' ' * (indent - 2))


def _neg(line):
    return line[1:] if line.startswith('!') else '!' + line


def _merge_key(t):
    return (t.get('reply'), tuple(_lines(t.get('actions'))), t.get('next'), t.get('dlg'))


def _merged(a, b):
    """Trigger lines a, b (AND of all lines) that differ only in one literal, X in one and !X in the other ->
    the shared lines (a | b), else None. OR() lines and random triggers (evaluated anew in each transition, so the
    two are not complementary) are not merged."""
    if len(a) != len(b) or not a:
        return None
    diff = [i for i in range(len(a)) if a[i] != b[i]]
    if len(diff) != 1:
        return None
    x, y = a[diff[0]], b[diff[0]]
    if y != _neg(x) or 'Random' in x or any(l.startswith('OR(') for l in a + b):
        return None
    return a[:diff[0]] + a[diff[0] + 1:]


def merge_transitions(trans):
    """Merge adjacent transitions with the same reply, actions and target whose triggers are complementary in one
    literal (the translator forks a transition on every IF it meets, even when both branches do the same thing:
    2^n copies). Adjacent and mutually exclusive, so the merged one is true exactly when one of the two was, under
    GemRB's last-to-first selection as under any other. Repeats until nothing merges."""
    out = list(trans)
    changed = True
    while changed:
        changed, nxt = False, []
        for t in out:
            if nxt and _merge_key(nxt[-1]) == _merge_key(t):
                m = _merged(_lines(nxt[-1].get('trigger')), _lines(t.get('trigger')))
                if m is not None:
                    nxt[-1] = dict(nxt[-1], trigger=m)
                    changed = True
                    continue
            nxt.append(t)
        out = nxt
    return out


def write_d(name, states, tra: TraTable, header_comment='', *, share_pages=None):
    """states: [{label, trigger, text, trans:[{trigger, reply, actions, next(label|None), dlg}]}]
    text/reply are plain strings (put into `tra`); trigger/actions are line lists or CRLF strings."""
    out = []
    if header_comment:
        out += ['// ' + l for l in header_comment.split('\n')]
    out.append(f'BEGIN ~{name}~')
    if share_pages:
        # Merge before sharing. Redirected GOTOs must not cause extra transition
        # merges (which would also change the transition trace numbers).
        states = share_pages([dict(s, trans=merge_transitions(s['trans'])) for s in states])
    for s in states:
        out.append('')
        out.append(f'IF {_code(_lines(s.get("trigger")), 4)} THEN BEGIN {s["label"]}')
        out.append(f'  SAY @{tra.ref(s["text"])}  // {"(helper page: passes by itself)" if s["text"] == HELPER else _preview(s["text"])}')
        for t in s['trans'] if share_pages else merge_transitions(s['trans']):
            parts = [f'  IF {_code(_lines(t.get("trigger")), 6)} THEN']
            if t.get('reply') is not None:
                parts.append(f'REPLY @{tra.ref(t["reply"])}')
            acts = _lines(t.get('actions'))
            if acts:
                parts.append(f'DO {_code(acts, 6)}')
            if t.get('next') is None:
                parts.append('EXIT')
            elif t.get('dlg') and t['dlg'] != name:
                parts.append(f'EXTERN ~{t["dlg"]}~ {t["next"]}')
            else:
                parts.append(f'GOTO {t["next"]}')
            if t.get('reply') is not None:
                parts.append(f' // {_preview(t["reply"])}')
            out.append(' '.join(parts))
        out.append('END')
    return '\n'.join(out) + '\n'


def _preview(s, n=50):
    s = ' '.join(s.split())
    return s if len(s) <= n else s[:n - 3] + '...'


def parse_d(src: str, where=''):
    """-> (name, states) with the structure write_d takes, texts as ('ref', id) or ('str', text)."""
    toks = list(_tokens(src, where))
    k = 0

    def peek():
        return toks[k] if k < len(toks) else ('eof', None)

    def take(kind=None, val=None):
        nonlocal k
        t = peek()
        if (kind and t[0] != kind) or (val is not None and t[1] != val):
            raise SyntaxError(f'{where}: expected {val or kind}, got {t[1]!r} (token {k})')
        k += 1
        return t[1]

    def text():
        t = peek()
        if t[0] not in ('ref', 'str'):
            raise SyntaxError(f'{where}: expected @id or string, got {t[1]!r}')
        take()
        return t

    take('word', 'BEGIN'); name = take('str')
    states = []
    while peek()[0] != 'eof':
        take('word', 'IF')
        if peek() == ('word', 'WEIGHT'):
            raise SyntaxError(f'{where}: WEIGHT is not supported')
        trig = take('str'); take('word', 'THEN'); take('word', 'BEGIN')
        label = take('word')
        take('word', 'SAY'); say = text()
        trans = []
        while peek() == ('word', 'IF'):
            take(); ttrig = take('str')
            take('word', 'THEN')
            tr = {'trigger': _lines(ttrig), 'reply': None, 'actions': [], 'next': None, 'dlg': None}
            if peek() == ('word', 'REPLY'):
                take(); tr['reply'] = text()
            if peek() == ('word', 'DO'):
                take(); tr['actions'] = _lines(take('str'))
            w = take('word')
            if w == 'EXIT':
                pass
            elif w == 'GOTO':
                tr['next'] = take('word')
            elif w == 'EXTERN':
                tr['dlg'] = take('str'); tr['next'] = take('word')
            else:
                raise SyntaxError(f'{where}: expected GOTO/EXIT/EXTERN in state {label}, got {w!r}')
            trans.append(tr)
        take('word', 'END')
        states.append({'label': label, 'trigger': _lines(trig), 'text': say, 'trans': trans})
    return name, states


def trace_var(name):
    return 'DT' + name.upper()


RAND_PIN = 'DSRAND'
_RANDOMNUM = re.compile(r'\s*(!?)\s*RandomNum\(\s*\d+\s*,\s*(\d+)\s*\)\s*', re.I)
_RANDOMNUM_CMP = re.compile(r'\s*(!?)\s*RandomNum(LT|GT)\(\s*\d+\s*,\s*(\d+)\s*\)\s*', re.I)


def pin_random(lines):
    """Traced builds: a top-level RandomNum(n,k) becomes (DSRAND = k) or (DSRAND = 0 and RandomNum(n,k)),
    as two OR groups, and !RandomNum(n,k) its negation (exclusive reply cases, dlgbuild.exclusive_alts).
    Play leaves DSRAND at 0 (random as before); the test harness sets it so the engine and
    its own dialog model take the same random branch (they roll separately otherwise)."""
    out, in_or = [], 0
    for ln in lines:
        s = ln.strip()
        if in_or:
            in_or -= 1
        elif s.upper().startswith('OR('):
            in_or = int(s[3:s.index(')')])
        else:
            m = _RANDOMNUM.fullmatch(ln)
            if m and m.group(1):   # !RandomNum(n,k): DSRAND != k and (DSRAND != 0 or !RandomNum(n,k))
                out += [f'!Global("{RAND_PIN}","GLOBAL",{m.group(2)})',
                        'OR(2)', f'!Global("{RAND_PIN}","GLOBAL",0)', s]
                continue
            if m:
                pin = f'Global("{RAND_PIN}","GLOBAL",{m.group(2)})'
                out += ['OR(2)', pin, f'Global("{RAND_PIN}","GLOBAL",0)', 'OR(2)', pin, s]
                continue
            m = _RANDOMNUM_CMP.fullmatch(ln)
            if m:
                # RandomNumLT/GT(n,j) is `roll % n < / > j - 1`; pinned, roll % n = DSRAND - 1, so the test is
                # DSRAND < / > j (DSRAND > 0), or DSRAND = 0 and the real roll. Negated: the opposite pin test.
                neg, op, j = m.group(1), m.group(2).upper(), int(m.group(3))
                pin_op = op if not neg else ('GT' if op == 'LT' else 'LT')
                pin_j = j if not neg else (j - 1 if op == 'LT' else j + 1)   # !(D < j) = D > j-1; !(D > j) = D < j+1
                out += ['OR(2)', f'Global{pin_op}("{RAND_PIN}","GLOBAL",{pin_j})', f'Global("{RAND_PIN}","GLOBAL",0)',
                        'OR(2)', f'!Global("{RAND_PIN}","GLOBAL",0)', s]
                continue
        out.append(ln)
    return out


def compile_d(src: str, tra: TraTable, strref, where='', trace=False):
    """D source -> (name, states for ie.formats.write_dlg). strref(text) -> TLK index.
    trace: every transition first sets GLOBAL DT<name> = state*1000 + transition + 1 (0 = never ran), so a GemRB log
    with DebugMode=4 (variables) records the path taken (tools/plain/dlgtrace.py reads it back)."""
    name, states = parse_d(src, where)
    index = {}
    for i, s in enumerate(states):
        if s['label'] in index:
            raise SyntaxError(f'{where}: duplicate state label {s["label"]}')
        index[s['label']] = i

    def sref(t):
        if t[0] == 'str':
            return strref(t[1])
        if t[1] not in tra.text:
            raise KeyError(f'{where}: @{t[1]} not in the .tra table')
        return strref(tra.text[t[1]])

    def code(lines):
        """IE code lines -> CRLF text; @id in argument position becomes the string's strref."""
        txt = '\r\n'.join(lines)
        return _ARG_REF.sub(lambda m: str(sref(('ref', int(m.group(1))))), txt) or None

    def helper(s):
        return (s['text'][1] if s['text'][0] == 'str' else tra.text.get(s['text'][1])) == HELPER

    late = {t['next'] for s in states for t in s['trans'] if not quick(t['actions'])}
    out = []
    for si, s in enumerate(states):
        trans = []
        mark = [pass_trigger(PASS_LATER if s['label'] in late else PASS_NOW)] if helper(s) else []
        for ti, t in enumerate(s['trans']):
            if trace:
                t = dict(t, actions=[f'SetGlobal("{trace_var(name)}","GLOBAL",{si * 1000 + ti + 1})'] + t['actions'],
                         trigger=pin_random(t['trigger']))
            if mark and t['reply'] is None and t['trigger'][-1:] != mark:
                t = dict(t, trigger=t['trigger'] + mark)
            nxt = None
            if t['next'] is not None:
                if t['dlg'] and t['dlg'].upper() != name.upper():
                    raise NotImplementedError(f'{where}: EXTERN needs the target dialog compiled first')
                if t['next'] not in index:
                    raise SyntaxError(f'{where}: GOTO unknown state {t["next"]}')
                nxt = index[t['next']]
            trans.append({'text': sref(t['reply']) if t['reply'] is not None else None,
                          'trigger': code(t['trigger']),
                          'actions': code(t['actions']),
                          'immediate': starts_immediate(t['actions']),
                          'next': nxt})
        out.append({'text': sref(s['text']), 'trigger': code(pin_random(s['trigger']) if trace else s['trigger']),
                    'trans': trans})
    return name, out


class _LocalRef(int):
    """Int placeholder for strref in parallel compile_d; str() marks action/trigger substitutions."""
    def __str__(self):
        return f'\x01{int(self)}\x01'


_LOCAL_REF_RE = re.compile(r'\x01(\d+)\x01')


def _compile_d_chunk(args):
    """Top-level worker for compile_dir: parse and compile a chunk of .d files with local string indices."""
    paths, tra_text, trace = args
    tra = TraTable()
    tra.text = tra_text
    out = []
    for path in paths:
        strings, seen = [], {}

        def local_strref(text):
            i = seen.get(text)
            if i is None:
                i = len(strings); strings.append(text); seen[text] = i
            return _LocalRef(i)

        name, states = compile_d(open(path, encoding='utf-8').read(), tra, local_strref, path, trace)
        for s in states:
            s['text'] = int(s['text'])
            for t in s['trans']:
                if t['text'] is not None:
                    t['text'] = int(t['text'])
        out.append((name, states, strings))
    return out


def compile_dir(src_dir, out_dir, strref, write_dlg, trace=False, pool=None):
    """Stage B: <src>/text/strings.tra + <src>/dlg/*.d -> <out>/<NAME>.DLG. Returns the dialog names."""
    tra = TraTable.read(os.path.join(src_dir, 'text', 'strings.tra'))
    names = []
    ddir = os.path.join(src_dir, 'dlg')
    files = [os.path.join(ddir, fn) for fn in sorted(os.listdir(ddir)) if fn.lower().endswith('.d')]
    if pool is None or len(files) < 16:
        for path in files:
            name, states = compile_d(open(path, encoding='utf-8').read(), tra, strref, path, trace)
            with open(os.path.join(out_dir, name.upper() + '.DLG'), 'wb') as f:
                f.write(write_dlg(states))
            names.append(name)
        return names
    from concurrent.futures import ThreadPoolExecutor
    step = max(1, (len(files) + 31) // 32)
    chunks = [(files[i:i + step], tra.text, trace) for i in range(0, len(files), step)]

    def write_one(item):
        out_path, states = item
        with open(out_path, 'wb') as f:
            f.write(write_dlg(states))

    to_write = []
    for chunk_res in pool.map(_compile_d_chunk, chunks):
        for name, states, strings in chunk_res:
            remap = [strref(s) for s in strings]
            sub = lambda m: str(remap[int(m.group(1))])
            for s in states:
                s['text'] = remap[s['text']]
                if s['trigger']:
                    s['trigger'] = _LOCAL_REF_RE.sub(sub, s['trigger'])
                for t in s['trans']:
                    if t['text'] is not None:
                        t['text'] = remap[t['text']]
                    if t['trigger']:
                        t['trigger'] = _LOCAL_REF_RE.sub(sub, t['trigger'])
                    if t['actions']:
                        t['actions'] = _LOCAL_REF_RE.sub(sub, t['actions'])
            to_write.append((os.path.join(out_dir, name.upper() + '.DLG'), states))
            names.append(name)
    with ThreadPoolExecutor(max_workers=8) as wex:
        list(wex.map(write_one, to_write))
    return names
