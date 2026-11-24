"""Stage A for scripts: GPL region init (MAS chunk) -> plaintext area script <src>/baf/<AREA>.baf.
Stage B (tools/plain/baf.py compile_dir) turns those into BCS.

Model
- DS runs a region's MAS chunk when the region is loaded: variable resets, trigger registration,
  calls into GPL functions. Here it becomes the first block(s) of the area script, guarded so it runs
  once per entry: !Global("DS_AREA","GLOBAL",1000+rid) & AreaCheckObject("<area>",Player1); the
  block sets DS_AREA. (OnCreation is not enough: GemRB keeps master areas loaded, so their
  OnCreation does not fire again on re-entry.)
- The code is executed symbolically (static environment, like dlgbuild). Each dynamic IF splits the
  path; every complete path becomes one block with the path condition (the conditions are mutually
  exclusive, so exactly one block runs). Conditions read the values from before the init, which is
  right: a variable written earlier on the path is in the static environment, and GemRB queues
  SetGlobal, so a runtime check in the same pass would see the old value anyway.
- Dynamic WHILE loops and untranslatable conditions are not run (TODO); untranslatable statements
  stay in the script as `// TODO` comments at their position, and go to todo/todo_rgnXX.txt.
- CREATE_TALKTO_TRIGGER for an actor placed in the region is already the ARE actor's dialog.

Move triggers (session 4)
- CREATE_MOVE_TILE_TRIGGER(x, y, off, chunk, gate) / CREATE_MOVE_BOX_TRIGGER(x, y, w, h, off, chunk, gate)
  seen while running the init are collected (also from called GPL functions). DS fires the handler
  when a party member steps onto a cell of the box. Each becomes an ARE proximity region (trapped,
  TRAP_RESET, invisible) whose script is the handler: `Entered([ANYONE])` + path condition.
  GemRB fires Entered once per entry into the polygon (IF_INTRAP), DS once per step: same for a
  one-cell trigger, fewer firings for a box walked across.
- Handlers that exits.py already turned into travel regions (party TELEPORT elsewhere) are skipped.
- In a handler, gname[5..7] (active member / trigger object) -> LastTrigger. Text pages ->
  DisplayStringNoName(Myself,@id). A MENU needs a dialog: TODO, the path ends there.
"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import gpl, gplir, exits
from translate import core as C
from translate import actions as A

NOOP = {'SHOW_PIC', 'CLEAR_PIC', 'SOURCE_TRACE', 'SOURCE_LINE', 'LOG', 'LOCAL_SUB_TRACE', 'ENDIF',
        'WAIT', 'CONTINUE', 'STRING_END'}
MAX_STEPS = 4000
MAX_PATHS = 32
MAX_DEPTH = 8           # nested splits on one path (a loop of IFs would recurse forever)
AREA_VAR = 'DS_AREA'
HANDLER_GNAME = {5: 'LastTrigger', 6: 'LastTrigger', 7: 'LastTrigger'}
TRAP_INVISIBLE, TRAP_RESET = 1, 2


def area_value(rid):
    return 1000 + rid            # 1042 <-> mas042 (MAS listings are numbered in decimal)


class InitBuilder:
    def __init__(self, ctx, rid, area, placed, handler=False):
        self.ctx, self.rid, self.area, self.placed = ctx, rid, area, placed
        self.handler = handler   # translating a trigger handler (not the region init)
        self.chunks = {}
        self.paths = []          # (formula, [action or '// TODO ...'])
        self.moves = []          # init only: (box (x,y,w,h), offset, chunk, gate, path formula)
        self.todo = []           # (where, instr text, reason)

    # chunk keys: ('MAS ', n) / ('GPL ', n); GPL locals are named per chunk number, MAS locals 1000+n
    def chunk(self, key):
        if key not in self.chunks:
            self.chunks[key] = gplir.Chunk(self.ctx.g, key[0], key[1], self.ctx.ft)
        return self.chunks[key]

    @staticmethod
    def cid(key):
        return key[1] if key[0] == 'GPL ' else 1000 + key[1]

    def note(self, key, ins, why, actions=None):
        where = f'{key[0].strip()}{key[1]}@{ins.addr:#06x}' if ins else f'{key[0].strip()}{key[1]}'
        text = C.instr_text(ins) if ins else ''
        self.todo.append((where, text, why))
        if actions is not None:
            actions.append(f'// TODO {where} {text}  -- {why}')

    def false_target(self, key, addr):
        ch = self.chunk(key); k = ch.index(addr)
        if k is not None and ch.ins[k].name == 'ELSE':
            return addr + ch.ins[k].size
        return addr

    def cond(self, e, env, key, ins, actions):
        try:
            return C.simplify(C.formula(e, env, self.cid(key)))
        except C.Untranslatable as ex:
            self.note(key, ins, f'condition: {ex}; body skipped', actions)
            return ('const', False)

    @staticmethod
    def refine(e, env, cid, truth):
        if truth and e[0] == 'bin' and len(e[1]) == 3 and e[1][1] == '==':
            l, _, r = e[1]
            if l[0] == 'var' and r[0] == 'num' and l[1] != 'gname':
                env[C.var_key(l, cid)] = r[1]

    def build(self, mas):
        self.run(('MAS ', mas), 0, (), {}, ('const', True), [])
        return self.paths

    def build_handler(self, chunk, off):
        saved = dict(C.GNAME_OBJECT)
        C.GNAME_OBJECT.clear(); C.GNAME_OBJECT.update(HANDLER_GNAME)
        try:
            self.run(('GPL ', chunk), off, (), {}, ('const', True), [])
        finally:
            C.GNAME_OBJECT.clear(); C.GNAME_OBJECT.update(saved)
        return self.paths

    def text_of(self, e, env, cid):
        v = C.static(e, env, cid)
        if isinstance(v, str):
            return '<CHARNAME>' if v == '<name>' else v
        if e[0] == 'var' and e[1] in ('gstr', 'lstr'):
            return '<' + C.token_name(e[1], e[2], cid) + '>'
        return '...'

    def flush(self, env, actions):
        t = env.pop('text', '').strip()
        if t:
            actions.append(f'DisplayStringNoName(Myself,{self.ctx.string_ref(t)})')

    def record_move(self, key, ins, env, path, actions):
        cid = self.cid(key)
        v = [C.static(a, env, cid) for a in ins.args]
        if not all(isinstance(x, int) for x in v):
            self.note(key, ins, 'move trigger with computed arguments', actions); return
        if ins.name == 'CREATE_MOVE_TILE_TRIGGER':
            box, (off, ch, gate) = (v[0], v[1], 1, 1), v[2:5]
        else:
            box, (off, ch, gate) = tuple(v[0:4]), v[4:7]
        if C.simplify(path) != ('const', True):
            self.note(key, ins, 'move trigger registered under a condition; registered always', actions)
        self.moves.append((box, off, ch, gate))

    def run(self, key, addr, stack, env, path, actions, depth=0):
        env = dict(env); actions = list(actions)
        steps = 0
        while True:
            steps += 1
            if steps > MAX_STEPS:
                self.note(key, None, f'step limit at {addr:#x}', actions)
                break
            ch = self.chunk(key); k = ch.index(addr)
            if k is None:
                self.note(key, None, f'jump into the middle of an instruction at {addr:#x}', actions)
                break
            ins = ch.ins[k]; nxt = addr + ins.size; n = ins.name; cid = self.cid(key)
            if n in NOOP:
                addr = nxt; continue
            if n == 'ACCUM':
                env['accum'] = ins.args[0]; env.pop('accumv', None); addr = nxt; continue
            if n in ('IF', 'WHILE'):
                tgt = self.false_target(key, gplir.addr_of(ins.args[0]))
                e = env.get('accum', ('num', 0))
                f = self.cond(e, env, key, ins, actions)
                if f[0] == 'const':
                    addr = nxt if f[1] else tgt; continue
                if n == 'WHILE':
                    self.note(key, ins, f'loop on a runtime condition ({C.gpl_text(e)}); not run', actions)
                    addr = tgt; continue
                if len(self.paths) + 1 >= MAX_PATHS or depth >= MAX_DEPTH:
                    self.note(key, ins, 'too many paths; condition assumed true', actions)
                    addr = nxt; continue
                t_env = dict(env); self.refine(e, t_env, cid, True)
                self.run(key, nxt, stack, t_env, C.simplify(("and", [path, f])), actions, depth + 1)
                path = C.simplify(('and', [path, C.negate(f)])); addr = tgt; continue
            if n in ('ELSE', 'WEND', 'JUMP'):
                addr = gplir.addr_of(ins.args[0]); continue
            if n == 'CALL_LOCAL':
                stack = stack + ((key, nxt),); addr = gplir.addr_of(ins.args[0]); continue
            if n == 'CALL_GLOBAL':
                t = C.static(ins.args[1], env, cid)
                if not isinstance(t, int):
                    self.note(key, ins, 'computed global call', actions); addr = nxt; continue
                stack = stack + ((key, nxt),); key = ('GPL ', t); addr = gplir.addr_of(ins.args[0]); continue
            if n in ('LOCAL_RET', 'END_FUNCTION'):
                if not stack:
                    break
                (key, addr), stack = stack[-1], stack[:-1]; continue
            if n == 'EXIT_GPL':
                break
            if n == 'COMPARE':
                env[('cmp', len(stack))] = (ins.args[0], False); addr = nxt; continue
            if n == 'IFCOMPARE':
                ck = ('cmp', len(stack))
                cexpr, matched = env.get(ck, (('num', 0), False))
                nxt_case = gplir.addr_of(ins.args[1])
                if matched:
                    addr = nxt_case; continue
                test = ('bin', (cexpr, '==', ins.args[0]))
                f = self.cond(test, env, key, ins, actions)
                if f[0] == 'const':
                    if f[1]:
                        env[ck] = (cexpr, True); addr = nxt
                    else:
                        addr = nxt_case
                    continue
                if len(self.paths) + 1 >= MAX_PATHS or depth >= MAX_DEPTH:
                    self.note(key, ins, 'too many paths; case assumed not to match', actions)
                    addr = nxt_case; continue
                t_env = dict(env); t_env[ck] = (cexpr, True); self.refine(test, t_env, cid, True)
                self.run(key, nxt, stack, t_env, C.simplify(("and", [path, f])), actions, depth + 1)
                path = C.simplify(('and', [path, C.negate(f)])); addr = nxt_case; continue
            if n == 'ORELSE':
                addr = gplir.addr_of(ins.args[0]) if env.get(('cmp', len(stack)), (None, False))[1] else nxt
                continue
            if n == 'CMPEND':
                env.pop(('cmp', len(stack)), None); addr = nxt; continue
            if n == 'SET':
                self.do_set(ins, env, actions, key); addr = nxt; continue
            if n == 'PRINT_STRING':
                v = C.static(ins.args[1], env, cid)
                if v in ('END', 'CLOSE'):                 # text-window control markers (gstr 2/3)
                    self.flush(env, actions)
                else:
                    env['text'] = env.get('text', '') + self.text_of(ins.args[1], env, cid)
                addr = nxt; continue
            if n == 'PRINT_NEWLINE':
                env['text'] = env.get('text', '') + '\n'; addr = nxt; continue
            if n == 'MENU':
                self.flush(env, actions)
                self.note(key, ins, 'menu in a script (needs a dialog); path ends here', actions)
                break
            if n in ('CREATE_MOVE_TILE_TRIGGER', 'CREATE_MOVE_BOX_TRIGGER') and not self.handler:
                self.record_move(key, ins, env, path, actions); addr = nxt; continue
            if n == 'CREATE_TALKTO_TRIGGER':
                who = ins.args[2]
                if who[0] == 'name' and who[1] in self.placed:
                    addr = nxt; continue              # the ARE actor's dialog field already has it
                self.note(key, ins, 'talk trigger for an object not placed in this region '
                          '(created by TRANSFORM/CLONE?)', actions)
                addr = nxt; continue
            if n.startswith('CREATE_') and n.endswith('_TRIGGER'):
                self.note(key, ins, 'trigger registration not translated yet', actions)
                addr = nxt; continue
            acts, why = A.map_action(ins, env, cid, self.ctx)
            if acts:
                self.flush(env, actions)                  # text shown before what follows it
            actions.extend(acts)
            if why:
                self.note(key, ins, why, actions)
            addr = nxt
        self.flush(env, actions)
        f = C.simplify(path)
        if f != ('const', False):
            self.paths.append((f, C.order_actions(actions)))

    def do_set(self, ins, env, actions, key):
        tgt, val = ins.args
        cid = self.cid(key)
        v = C.static(val, env, cid)
        if tgt[0] == 'var':
            name = C.var_name(tgt[1], tgt[2], cid)
            vk = C.var_key(tgt, cid)
            if name and isinstance(v, int):
                actions.append(f'SetGlobal("{name}","GLOBAL",{v})'); env[vk] = v; return
            env.pop(vk, None)
            if tgt[1] in ('gstr', 'lstr') and isinstance(v, str):
                env[vk] = v; return
        self.note(key, ins, 'assignment not expressible', actions)


def merge_paths(paths):
    """Paths with the same actions (they may differ only in TODO comments) -> one path, conditions OR-ed.
    Comments are kept, anchored before the real action they preceded."""
    groups = []
    for f, acts in paths:
        real = tuple(a for a in acts if not a.startswith('//'))
        anchored = {}
        i = 0
        for a in acts:
            if a.startswith('//'):
                anchored.setdefault(i, []).append(a)
            else:
                i += 1
        for g in groups:
            if g['real'] == real:
                g['f'] = C.simplify(('or', [g['f'], f]))
                for k, cs in anchored.items():
                    g['notes'].setdefault(k, [])
                    g['notes'][k] += [c for c in cs if c not in g['notes'][k]]
                break
        else:
            groups.append({'f': f, 'real': real, 'notes': anchored})
    out = []
    for g in groups:
        acts = []
        for k in range(len(g['real']) + 1):
            acts += g['notes'].get(k, [])
            if k < len(g['real']):
                acts.append(g['real'][k])
        out.append((g['f'], acts))
    return out


def blocks_baf(paths, guard, tail=(), header=''):
    """Paths -> BAF text: one block per (merged) path; `guard` trigger lines first, `tail` actions last."""
    out = [f'// {line}' for line in header.splitlines()]
    for f, acts in merge_paths(paths):
        try:
            cond = C.to_triggers(f)
        except C.Untranslatable as e:
            out.append(f'// TODO path condition not expressible: {e}; block left out')
            continue
        out += ['', 'IF'] + ['  ' + g for g in guard]
        out += ['  ' + c for c in (cond.split('\r\n') if cond else [])]
        out += ['THEN', '  RESPONSE #100']
        out += ['    ' + a for a in list(acts) + list(tail)]
        out += ['END']
    return '\n'.join(out) + '\n'


def box_poly(area, scale, box):
    """Tile box (x, y, w, h) -> area pixel polygon (clamped to the crop like the exits)."""
    x0, y0, x1, y1 = area.crop
    bx, by, bw, bh = box

    def px(x, y):
        return ((min(max(x, x0), x1) - x0) * scale, (min(max(y, y0), y1) - y0) * scale)
    (ax, ay), (bx1, by1) = px(bx * 16, by * 16), px((bx + bw) * 16, (by + bh) * 16)
    cell, W, H = 16 * scale, (x1 - x0) * scale, (y1 - y0) * scale
    # a box (partly) outside the crop clamps to a sliver: keep at least one cell inside the map
    if bx1 - ax < cell:
        ax = min(ax, W - cell); bx1 = ax + cell
    if by1 - ay < cell:
        ay = min(ay, H - cell); by1 = ay + cell
    return [(ax, ay), (bx1, ay), (bx1, by1), (ax, by1)]


def translate_inits(ctx, regions, src_dir):
    """Write <src>/baf/<AREA>.baf (region init) and <AREA><nn>.baf (move-trigger handlers, added to the
    area as proximity regions) for every region with a MAS chunk; append TODOs to
    <src>/todo/todo_rgnXX.txt (after the dialog TODOs). Returns {rid: area script name}."""
    bdir = os.path.join(src_dir, 'baf')
    os.makedirs(bdir, exist_ok=True)
    out = {}
    for rid in regions:
        if rid not in ctx.g.types.get('MAS ', {}):
            continue
        ctx.region = rid
        a = ctx.areas[rid]
        placed = {act['oid'] for act in a.actors if 'oid' in act}
        b = InitBuilder(ctx, rid, a.name, placed)
        paths = b.build(rid)
        v = area_value(rid)
        head = (f'{a.name}: area script, generated from MAS {rid} (region {rid:02X}) by '
                f'tools/translate/bafbuild.py.\nInit: runs once per party entry ({AREA_VAR} = {v}); '
                f'{len(paths)} path(s), {len(b.todo)} TODO(s).')
        text = blocks_baf(paths, [f'!Global("{AREA_VAR}","GLOBAL",{v})', f'AreaCheckObject("{a.name}",Player1)'],
                          [f'SetGlobal("{AREA_VAR}","GLOBAL",{v})'], head)
        with open(os.path.join(bdir, a.name + '.baf'), 'w', encoding='utf-8', newline='\n') as f:
            f.write(text)
        out[rid] = a.name
        todo = [(f'{a.name}.baf', t) for t in b.todo]
        # move-trigger handlers -> proximity regions
        scripts = {}
        for k, (box, off, ch, gate) in enumerate(dict.fromkeys(b.moves)):
            t = exits.handler_teleport(ctx.g, ch, off)    # ctx.g is the GPL data
            if t and t[0] != rid:
                continue                                  # already a travel region (exits.py)
            if (ch, off) not in scripts:
                name = f'{a.name}{len(scripts):02X}'
                h = InitBuilder(ctx, rid, a.name, placed, handler=True)
                hp = h.build_handler(ch, off)
                hhead = (f'{name}: move-trigger handler GPL {ch}@{off:#06x} (region {rid:02X}), '
                         f'proximity region script; {len(hp)} path(s), {len(h.todo)} TODO(s).')
                with open(os.path.join(bdir, name + '.baf'), 'w', encoding='utf-8', newline='\n') as f:
                    f.write(blocks_baf(hp, ['Entered([ANYONE])'], (), hhead))
                scripts[(ch, off)] = name
                todo += [(f'{name}.baf', t) for t in h.todo]
            a.regions.append({'name': f'Move{k}', 'type': 0, 'poly': box_poly(a, ctx.scale, box),
                              'trapped': 1, 'flags': TRAP_INVISIBLE | TRAP_RESET,
                              'script': scripts[(ch, off)]})
        tp = os.path.join(src_dir, 'todo', f'todo_rgn{rid:02X}.txt')
        os.makedirs(os.path.dirname(tp), exist_ok=True)
        with open(tp, 'a', encoding='utf-8', newline='\n') as f:
            for src, (where, txt, why) in dict.fromkeys(todo):
                f.write(f'{src}: GPL {where} {txt}  -- {why}\n')
    return out
