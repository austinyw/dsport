"""GPL talk handler -> DLG states, by symbolic execution.

Model
- Consecutive PRINT_STRING/PRINT_NEWLINE -> one NPC state (text joined); statements after the text,
  up to the next boundary, become actions on every transition leaving that state.
- MENU -> player replies; entry availability -> transition trigger; entry func is a subroutine that
  returns after the MENU (so the reply's last state carries the menu again: the GPL WHILE/MENU loop).
- Dynamic IF/WHILE/RAND compare -> conditional alternatives. After a text state they become text-less
  'continue' transitions (GemRB picks the highest-index true one, so unconditional ones go first);
  after a player choice they duplicate the reply with mutually exclusive triggers; at the root they
  become ordered root states.
- A static environment (values written earlier on the same path) resolves conditions at translation
  time. This matters because IE runs dialog actions *after* the next state's triggers are evaluated.
- GPL semantics: `IF T` jumps to T when accum == 0; T is often the ELSE opcode itself, and landing there
  means "enter the else body" (Else jumps only when the IF branch ran). RAND n = 0..n inclusive.
  IE RandomNum re-rolls per evaluation, so random switches are expressed by ordering (see branch()).
Untranslatable statements are recorded in `todo` and skipped.
"""
import os, re, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import gplir
from translate import core as C
from translate import actions as A

END = 'END'
_SETGLOBAL = re.compile(r'SetGlobal\("([^"]+)"')
NOOP = {'SHOW_PIC', 'CLEAR_PIC', 'SOURCE_TRACE', 'SOURCE_LINE', 'LOG', 'LOCAL_SUB_TRACE', 'ENDIF',
        'WAIT', 'CONTINUE', 'STRING_END'}
# an exit guard's THEN body ends at the first of these (text, a menu or any control flow): not a guard
GUARD_STOP = {'PRINT_STRING', 'PRINT_NEWLINE', 'MENU', 'IF', 'WHILE', 'ELSE', 'ENDIF', 'WEND', 'JUMP',
              'CALL_LOCAL', 'CALL_GLOBAL', 'LOCAL_RET', 'END_FUNCTION', 'COMPARE', 'IFCOMPARE', 'ORELSE',
              'CMPEND'}
MAX_STEPS = 4000
MAX_STATES = 1500
WIDEN = 3          # variants per location before the static environment is dropped
MAX_RUNS = 100000  # work budget per dialog


def _is_yes_no(e):
    return isinstance(e, tuple) and len(e) >= 2 and e[0] == 'call' and getattr(e[1], 'name', None) == 'ASK_YES_NO'


def has_yes_no(e):
    """Does expression `e` contain an ASK_YES_NO() call?"""
    if _is_yes_no(e):
        return True
    if isinstance(e, (tuple, list)):
        return any(has_yes_no(x) for x in e)
    return False


def subst_yes_no(e, v):
    """`e` with every ASK_YES_NO() call replaced by the number v (1 yes, 0 no)."""
    if _is_yes_no(e):
        return ('num', v)
    if isinstance(e, tuple):
        return tuple(subst_yes_no(x, v) for x in e)
    if isinstance(e, list):
        return [subst_yes_no(x, v) for x in e]
    return e


class Alt:
    __slots__ = ('cond', 'actions', 'target')

    def __init__(self, cond, actions, target):
        self.cond, self.actions, self.target = cond, actions, target


class TooBig(Exception):
    pass


class DialogBuilder:
    def __init__(self, ctx, name):
        self.ctx, self.name = ctx, name
        self.states = []            # {'text': str, 'trans': [...]} ; strings converted to strrefs at write time
        self.memo = {}
        self.todo = []
        self.roots = []             # (cond formula, state)
        self.variants = {}          # (kind, chunk, addr, stack) -> count
        self.runs = 0
        self.depth = 0              # >0 while building a state's transitions (0 = at the dialog root)

    # ---------------------------------------------------------------- helpers
    def chunk(self, num):
        return self.ctx.chunk(num)

    def note(self, chunk, ins, why):
        self.todo.append((chunk, ins.addr if ins else -1, C.instr_text(ins) if ins else '', why))

    def false_target(self, chunk, addr):
        """IF/WHILE jump on false to `addr`; landing on an ELSE means 'enter the else body' (skip it)."""
        ch = self.chunk(chunk); k = ch.index(addr)
        if k is not None and ch.ins[k].name == 'ELSE':
            return addr + ch.ins[k].size
        return addr

    @staticmethod
    def fz(env):
        return frozenset((k, v) for k, v in env.items() if k not in ('accum', 'accumv'))

    def widen(self, kind, chunk, addr, stack, env, pending=()):
        """Limit path sensitivity: after WIDEN distinct environments at one location, drop the
        environment there (conditions then become runtime Global() checks). Variables written by the
        `pending` actions (on the transition into this state) are kept: GemRB evaluates this state's
        transition triggers before those queued actions run, so a runtime check would see stale values."""
        loc = (kind, chunk, addr, stack)
        key = (kind, chunk, addr, stack, self.fz(env))
        if key in self.memo:
            return env, key
        if self.variants.get(loc, 0) >= WIDEN:
            written = {m for a in pending for m in _SETGLOBAL.findall(a)}
            env = {k: v for k, v in env.items() if isinstance(k, tuple) and
                   (k[0] == 'cmp' or C.var_name(k[0], k[1], k[2] if len(k) > 2 else chunk) in written)}
            key = (kind, chunk, addr, stack, self.fz(env))
            return env, key
        self.variants[loc] = self.variants.get(loc, 0) + 1
        return env, key

    # ---------------------------------------------------------------- main walker
    def run(self, chunk, addr, stack, env, actions):
        """Execute from (chunk, addr) until a state is produced or the script ends -> list[Alt]."""
        env = dict(env); actions = list(actions)
        self.runs += 1
        if self.runs > MAX_RUNS:
            raise TooBig(self.name)
        steps = 0
        while True:
            steps += 1
            if steps > MAX_STEPS:
                self.note(chunk, None, f'step limit at {addr:#x} (non-dialog loop?)')
                return [Alt(('const', True), actions, END)]
            ch = self.chunk(chunk)
            k = ch.index(addr)
            if k is None:
                self.note(chunk, None, f'jump into the middle of an instruction at {addr:#x}')
                return [Alt(('const', True), actions, END)]
            ins = ch.ins[k]
            nxt = addr + ins.size
            n = ins.name
            if n == 'PRINT_STRING' and self.control(ins, env, chunk):
                addr = nxt; continue                       # END/CLOSE marker with no text before it
            root = self.depth == 0                         # no state yet: nothing to attach actions to
            if n in ('PRINT_STRING', 'PRINT_NEWLINE'):
                return [Alt(('const', True), [] if root else actions,
                            self.text_state(chunk, addr, stack, env, actions, carry=root))]
            if n == 'MENU':
                return [Alt(('const', True), [] if root else actions,
                            self.menu_state(chunk, addr, stack, env, None, [], actions, carry=root))]
            if n in NOOP:
                addr = nxt; continue
            if n == 'ACCUM':
                e, acts, whys = A.accum_effects(ins.args[0], env, chunk, self.ctx)
                actions.extend(acts)
                for why in whys:
                    self.note(chunk, ins, why)
                env['accum'] = e; env.pop('accumv', None)
                addr = nxt; continue
            if n in ('IF', 'WHILE'):
                tgt = self.false_target(chunk, gplir.addr_of(ins.args[0]))
                guard = n == 'IF' and self.exit_guard(chunk, nxt)
                alts = self.branch(chunk, nxt, tgt, stack, env, actions, env.get('accum', ('num', 0)), ins,
                                   guard=guard)
                if alts is not None:
                    return alts
                f = self.cond_of(env.get('accum', ('num', 0)), env, chunk, ins, guard=guard, quiet=True)
                addr = nxt if f[1] else tgt; continue
            if n in ('ELSE', 'WEND', 'JUMP'):
                addr = gplir.addr_of(ins.args[0]); continue
            if n == 'CALL_LOCAL':
                stack = stack + ((chunk, nxt),); addr = gplir.addr_of(ins.args[0]); continue
            if n == 'CALL_GLOBAL':
                tchunk = C.static(ins.args[1], env, chunk)
                if not isinstance(tchunk, int):
                    self.note(chunk, ins, 'computed global call'); addr = nxt; continue
                stack = stack + ((chunk, nxt),); chunk = tchunk; addr = gplir.addr_of(ins.args[0]); continue
            if n in ('LOCAL_RET', 'END_FUNCTION'):
                if not stack:
                    return [Alt(('const', True), actions, END)]
                (chunk, addr), stack = stack[-1], stack[:-1]; continue
            if n == 'EXIT_GPL':
                return [Alt(('const', True), actions, END)]
            if n == 'COMPARE':
                env[('cmp', len(stack))] = (ins.args[0], False)
                addr = nxt; continue
            if n == 'IFCOMPARE':
                key = ('cmp', len(stack))
                cexpr, matched = env.get(key, (('num', 0), False))
                nxt_case = gplir.addr_of(ins.args[1])
                if matched:
                    addr = nxt_case; continue
                test = ('bin', (cexpr, '==', ins.args[0]))
                env2 = dict(env); env2[key] = (cexpr, True)
                alts = self.branch(chunk, nxt, nxt_case, stack, env2, actions, test, ins, else_env=env)
                if alts is not None:
                    return alts
                f = self.cond_of(test, env, chunk, ins)
                if f[1]:
                    env = env2; addr = nxt
                else:
                    addr = nxt_case
                continue
            if n == 'ORELSE':
                if env.get(('cmp', len(stack)), (None, False))[1]:
                    addr = gplir.addr_of(ins.args[0]); continue
                addr = nxt; continue
            if n == 'CMPEND':
                env.pop(('cmp', len(stack)), None); addr = nxt; continue
            if n == 'SET':
                self.do_set(ins, env, actions, chunk); addr = nxt; continue
            # everything else: action mapping
            acts, why = A.map_action(ins, env, chunk, self.ctx)
            actions.extend(acts)
            if why:
                self.note(chunk, ins, why)
            addr = nxt

    def cond_of(self, e, env, chunk, ins, guard=False, quiet=False):
        """An untranslatable condition is assumed true, except an early-out guard (`IF c EXIT_GPL`, e.g.
        out of range or the target is dead): assuming that true would drop the whole handler."""
        try:
            return C.simplify(C.formula(e, env, chunk))
        except C.Untranslatable as ex:
            if not quiet:
                self.note(chunk, ins, f'condition: {ex}; assumed {"false (exit guard)" if guard else "true"}')
            return ('const', not guard)

    def exit_guard(self, chunk, then_addr):
        """True if the THEN body at then_addr runs straight into EXIT_GPL: no text, no control flow."""
        ch = self.chunk(chunk); k = ch.index(then_addr)
        while k is not None and k < len(ch.ins):
            n = ch.ins[k].name
            if n == 'EXIT_GPL':
                return True
            if n in GUARD_STOP:
                return False
            k += 1
        return False

    def branch(self, chunk, then_addr, else_addr, stack, env, actions, cond_e, ins, else_env=None, guard=False):
        """Dynamic condition -> alternatives; None if statically decided."""
        f = self.cond_of(cond_e, env, chunk, ins, guard=guard)
        if f[0] == 'const':
            return None
        t_env = dict(env); e_env = dict(else_env if else_env is not None else env)
        self.refine(cond_e, t_env, chunk)
        out = []
        for a in self.run(chunk, then_addr, stack, t_env, actions):
            out.append(Alt(C.simplify(('and', [f, a.cond])), a.actions, a.target))
        # RandomNum re-rolls per evaluation, so a random switch is expressed by ordering:
        # cases carry RandomNum(n,k) only, the fall-through gets no condition (lowest priority).
        nf = ('const', True) if self.is_random(f) else C.negate(f)
        for a in self.run(chunk, else_addr, stack, e_env, actions):
            out.append(Alt(C.simplify(('and', [nf, a.cond])), a.actions, a.target))
        return out

    @staticmethod
    def is_random(f):
        return f[0] == 'lit' and f[1].startswith('RandomNum(')

    @staticmethod
    def has_random(f):
        return 'RandomNum(' in repr(f)

    @staticmethod
    def refine(e, env, chunk):
        """In the true branch of `var == c`, remember var = c."""
        if e[0] == 'bin' and len(e[1]) == 3 and e[1][1] == '==':
            l, _, r = e[1]
            if l[0] == 'var' and r[0] == 'num' and l[1] != 'gname':
                env[C.var_key(l, chunk)] = r[1]

    def do_set(self, ins, env, actions, chunk):
        tgt, val = ins.args
        v = C.static(val, env, chunk)
        if tgt[0] == 'var':
            name = C.var_name(tgt[1], tgt[2], chunk)
            key = C.var_key(tgt, chunk)
            if name and isinstance(v, int):
                actions.append(f'SetGlobal("{name}","GLOBAL",{v})'); env[key] = v; return
            env[key] = C.OPAQUE                       # later conditions on it are untranslatable
            if tgt[1] in ('gstr', 'lstr') and isinstance(v, str):
                env[key] = v; return
        self.note(chunk, ins, 'assignment not expressible')

    # ---------------------------------------------------------------- states
    def new_state(self, key, text):
        if len(self.states) >= MAX_STATES:
            raise TooBig(self.name)
        s = {'text': text, 'trans': []}
        self.states.append(s)
        idx = len(self.states) - 1
        self.memo[key] = idx
        return idx

    @staticmethod
    def control(ins, env, chunk):
        """DS text-window control strings (gstr[2] = "END": wait for a key / page break, gstr[3] = "CLOSE":
        close the window) are printed like text. Returns 'END'/'CLOSE' or None."""
        v = C.static(ins.args[1] if len(ins.args) > 1 else ins.args[0], env, chunk)
        return v if v in ('END', 'CLOSE') else None

    def text_of(self, e, env, chunk):
        """One PRINT_STRING piece, unstripped: DS appends pieces to one buffer (yuan-ti: a bounded strcat,
        no separator), so 'Do not worry, ' + name + '. Your turn' joins as written."""
        return C.print_text(e, env, chunk)

    def text_state(self, chunk, addr, stack, env, pending=(), carry=False):
        """carry: a root state (no incoming transition): the pending pre-actions become this state's
        post-actions, so following states still treat them as not yet executed."""
        env, key = self.widen(('T', tuple(pending)) if carry else 'T', chunk, addr, stack, env, pending)
        if key in self.memo:
            return self.memo[key]
        idx = self.new_state(key, '')
        self.depth += 1
        try:
            return self._text_state(idx, chunk, addr, stack, env, list(pending) if carry else [])
        finally:
            self.depth -= 1

    def _text_state(self, idx, chunk, addr, stack, env, post):
        env = dict(env); lines = []
        while True:                                       # collect text + trailing silent statements
            ch = self.chunk(chunk); k = ch.index(addr)
            if k is None:
                break
            ins = ch.ins[k]; nxt = addr + ins.size; n = ins.name
            ctl = self.control(ins, env, chunk) if n == 'PRINT_STRING' else None
            if ctl == 'CLOSE':
                addr = nxt; continue
            if ctl == 'END':                               # page break: this state ends, the rest continues
                addr = nxt; break
            if n == 'PRINT_STRING':
                lines.append(self.text_of(ins.args[1] if len(ins.args) > 1 else ins.args[0], env, chunk)); addr = nxt; continue
            if n == 'PRINT_NEWLINE':
                lines.append('\n'); addr = nxt; continue
            if n in NOOP:
                addr = nxt; continue
            if n == 'SET':
                self.do_set(ins, env, post, chunk); addr = nxt; continue
            if n == 'ACCUM':
                e, acts, whys = A.accum_effects(ins.args[0], env, chunk, self.ctx)
                post.extend(acts)
                for why in whys:
                    self.note(chunk, ins, why)
                env['accum'] = e; addr = nxt; continue
            if n in ('ELSE', 'JUMP') and gplir.addr_of(ins.args[0]) > addr:
                # straight-line flow (end of a then-branch): keep collecting, so a prompt printed in a
                # branch still gets the ASK_YES_NO / MENU that follows the IF
                addr = gplir.addr_of(ins.args[0]); continue
            if n in ('CALL_LOCAL', 'CALL_GLOBAL', 'LOCAL_RET', 'END_FUNCTION', 'ELSE', 'WEND', 'JUMP', 'IF',
                     'WHILE', 'COMPARE', 'IFCOMPARE', 'ORELSE', 'CMPEND', 'EXIT_GPL', 'MENU'):
                break
            acts, why = A.map_action(ins, env, chunk, self.ctx)
            post.extend(acts)
            if why:
                self.note(chunk, ins, why)
            addr = nxt
        self.states[idx]['text'] = C.join_text(lines) or '...'
        ch = self.chunk(chunk); k = ch.index(addr)
        if k is not None and ch.ins[k].name == 'MENU':
            self.states[idx]['trans'] = self.menu_trans(chunk, addr, stack, env, post)
        elif k is not None and ch.ins[k].name in ('IF', 'WHILE') and has_yes_no(env.get('accum')):
            self.states[idx]['trans'] = self.yes_no_trans(chunk, addr, stack, env, post)
        else:
            self.states[idx]['trans'] = self.continue_trans(self.run(chunk, addr, stack, env, post))
        return idx

    def menu_state(self, chunk, addr, stack, env, _title, post, pending=(), carry=False):
        env, key = self.widen(('M', tuple(pending)) if carry else 'M', chunk, addr, stack, env, pending)
        if key in self.memo:
            return self.memo[key]
        ins = self.chunk(chunk).ins[self.chunk(chunk).index(addr)]
        idx = self.new_state(key, self.text_of(ins.args[0], env, chunk).strip())
        self.depth += 1
        try:
            self.states[idx]['trans'] = self.menu_trans(chunk, addr, stack, env,
                                                        list(pending) + list(post) if carry else post)
        finally:
            self.depth -= 1
        return idx

    def menu_trans(self, chunk, addr, stack, env, post):
        ch = self.chunk(chunk); ins = ch.ins[ch.index(addr)]
        after = addr + ins.size
        out = []
        for text, func, cond in ins.extra['entries']:
            f = self.cond_of(cond, env, chunk, ins)
            if f == ('const', False):
                continue
            label = self.text_of(text, env, chunk).strip()
            fa = gplir.addr_of(func)
            alts = self.run(chunk, fa, stack + ((chunk, after),), env, post)
            if len(alts) > 1 and any(self.has_random(a.cond) for a in alts):
                # a player reply cannot branch randomly in IE: keep the default (non-random) case
                det = [a for a in alts if not self.has_random(a.cond)] or alts[:1]
                self.note(chunk, ins, f'random outcome after reply {label!r} collapsed to one case')
                alts = det
            for a in alts:
                g = C.simplify(('and', [f, a.cond]))
                if g == ('const', False):
                    continue
                out.append({'text': label, 'cond': g, 'actions': a.actions, 'next': a.target})
        return out

    def yes_no_trans(self, chunk, addr, stack, env, post):
        """ASK_YES_NO (DS1's yes/no prompt after a text) -> 'Yes' / 'No' replies; each runs on with the
        call replaced by 1 / 0 in the pending condition."""
        out = []
        for label, v in (('Yes', 1), ('No', 0)):
            e = dict(env)
            e['accum'] = subst_yes_no(env['accum'], v)
            for a in self.run(chunk, addr, stack, e, post):
                if a.cond == ('const', False):
                    continue
                out.append({'text': label, 'cond': a.cond, 'actions': a.actions, 'next': a.target})
        return out

    @staticmethod
    def continue_trans(alts):
        alts = [a for a in alts if a.cond != ('const', False)]
        alts.sort(key=lambda a: a.cond != ('const', True))      # unconditional first (lowest priority)
        return [{'text': None, 'cond': a.cond, 'actions': a.actions, 'next': a.target} for a in alts]

    # ---------------------------------------------------------------- entry
    def build(self, chunk, addr, stack=()):
        """stack: GPL calls the entry point is inside [(chunk, return address)], for dialogs started from
        the middle of a script (the text returns into the caller)."""
        alts = self.run(chunk, addr, tuple(stack), {}, [])
        if not any(isinstance(a.target, int) for a in alts):
            return False                                   # no text at all: belongs in BCS
        # group alternatives by (target, pre-actions); OR their conditions; clone states that need pre-actions
        groups = {}
        for a in alts:
            if a.cond == ('const', False) or a.target == END:
                continue
            k = (a.target, tuple(a.actions))
            groups.setdefault(k, []).append(a.cond)
        for (tgt, acts), cs in groups.items():
            cond = C.simplify(('or', cs)) if len(cs) > 1 else cs[0]
            if acts:                                       # actions before the first line: clone, push onto exits
                src = self.states[tgt]
                clone = {'text': src['text'],
                         'trans': [dict(t, actions=list(acts) + t['actions']) for t in src['trans']]}
                self.states.append(clone); tgt = len(self.states) - 1
            self.roots.append((cond, tgt))
        # conditional roots first, unconditional (default) last
        self.roots.sort(key=lambda r: r[0] == ('const', True))
        return True
