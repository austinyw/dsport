"""DS2's notes: the text an item shows on the paper sheet when it is used (task note-window-paper-frame).

DS2 registers a USE handler on a carried item with CREATE_USE_TRIGGER(addr, chunk, name(-oid)) (most in
MAS 99, the game's start). A handler that shows a note prints the string "BOOK" first, which switches the
text box to the full-width torn paper sheet (RESOURCE.GFF BMP 12001; capture 020 in
.okf/reference/ds2-captures.md), then the note as PRINT_STRING(98, "...") fragments and PRINT_NEWLINEs, and
ends the page with PRINT_STRING(115, gstr[2|3]) (wait for a key / close). Several pages follow each other as
BOOK ... gstr, BOOK ... gstr.

`notes(gpldata)` reads the pages of every item whose handler does nothing but show them: `pages` follows the
handler from its address to its end, through CALL_LOCAL, the "too busy" combat test (gname[0] != 0, taken as
false) and a COMPARE of the used item (gname[7].0; GPL 6 is one handler for the three dragon books). A
handler that does anything else (sets a quest variable, prints the user's name, opens a menu, does damage) is
no note: bafbuild translates it and the item's info window offers Use (task ds2-item-use-handlers).
`write(out_dir, notes, itms, strref)` writes override/dsnotes.2da (item resref -> strref of the whole text,
pages separated by a blank line), which gemrb/GUIScripts/darksun/DSNote.py reads: the item's info window gets
a Read button that opens the note on the paper sheet (DSNOTE, tools/dialogui.py).
DS1 prints no BOOK page: it has no notes.

Run directly to list them: tools/notes.py [DS2 data dir]
"""
import os
import sys

TABLE = 'dsnotes.2da'
BOOK = 'BOOK'
CONTROLS = ('END', 'CLOSE')        # gstr[2] / gstr[3] printed as literals (GPL 6)
IN_COMBAT = ('bin', (('var', 'gname', 0), '!=', ('num', 0)))
USED_ITEM = ('field', ('special', 0x27), (0,))       # gname[7]'s object id: the item
MAX_STEPS = 2000


def _lit(e):
    """-> the string of a PRINT_STRING argument when it is a literal, else None."""
    from translate.core import unwrap
    e = unwrap(e)
    return e[1] if e[0] == 'str' else None


def _gstr(e):
    from translate.core import unwrap
    e = unwrap(e)
    return e[0] == 'var' and e[1] == 'gstr' and e[2] in (2, 3)


def pages(ins_list, addr, oid):
    """-> the pages (list of str) that the USE handler of item `oid` at `addr` in a decoded chunk shows, or []
    when it shows no BOOK page or does anything besides showing literal text."""
    from translate.core import unwrap
    at = {x.addr: i for i, x in enumerate(ins_list)}
    out, cur, book, stack = [], [], False, []
    cond = None                              # the value of the last ACCUM

    def end_page():
        text = '\n'.join(l.rstrip() for l in ''.join(cur).split('\n')).strip('\n')
        cur.clear()
        if text:
            out.append(text)

    def past_else(target):                   # a false IF jumps to its ELSE, whose body then runs
        i = at.get(target)
        return i + 1 if i is not None and ins_list[i].name == 'ELSE' else i
    i = at.get(addr)
    for _ in range(MAX_STEPS):
        if i is None or i >= len(ins_list):
            return []
        x = ins_list[i]
        n, i = x.name, i + 1
        if n == 'PRINT_STRING':
            t = _lit(x.args[1])
            if _gstr(x.args[1]) or t in CONTROLS:
                end_page()
            elif t == BOOK:
                end_page()
                book = True
            elif t is not None:
                cur.append(t)
            else:
                return []
        elif n == 'PRINT_NEWLINE':
            cur.append('\n')
        elif n in ('CLEAR_PIC', 'ENDIF', 'CMPEND'):
            pass
        elif n == 'ACCUM' and unwrap(x.args[0]) == IN_COMBAT:
            cond = False
        elif n == 'IF' and cond is False:
            i, cond = past_else(x.args[0][1]), None
        elif n == 'ELSE':
            i = at.get(x.args[0][1])
        elif n == 'COMPARE' and unwrap(x.args[0]) == USED_ITEM:
            pass                             # the only COMPARE followed: every IFCOMPARE below tests the item
        elif n == 'IFCOMPARE' and unwrap(x.args[0])[0] == 'name':
            if abs(unwrap(x.args[0])[1]) != oid:
                i = at.get(x.args[1][1])
        elif n == 'CALL_LOCAL':
            stack.append(i)
            i = at.get(x.args[0][1])
        elif n in ('LOCAL_RET', 'END_FUNCTION') and stack:
            i = stack.pop()
        elif n in ('EXIT_GPL', 'END_FUNCTION', 'LOCAL_RET'):
            end_page()
            return out if book else []
        else:
            return []
    return []


def notes(gpldata):
    """-> {item oid: [page, ...]} for every item (oid >= 30000) whose USE handler only shows a note."""
    import gpl
    import gplir
    from translate.core import unwrap
    ft = gpl.field_types(gpldata)
    cache = {}

    def dec(tag, num):
        if (tag, num) not in cache:
            try:
                cache[tag, num] = gplir.decode(gpl.chunk(gpldata, tag, num), ft)
            except Exception:
                cache[tag, num] = []
        return cache[tag, num]
    regs = set()
    for tag in ('GPL ', 'MAS '):
        for num in sorted(gpldata.types.get(tag, {})):
            for ins in dec(tag, num):
                if ins.name == 'CREATE_USE_TRIGGER' and len(ins.args) >= 3:
                    a, c, o = (unwrap(v) for v in ins.args[:3])
                    if a[0] == 'num' and c[0] == 'num' and o[0] == 'name' and abs(o[1]) >= 30000:
                        regs.add((abs(o[1]), c[1], a[1]))
    out = {}
    for oid, chunk, addr in sorted(regs):
        p = pages(dec('GPL ', chunk), addr, oid)
        if p and oid not in out:
            out[oid] = p
    return out


def write(out_dir, found, itms, strref):
    """Write TABLE: one row per converted item with a note. -> the number of rows."""
    rows = [(itms[oid], strref('\n\n'.join(p))) for oid, p in sorted(found.items()) if oid in itms]
    lines = ['2DA V1.0', '-1', ' ' * 10 + 'STRREF']
    lines += [f'{res:<10}{ref}' for res, ref in rows]
    with open(os.path.join(out_dir, TABLE), 'w', encoding='utf-8', newline='\n') as f:
        f.write('\n'.join(lines) + '\n')
    return len(rows)


if __name__ == '__main__':
    sys.stdout.reconfigure(encoding='utf-8')
    from region import Game
    from paths import DS2_DATA
    for oid, p in notes(Game(sys.argv[1] if len(sys.argv) > 1 else DS2_DATA).gpldata).items():
        print(f'== {oid} ({len(p)} page{"s" * (len(p) > 1)})')
        print('\n--\n'.join(p))
