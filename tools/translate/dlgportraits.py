"""Dialog portrait switching (task dialog-portrait-switch).

DS sets the face of its dialog window with SHOW_PIC, and it stays until the next one. GemRB draws the portrait of
the dialog's owner (its CRE's small portrait), read at every page. dlgbuild translates each SHOW_PIC to
dsrc.portrait_action; this pass, run once every owner's own portrait is known, keeps the ones that change what
shows, puts them in front of their transition (so they run before the next page is drawn, dsrc.starts_immediate)
and gives the owner its own portrait back at the end of the dialog. A dialog's first page always shows the owner's
own portrait: no action runs before it, so default_pic prefers what DS shows there.
"""
import os

from ie import formats as F
from plain import dsrc

FX_PORTRAIT = 107               # fx_portrait_change; param2 0 = the small portrait, the one DialogHandler draws


def default_pic(pics, roots):
    """The owner's own portrait: the id most first pages show, then the one shown most, then the first reached.
    pics, roots: {PORT id: count} of all pages and of the first ones."""
    order = list(pics)
    return max(order, key=lambda p: (roots.get(p, 0), pics[p], -order.index(p))) if order else 0


def _flow(states, defaults):
    """{label: portraits the owner may have while the page shows}: first pages and pages after no change keep it."""
    by = {s['label']: s for s in states}
    shown = {s['label']: set() for s in states}
    work = []
    for s in states:
        if s['trigger']:
            shown[s['label']] |= defaults; work.append(s['label'])
    while work:
        lab = work.pop()
        for t in by[lab]['trans']:
            if t['next'] is None:
                continue
            new = {t['pic']} if t['pic'] is not None else shown[lab]
            if not new <= shown[t['next']]:
                shown[t['next']] |= new; work.append(t['next'])
    return shown


def switch(states, defaults, restore, have):
    """Rewrite the portrait actions of parsed D states in place -> count of changes kept. defaults: the portraits its
    owners have (0 = none); restore: set the only one back at the end; have: ids with art (others show none)."""
    for s in states:
        for t in s['trans']:
            pics = [p for p in map(dsrc.portrait_of, t['actions']) if p is not None]
            t['pic'] = (pics[-1] if pics[-1] in have else 0) if pics else None
            t['actions'] = [a for a in t['actions'] if dsrc.portrait_of(a) is None]
    shown, n = _flow(states, defaults), 0
    for s in states:
        for t in s['trans']:
            pic, before = t.pop('pic'), shown[s['label']]
            if t['next'] is None:
                pic = min(defaults) if restore and len(defaults) == 1 else None
            if pic is None or before <= {pic}:
                continue
            n += 1
            rest = t['actions']
            t['actions'] = [dsrc.portrait_action(pic)] + (
                [dsrc.BREAK] if rest and not dsrc.immediate(rest) else []) + rest
    return n


def apply(src_dir, tra, pics, defaults, talk, have):
    """Every dialog with a SHOW_PIC (pics): rewrite its .d. defaults: {dialog: {owner portraits}}; talk: dialogs whose
    owner stays in the world (a script dialog's helper leaves with the dialog, bafbuild.narrator_dialogs).
    -> ({dialog: changes}, PORT ids the changes use)."""
    out, used = {}, set()
    for name in sorted(pics):
        p = os.path.join(src_dir, 'dlg', name + '.d')
        if not os.path.exists(p):
            continue
        text = open(p, encoding='utf-8').read()
        if 'DSPIC' not in text:
            continue
        head = text[:text.index('BEGIN ~')]
        _, states = dsrc.parse_d(text, p)
        n = switch(states, defaults.get(name) or {0}, name in talk, have)
        for s in states:
            s['text'] = tra.text[s['text'][1]]
            for t in s['trans']:
                if t['reply'] is not None:
                    t['reply'] = tra.text[t['reply'][1]]
                used |= {x for x in map(dsrc.portrait_of, t['actions']) if x is not None}
        with open(p, 'w', encoding='utf-8', newline='\n') as f:
            f.write(head + dsrc.write_d(name, states, tra))
        if n:
            out[name] = n
    return out, used


def write_spells(out_dir, ids, prefix):
    """DSPIC<id>.SPL: the caster's small portrait becomes <prefix><id>L, or none for 000 (Actor::CopyPortrait)."""
    import rules
    for pid in sorted(ids):
        img = f'{prefix}{pid:03d}L' if pid else 'none'
        with open(os.path.join(out_dir, f'DSPIC{pid:03d}.SPL'), 'wb') as f:
            f.write(rules.spl([(FX_PORTRAIT, 0, 0, F.resref(img))]))
