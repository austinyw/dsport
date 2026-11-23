"""Drive GPL -> DLG translation for regions; writes DLG files, assigns dialogs to area actors, reports TODOs.

NOTE (PLAN §12): this currently writes binary DLGs directly. It must be split into an extractor that emits
plaintext (.tra strings + WeiDU-style .d) and a compiler that builds DLG/TLK from those files.
"""
import collections, os, re, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import gpl, gplir
from ie import formats as F
from translate import core as C
from translate.dlgbuild import DialogBuilder, TooBig, END


class Ctx:
    def __init__(self, gpldata, areas, scale, tlk):
        self.g = gpldata
        self.ft = gpl.field_types(gpldata)
        self._chunks = {}
        self.areas = areas            # region id -> Area (with .name, .crop)
        self.scale = scale
        self.tlk = tlk
        self._str = {s: i for i, s in enumerate(tlk) if s}
        self.queue = collections.deque()
        self.requested = set()
        self.region = None

    def chunk(self, num):
        if num not in self._chunks:
            self._chunks[num] = gplir.Chunk(self.g, 'GPL ', num, self.ft)
        return self._chunks[num]

    def has_region(self, r):
        return r in self.areas

    def region_area(self, r):
        return self.areas[r].name if r in self.areas else None

    def point(self, r, tx, ty):
        a = self.areas[r]
        x0, y0, x1, y1 = a.crop
        px = (min(max(tx * 16 + 8, x0), x1 - 1) - x0) * self.scale
        py = (min(max(ty * 16 + 8, y0), y1 - 1) - y0) * self.scale
        return a.name, px, py

    def request_dialog(self, chunk, off):
        name = C.dlg_name(chunk, off)
        if name not in self.requested:
            self.requested.add(name); self.queue.append((chunk, off))
        return name

    def strref(self, text):
        if text not in self._str:
            self.tlk.append(text); self._str[text] = len(self.tlk) - 1
        return self._str[text]


def talk_triggers(gpldata, rid):
    """[(object id, chunk, offset)] for CREATE_TALKTO_TRIGGER in the region's MAS."""
    out = []
    if rid not in gpldata.types.get('MAS ', {}):
        return out
    for ins in gplir.decode(gpldata.get('MAS ', rid), gpl.field_types(gpldata)):
        if ins.name == 'CREATE_TALKTO_TRIGGER':
            off, ch, who = ins.args
            if off[0] == 'num' and ch[0] == 'num' and who[0] == 'name':
                out.append((who[1], ch[1], off[1]))
    return out


def write_dialog(b: DialogBuilder, ctx, out_dir):
    states = []
    root_of = {}
    for cond, s in b.roots:
        if s in root_of:
            continue
        try:
            root_of[s] = C.to_triggers(cond) or 'True()'
        except C.Untranslatable as e:
            b.todo.append((None, -1, '', f'root condition: {e}')); root_of[s] = 'True()'
    # IE root order = state-trigger order = state index order among roots -> renumber roots first
    order = [s for _, s in b.roots if s in root_of]
    order = list(dict.fromkeys(order))
    rest = [i for i in range(len(b.states)) if i not in root_of]
    remap = {old: new for new, old in enumerate(order + rest)}
    for old in order + rest:
        s = b.states[old]
        trans = []
        for t in s['trans']:
            try:
                trig = C.to_triggers(t['cond'])
            except C.Untranslatable as e:
                b.todo.append((None, -1, '', f'transition condition: {e}')); trig = None
            trans.append({'text': ctx.strref(t['text']) if t['text'] is not None else None,
                          'trigger': trig, 'actions': '\r\n'.join(t['actions']) or None,
                          'next': remap[t['next']] if t['next'] != END else None})
        if not trans:
            trans = [{'text': None, 'next': None}]
        states.append({'text': ctx.strref(s['text']), 'trigger': root_of.get(old), 'trans': trans})
    open(os.path.join(out_dir, b.name + '.DLG'), 'wb').write(F.write_dlg(states))
    return states


def translate_regions(ctx, regions, out_dir, report_dir):
    """Translate talk dialogs of `regions`; returns ({region: {oid: dlg}}, stats, todo reasons)."""
    os.makedirs(report_dir, exist_ok=True)
    assign, stats = {}, collections.Counter()
    reasons = collections.Counter()
    for rid in regions:
        ctx.region = rid
        assign[rid] = {}
        for oid, ch, off in talk_triggers(ctx.g, rid):
            assign[rid][oid] = ctx.request_dialog(ch, off)
        todo_lines = []
        while ctx.queue:
            ch, off = ctx.queue.popleft()
            name = C.dlg_name(ch, off)
            b = DialogBuilder(ctx, name)
            try:
                ok = b.build(ch, off)
            except TooBig:
                stats['too_big'] += 1; todo_lines.append(f'{name}: TOO BIG (state limit)'); continue
            except RecursionError:
                stats['recursion'] += 1; todo_lines.append(f'{name}: recursion limit'); continue
            if not ok:
                stats['no_text'] += 1; todo_lines.append(f'{name}: no text (needs BCS)'); continue
            write_dialog(b, ctx, out_dir)
            stats['dialogs'] += 1; stats['states'] += len(b.states); stats['todo'] += len(set(b.todo))
            for c, a, txt, why in dict.fromkeys(b.todo):
                reasons[re.sub(r'\d+', '#', why.split(':')[0])[:60]] += 1
                todo_lines.append(f'{name}: GPL {c}@{a:#06x} {txt}  -- {why}' if c is not None else f'{name}: {why}')
        open(os.path.join(report_dir, f'todo_rgn{rid:02X}.txt'), 'w', encoding='utf-8').write('\n'.join(todo_lines) + '\n')
    return assign, stats, reasons
