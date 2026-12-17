"""Dialog portrait switching (task dialog-portrait-switch).

DS sets the face of its dialog window with SHOW_PIC, and it stays until the next one. GemRB draws the portrait of
the dialog's owner (its CRE's small portrait), read at every page. dlgbuild translates each SHOW_PIC to
dsrc.portrait_action; this pass, run once every owner's own portrait is known, keeps the ones that change what
shows, puts them in front of their transition (so they run before the next page is drawn, dsrc.starts_immediate)
and gives the owner its own portrait back at the end of the dialog. A dialog's first page always shows the owner's
own portrait: no action runs before it, so default_pic prefers what DS shows there.
"""
import os
import re

from ie import formats as F
from plain import dsrc

FX_PORTRAIT = 107               # fx_portrait_change; param2 0 = the small portrait, the one DialogHandler draws
_NAME = re.compile(r'(!?)Name\("DS(\d+)",Myself\)')


def default_pic(pics, roots):
    """The owner's own portrait: the id most first pages show, then the one shown most, then the first reached.
    pics, roots: {PORT id: count} of all pages and of the first ones."""
    order = list(pics)
    return max(order, key=lambda p: (roots.get(p, 0), pics[p], -order.index(p))) if order else 0


def root_owners(trigger):
    """Which speakers a first page with these trigger lines is for, from its Name("DS<oid>",Myself) lines (several
    speakers share a dialog, each with a face of its own): (the only one or None, those it is not for)."""
    only, others, in_or = None, set(), 0
    for line in trigger:
        if in_or:
            in_or -= 1; continue
        if line.startswith('OR('):
            in_or = int(line[3:line.index(')')]); continue
        m = _NAME.fullmatch(line)
        if m and m.group(1):
            others.add(int(m.group(2)))
        elif m:
            only = int(m.group(2))
    return only, frozenset(others)


def may_open(oid, who):
    """Can speaker `oid` open a first page of root_owners `who`?"""
    return who[0] in (None, oid) and oid not in who[1]


def root_counts(pages):
    """[(PORT id, trigger lines)] of a dialog's first pages -> {(PORT id, root_owners): count}."""
    out = {}
    for pid, trigger in pages:
        k = (pid, root_owners(trigger))
        out[k] = out.get(k, 0) + 1
    return out


def _flow(states, owners):
    """{label: {(the owner's own portrait, the one it has while the page shows)}} over all owners and paths."""
    by = {s['label']: s for s in states}
    shown = {s['label']: set() for s in states}
    work = []
    for s in states:
        if s['trigger']:
            who = root_owners(s['trigger'])
            own = {p for o, p in owners.items() if may_open(o, who)} or set(owners.values())
            shown[s['label']] |= {(p, p) for p in own}; work.append(s['label'])
    while work:
        lab = work.pop()
        for t in by[lab]['trans']:
            if t['next'] is None:
                continue
            new = {(p, t['pic']) for p, _ in shown[lab]} if t['pic'] is not None else shown[lab]
            if not new <= shown[t['next']]:
                shown[t['next']] |= new; work.append(t['next'])
    return shown


def switch(states, owners, restore, have):
    """Rewrite the portrait actions of parsed D states in place -> (changes kept, ends that cannot set the owner's
    own portrait back because owners with different ones reach them). owners: {speaker: own portrait, 0 = none};
    restore: set it back at the end; have: ids with art (others show none)."""
    for s in states:
        for t in s['trans']:
            pics = [p for p in map(dsrc.portrait_of, t['actions']) if p is not None]
            t['pic'] = (pics[-1] if pics[-1] in have else 0) if pics else None
            t['actions'] = [a for a in t['actions'] if dsrc.portrait_of(a) is None]
    shown, n, lost = _flow(states, owners), 0, 0
    for s in states:
        for t in s['trans']:
            pic, before = t.pop('pic'), shown[s['label']]
            if t['next'] is None:
                pic = None
                if restore and any(own != now for own, now in before):
                    if len({own for own, _ in before}) == 1:
                        pic = next(iter(before))[0]
                    else:
                        lost += 1
            if pic is None or all(now == pic for _, now in before):
                continue
            n += 1
            rest = t['actions']
            t['actions'] = [dsrc.portrait_action(pic)] + (
                [dsrc.BREAK] if rest and not dsrc.immediate(rest) else []) + rest
    return n, lost


def apply(src_dir, tra, pics, owners, talk, have):
    """Every dialog with a SHOW_PIC (pics): rewrite its .d. owners: {dialog: {speaker: own portrait}}; talk: dialogs
    whose owner stays in the world (a script dialog's helper leaves with the dialog, bafbuild.narrator_dialogs).
    -> ({dialog: changes}, {dialog: ends not set back (switch)}, PORT ids the changes use)."""
    out, lost, used = {}, {}, set()
    for name in sorted(pics):
        p = os.path.join(src_dir, 'dlg', name + '.d')
        if not os.path.exists(p):
            continue
        text = open(p, encoding='utf-8').read()
        if 'DSPIC' not in text:
            continue
        head = text[:text.index('BEGIN ~')]
        _, states = dsrc.parse_d(text, p)
        n, bad = switch(states, owners.get(name) or {None: 0}, name in talk, have)
        plain = lambda ref: tra.text[ref[1]] if ref[0] == 'ref' else ref[1]
        for s in states:
            s['text'] = plain(s['text'])
            for t in s['trans']:
                if t['reply'] is not None:
                    t['reply'] = plain(t['reply'])
                used |= {x for x in map(dsrc.portrait_of, t['actions']) if x is not None}
        with open(p, 'w', encoding='utf-8', newline='\n') as f:
            f.write(head + dsrc.write_d(name, states, tra))
        if n:
            out[name] = n
        if bad:
            lost[name] = bad
    return out, lost, used


def write_spells(out_dir, ids, prefix):
    """DSPIC<id>.SPL: the caster's small portrait becomes <prefix><id>L, or none for 000 (Actor::CopyPortrait)."""
    import rules
    for pid in sorted(ids):
        img = f'{prefix}{pid:03d}L' if pid else 'none'
        with open(os.path.join(out_dir, f'DSPIC{pid:03d}.SPL'), 'wb') as f:
            f.write(rules.spl([(FX_PORTRAIT, 0, 0, F.resref(img))]))
