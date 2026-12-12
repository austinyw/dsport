"""DS2's notes: the text an item shows on the paper sheet when it is used (task note-window-paper-frame).

DS2 registers a USE handler on a carried item with CREATE_USE_TRIGGER(addr, chunk, name(-oid)) (most in
MAS 99, the game's start). A handler that shows a note prints the string "BOOK" first, which switches the
text box to the full-width torn paper sheet (RESOURCE.GFF BMP 12001; capture 020 in
.okf/reference/ds2-captures.md), then the note as PRINT_STRING(98, "...") fragments and PRINT_NEWLINEs, and
ends the page with PRINT_STRING(115, gstr[2|3]) (wait for a key / close). Several pages follow each other as
BOOK ... gstr, BOOK ... gstr.

`notes(g)` reads those pages for every item that has such a handler; `write(out_dir, notes, itms, strref)`
writes override/dsnotes.2da (item resref -> strref of the whole text, pages separated by a blank line), which
gemrb/GUIScripts/darksun/DSNote.py reads: the item's info window gets a Read button that opens the note on
the paper sheet (DSNOTE, tools/dialogui.py). Only the literal text of a BOOK page is taken: a page built by
a CALL_LOCAL, a variable or a condition is skipped, and so are the handler's other effects (none of them is
translated: GemRB runs no script when an inventory item is used).
DS1 prints no BOOK page: it has no notes.

Run directly to list them: tools/notes.py [DS2 data dir]
"""
import os
import sys

TABLE = 'dsnotes.2da'
BOOK = 'BOOK'
TEXT_MODE = 98                     # PRINT_STRING(98, "..."): text; 115 prints a gstr control string


def _lit(e):
    """-> the string of a PRINT_STRING argument when it is a literal, else None."""
    from translate.core import unwrap
    e = unwrap(e)
    return e[1] if e[0] == 'str' else None


def _gstr(e):
    from translate.core import unwrap
    e = unwrap(e)
    return e[0] == 'var' and e[1] == 'gstr'


def pages(ins_list, addr):
    """-> the BOOK pages (list of str) of the handler at `addr` in a decoded chunk: from the first BOOK
    before the handler's first EXIT_GPL / END_FUNCTION, then each BOOK page right after it."""
    start = next((i for i, x in enumerate(ins_list) if x.addr >= addr), len(ins_list))
    out, cur = [], None
    for x in ins_list[start:]:
        n = x.name
        if n == 'PRINT_STRING' and _lit(x.args[1]) == BOOK:
            if cur is not None:              # BOOK inside a page: not a plain page
                return out
            cur = []
            continue
        if cur is not None:                  # inside a page: literal text and newlines only
            if n == 'PRINT_NEWLINE':
                cur.append('\n')
            elif n == 'PRINT_STRING' and _gstr(x.args[1]):
                text = '\n'.join(l.rstrip() for l in ''.join(cur).split('\n')).strip('\n')
                if text:
                    out.append(text)
                cur = None
            elif n == 'PRINT_STRING' and _lit(x.args[1]) is not None and x.args[0] in (TEXT_MODE, ('num', TEXT_MODE)):
                cur.append(_lit(x.args[1]))
            else:
                return out                   # a computed page: stop (pages so far stay)
            continue
        if n == 'PRINT_STRING' and _gstr(x.args[1]) or n == 'CLEAR_PIC':
            continue                         # between pages
        if out or n in ('EXIT_GPL', 'END_FUNCTION', 'LOCAL_RET') and x.addr > addr:
            return out                       # past the pages, or the handler ended without one
    return out


def notes(g):
    """-> {item oid: [page, ...]} for every item (oid >= 30000) with a USE handler that shows BOOK pages."""
    import gpl
    import gplir
    from translate.core import unwrap
    ft = gpl.field_types(g.gpldata)
    cache = {}

    def dec(tag, num):
        if (tag, num) not in cache:
            try:
                cache[tag, num] = gplir.decode(gpl.chunk(g.gpldata, tag, num), ft)
            except Exception:
                cache[tag, num] = []
        return cache[tag, num]
    regs = set()
    for tag in ('GPL ', 'MAS '):
        for num in sorted(g.gpldata.types.get(tag, {})):
            for ins in dec(tag, num):
                if ins.name == 'CREATE_USE_TRIGGER' and len(ins.args) >= 3:
                    a, c, o = (unwrap(v) for v in ins.args[:3])
                    if a[0] == 'num' and c[0] == 'num' and o[0] == 'name' and abs(o[1]) >= 30000:
                        regs.add((abs(o[1]), c[1], a[1]))
    out = {}
    for oid, chunk, addr in sorted(regs):
        p = pages(dec('GPL ', chunk), addr)
        if p and oid not in out:
            out[oid] = p
    return out


def write(out_dir, found, itms, strref):
    """Write TABLE: one row per converted item with a note. -> the number of rows."""
    rows = [(itms[oid], strref('\n\n'.join(p))) for oid, p in sorted(found.items()) if oid in itms]
    lines = ['2DA V1.0', '-1', ' ' * 10 + 'STRREF']
    lines += [f'{res:<10}{ref}' for res, ref in rows]
    with open(os.path.join(out_dir, TABLE), 'w', newline='\n') as f:
        f.write('\n'.join(lines) + '\n')
    return len(rows)


if __name__ == '__main__':
    sys.stdout.reconfigure(encoding='utf-8')
    from region import Game
    from paths import DS2_DATA
    for oid, p in notes(Game(sys.argv[1] if len(sys.argv) > 1 else DS2_DATA)).items():
        print(f'== {oid} ({len(p)} page{"s" * (len(p) > 1)})')
        print('\n--\n'.join(p))
