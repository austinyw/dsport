"""Dialog portrait switching (task dialog-portrait-switch).

DS sets the face of its dialog window with SHOW_PIC, and it stays until the next one. GemRB draws the portrait of
the dialog's owner (its CRE's small portrait), read at every page. dlgbuild translates each SHOW_PIC to
dsrc.portrait_action; this pass, run once every owner's own portrait is known, keeps the ones that change what
shows, puts them in front of their transition (so they run before the next page is drawn, dsrc.starts_immediate)
and gives the owner its own portrait back at the end of the dialog. A dialog's first page always shows the owner's
own portrait: no action runs before it, so default_pic prefers what DS shows there. A script dialog's owner is a
helper made for it, one per picture the starting scripts show (bafbuild.START_FACE): owners has an entry for each.
GemRB also prints the owner's name before each page's text (DS prints none): where the face is another's, the same
transition sets the owner's name to that face's creature's or to none (dsrc.name_actions, face_names), and the
owner's own name comes back with its own face (task dialog-second-speaker-name).
"""
import os
import re

import sidejob
from ie import formats as F
from plain import dsrc
from translate.instances import ID_VAR

FX_PORTRAIT = 107               # fx_portrait_change; param2 0 = the small portrait, the one DialogHandler draws
# a speaker's identity test: by name, or by the mark of an object placed more than once (instances.mark_speakers,
# which runs before this pass)
_NAME = re.compile(rf'(!?)(?:Name\("DS(\d+)",Myself\)|Global\("{ID_VAR}","LOCALS",(\d+)\))')


def default_pic(pics, roots):
    """The owner's own portrait: the id most first pages show, then the one shown most, then the first reached.
    pics, roots: {PORT id: count} of all pages and of the first ones."""
    order = list(pics)
    return max(order, key=lambda p: (roots.get(p, 0), pics[p], -order.index(p))) if order else 0


def root_owners(trigger):
    """Which speakers a first page with these trigger lines is for, from its identity tests (_NAME; several
    speakers share a dialog, each with a face of its own): (the only one or None, those it is not for)."""
    only, others, in_or = None, set(), 0
    for line in trigger:
        if in_or:
            in_or -= 1; continue
        if line.startswith('OR('):
            in_or = int(line[3:line.index(')')]); continue
        m = _NAME.fullmatch(line)
        if not m:
            continue
        oid = int(m.group(2) or m.group(3))
        if m.group(1):
            others.add(oid)
        else:
            only = oid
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
    """{label: {(speaker, its own portrait, the one it has while the page shows)}} over all owners and paths."""
    by = {s['label']: s for s in states}
    shown = {s['label']: set() for s in states}
    work = []
    for s in states:
        if s['trigger']:
            who = root_owners(s['trigger'])
            own = {(o, p) for o, p in owners.items() if may_open(o, who)} or set(owners.items())
            shown[s['label']] |= {(o, p, p) for o, p in own}; work.append(s['label'])
    while work:
        lab = work.pop()
        for t in by[lab]['trans']:
            if t['next'] is None:
                continue
            new = {(o, p, t['pic']) for o, p, _ in shown[lab]} if t['pic'] is not None else shown[lab]
            if not new <= shown[t['next']]:
                shown[t['next']] |= new; work.append(t['next'])
    return shown


def face_names(chosen, names):
    """{PORT id: the name printed while a page shows it on another owner}: the name of the one creature with that
    portrait, else ' ' (no name; GemRB trims the name, and an empty one prints no "Name - "). DS prints no name at
    all, but GemRB's is the owner's, which is wrong on such a page (task dialog-second-speaker-name).
    chosen: {speaker: own portrait}; names: {speaker: name}."""
    by = {}
    for o, p in chosen.items():
        by.setdefault(p, set()).add((names.get(o) or '').strip())
    return {p: next(iter(n)) if len(n) == 1 and next(iter(n)) else ' ' for p, n in by.items()}


def switch(states, owners, restore, have, names=None, faces=None, ref=None):
    """Rewrite the portrait actions of parsed D states in place -> (changes kept, ends that cannot set the owner's
    own portrait or name back because owners with different ones reach them). owners: {speaker: own portrait,
    0 = none}; restore: set it back at the end; have: ids with art (others show none). names: {speaker: its name,
    None or missing = not known}; faces: face_names; ref: text -> @id
    (TraTable.ref). Without names the owner's name stays on every page."""
    for s in states:
        for t in s['trans']:
            pics = [p for p in map(dsrc.portrait_of, t['actions']) if p is not None]
            t['pic'] = (pics[-1] if pics[-1] in have else 0) if pics else None
            t['actions'] = [a for a in t['actions'] if dsrc.portrait_of(a) is None and not dsrc.is_name_action(a)]
    shown, n, lost = _flow(states, owners), 0, 0

    def name(o, own, now):
        if own != now:
            return (faces or {}).get(now, ' ')
        return names.get(o)

    for s in states:
        for t in s['trans']:
            pic, before = t.pop('pic'), shown[s['label']]
            if t['next'] is None:
                pic = None
                if restore and any(own != now for _, own, now in before):
                    if len({own for _, own, _ in before}) == 1:
                        pic = next(iter(before))[1]
                    else:
                        lost += 1
            if pic is None or all(now == pic for _, _, now in before):
                continue
            n += 1
            rest, set_name = t['actions'], []
            if names is not None:
                cur = [(name(o, own, now), name(o, own, pic)) for o, own, now in before]
                after = {b for _, b in cur}
                if any(a != b for a, b in cur) and None not in {a for a, _ in cur} | after:   # None: not known
                    if len(after) > 1 and not restore:         # helpers that start with different faces: this one's name
                        after = {(faces or {}).get(pic, ' ')}
                    if len(after) == 1:
                        set_name = dsrc.name_actions(ref(next(iter(after))))
                    elif t['next'] is None:
                        lost += 1
            # rest may already start with instant actions and a BreakInstants() (dlgbuild.party_name_tokens):
            # keep them in front of the break
            head = rest[:rest.index(dsrc.BREAK)] if dsrc.BREAK in rest else rest
            t['actions'] = [dsrc.portrait_action(pic)] + set_name + (
                [dsrc.BREAK] if rest and not dsrc.immediate(head) else []) + rest
    return n, lost


def apply(src_dir, tra, pics, owners, talk, have, names=None, faces=None):
    """Every dialog with a SHOW_PIC (pics): rewrite its .d. owners: {dialog: {speaker: own portrait}}; talk: dialogs
    whose owner stays in the world (a script dialog's helper leaves with the dialog, bafbuild.narrator_dialogs; it
    has no name); names: {speaker: CRE name}; faces: face_names (switch).
    -> ({dialog: changes}, {dialog: ends not set back (switch)}, PORT ids the changes use)."""
    out, lost, used = {}, {}, set()
    jobs = []
    for name in sorted(pics):
        p = os.path.join(src_dir, 'dlg', name + '.d')
        if os.path.exists(p):
            jobs.append((p, name, owners.get(name) or {None: 0}, name in talk))
    for (p, name, *_), got in zip(jobs, sidejob.spread(_one, jobs, _share, (tra, have, names, faces),
                                                         weight=lambda j: os.path.getsize(j[0]))):
        if got is None:
            continue
        n, bad, shows, new, text = got
        if new:
            ids = {NEW_REF + k: tra.ref(t) for k, t in enumerate(new)}      # numbered in this order, as if written here
            with open(p, 'w', encoding='utf-8', newline='\n') as f:
                f.write(NEW_REFS.sub(lambda m: str(ids[int(m[0])]), text))
        used |= shows
        if n:
            out[name] = n
        if bad:
            lost[name] = bad
    return out, lost, used


NEW_REF = 1_900_000_000                       # the @id a worker gives a text the table does not have yet
NEW_REFS = re.compile(r'\b19\d{8}\b')
_shared = None


class _Refs:
    """TraTable.ref on a copy of the table, with the texts it lacks in `new`, in first-use order."""
    def __init__(self, tra):
        self.tra, self.new = tra, {}

    def ref(self, text):
        i = self.tra.ids.get(text)
        return i if i is not None else self.new.setdefault(text, NEW_REF + len(self.new))


def _share(*shared):
    global _shared
    _shared = shared


def _one(job):
    """One dialog of apply() -> None (no portraits), or (changes, ends not set back, PORT ids, its new texts, and the
    text to write if there are any: without them it is written here)."""
    p, name, owners, in_talk = job
    tra, have, names, faces = _shared
    who = names if in_talk or names is None else {**names, **dict.fromkeys(owners, ' ')}
    with open(p, encoding='utf-8') as f:
        text = f.read()
    if 'DSPIC' not in text:
        return None
    refs, used = _Refs(tra), set()
    head = text[:text.index('BEGIN ~')]
    _, states = dsrc.parse_d(text, p)
    n, bad = switch(states, owners, in_talk, have, who, faces, refs.ref)
    plain = lambda ref: tra.text[ref[1]] if ref[0] == 'ref' else ref[1]
    for s in states:
        s['text'] = plain(s['text'])
        for t in s['trans']:
            if t['reply'] is not None:
                t['reply'] = plain(t['reply'])
            used |= {x for x in map(dsrc.portrait_of, t['actions']) if x is not None}
    text = head + dsrc.write_d(name, states, refs)
    if refs.new:
        return n, bad, used, list(refs.new), text
    with open(p, 'w', encoding='utf-8', newline='\n') as f:
        f.write(text)
    return n, bad, used, [], None


HELPER_LEAVES = 20             # ticks after a script dialog in which its helper has gone (a script pass: 16)
OWNER_ACTIONS = ('Enemy()', 'Attack(', 'RunAwayFrom(')   # bare in a script dialog = run by Player1 (its old owner)

# the earliest of these; at one position the smallest string, as min() over (position, pattern) picked before
_OWNER_SCAN = re.compile('|'.join(re.escape(a) for a in sorted(OWNER_ACTIONS + ('ActionOverride(', '//'))))


_PAREN = re.compile('[()]')


def _wrap_owner_actions(text):
    """Bare Enemy()/Attack(..)/RunAwayFrom(..) in a .d -> ActionOverride(Player1,..): the dialog's owner was
    Player1 and is now a helper, so they keep acting on Player1 (comments and ActionOverride bodies kept)."""
    # one linear scan: DS2 dialogs run to 17 MB, and a find per pattern per hit plus text[j:] copies was quadratic
    out, i, n = [], 0, 0
    while True:
        m = _OWNER_SCAN.search(text, i)
        if not m:
            return ''.join(out) + text[i:], n
        j, a = m.start(), m.group()
        if a == '//':                                    # a comment: to the end of its line
            k = text.find('\n', j); k = len(text) if k < 0 else k
            out.append(text[i:k]); i = k; continue
        if a != 'ActionOverride(' and j > 0 and (text[j - 1].isalnum() or text[j - 1] == '_'):
            out.append(text[i:j + 1]); i = j + 1; continue  # part of a longer name
        k, depth = text.index('(', j) + 1, 1
        while depth:
            p = _PAREN.search(text, k)
            k, depth = p.end(), depth + (1 if p.group() == '(' else -1)
        call = text[j:k]
        if a == 'ActionOverride(':
            out.append(text[i:k])
        else:
            out.append(text[i:j] + f'ActionOverride(Player1,{call})'); n += 1
        i = k


_TO_PARTY = re.compile(r'(?m)^([^\n]*?)(ActionOverride\((?!Player\d)([^(),\n]+|\[[^\]\n]*\]),)MoveToObject\(Player1\)\)')


def walk_after_helper(text, ticks):
    """A creature that a script dialog (or the response that opens one) sends to Player1 waits `ticks` first. The
    dialog's helper beside him blocks the path search (TraversabilityCache ignores DNJ_UNHINDERED) until its own
    script pass, up to 16 ticks after the talk: the walk found no path and ended at once, and the creature's NOORDERS
    handler ran where it stood (task narrator-blocks-go-party). Both orders wait in the creature's queue."""
    return _TO_PARTY.sub(lambda m: f'{m[1]}{m[2]}SmallWait({ticks}))\n{re.match(" *", m[1])[0]}{m[0][len(m[1]):]}', text)


def wrap_file(p):
    """_wrap_owner_actions and walk_after_helper on the .d file p in place -> how many actions the first wrapped."""
    with open(p, encoding='utf-8', newline='') as f:
        text = f.read()
    old = text
    text, n = _wrap_owner_actions(text) if any(a in text for a in OWNER_ACTIONS) else (text, 0)
    text = walk_after_helper(text, HELPER_LEAVES)
    if text != old:
        with open(p, 'w', encoding='utf-8', newline='') as f:
            f.write(text)
    return n


def write_spells(out_dir, ids, prefix):
    """DSPIC<id>.SPL: the caster's small portrait becomes <prefix><id>L, or none for 000 (Actor::CopyPortrait)."""
    import rules
    for pid in sorted(ids):
        img = f'{prefix}{pid:03d}L' if pid else 'none'
        with open(os.path.join(out_dir, f'DSPIC{pid:03d}.SPL'), 'wb') as f:
            f.write(rules.spl([(FX_PORTRAIT, 0, 0, F.resref(img))]))
