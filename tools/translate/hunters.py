"""Neutral creatures an area script sends after the party (DS HUNT) keep at it (task neutral-hunters-drop-attack).

GemRB 0.9.5 can drop an Attack just short of weapon range: another actor on the last step makes the walker give up, and
the action ends (.okf/engine/gemrb-facts.md, "can GemRB drop an attack short of weapon range"). A hostile creature
attacks again by itself (DSCOMBAT); a neutral one stands there for good, unless its own idle handler attacks.

An area script's `ActionOverride("DS<oid>",Attack(Player1))` in a response that leaves the creature neutral sets the mark
HU<oid> of that area. The creature's own script repeats the attack while the mark is set, it is idle and it sees the party.
It goes for the nearest member, as a hostile creature does: a second Attack(Player1) is dropped at the same spot as long as
the others stand in the way.
The mark goes when the creature turns hostile (so one that is calmed later does not start again) or when its script opens
a dialog (the walk was to a talk). It is MYAREA: copies of the creature in other areas have no part in the hunt.

An order that Python gives (runtime.py: SetToken("DSOP",@n) and the text n) marks the creature itself instead, DS_SENT in
its LOCALS, since the call picks who is sent. Done for the texts of area scripts and for the renamed groups ([@],
renameloop.py), whoever calls those."""
import glob, os, re, sys
if __name__ == '__main__':
    sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from plain import dsrc
from translate import core as C

BLOCK = re.compile(r'^IF\b.*?^END\b', re.M | re.S)
SENT = re.compile(r'^( *)ActionOverride\("DS(\d+)(?:_\d+)?",Attack\(Player1\)\)', re.M)
SIDE = re.compile(r'ChangeEnemyAlly\("DS(\d+)(?:_\d+)?",(\d+)\)')
TALKS = re.compile(r'\b(?:StartDialog\w*|Dialogue)\(')
PYTHON = re.compile(r'SetToken\("DSOP",@(\d+)\)')
ORDERED = re.compile(r'^ActionOverride\((\[@\]|"DS(\d+)(?:_\w+)?"),Attack\(Player1\)\)$')
COPY = re.compile(r'\bo\([^,()]+,DS(\d+)')                 # a creature that `each`, `called`, ... choose from
SENT_MARK = '"DS_SENT","LOCALS"'
ENEMY = '255'
PAUSE = 2                                                 # seconds between two tries: nobody may be in reach
RESPONSE = '  RESPONSE #100\n'


def mark(oid):
    return f'HU{oid}'


def mark_area(text):
    """(an area's script text with the marks set, {oid of each creature it sends while neutral})."""
    sent = set()

    def block(m):
        b = m[0]
        side = dict(SIDE.findall(b))                      # the last one of the response counts
        first = {}
        for s in SENT.finditer(b):
            if side.get(s[2]) != ENEMY:
                first.setdefault(s[2], s)
        for oid, s in sorted(first.items(), key=lambda x: -x[1].start()):
            b = f'{b[:s.start()]}{s[1]}SetGlobal("{mark(oid)}","MYAREA",1)\n{b[s.start():]}'
        sent.update(map(int, first))
        return b
    return (BLOCK.sub(block, text), sent) if 'Attack(Player1)' in text else (text, sent)


def mark_call(text):
    """(the text of a Python call with DS_SENT set on each creature it sends while neutral, their ids)."""
    head, *acts = text.split('|')
    out, sent, k = [head], set(), 0
    while k < len(acts):                                  # one group of actions per #<id>
        end = next((j for j in range(k + 1, len(acts)) if acts[j].startswith('#')), len(acts))
        group = acts[k:end]
        for a in group:
            m = ORDERED.match(a)
            if m and f'ChangeEnemyAlly({m[1]},{ENEMY})' not in group:
                out.append(f'ActionOverride({m[1]},SetGlobal({SENT_MARK},1))')
                sent.update([int(m[2])] if m[2] else map(int, COPY.findall(head)))
            out.append(a)
        k = end
    return '|'.join(out), sent


def mark_calls(src, used):
    """mark_call for the texts `used` by area scripts and those of the renamed groups -> the ids of the creatures."""
    p = os.path.join(src, 'text', 'strings.tra')
    if not os.path.exists(p):
        return set()
    tra, sent, changed = dsrc.TraTable.read(p), set(), False
    for n, text in tra.text.items():
        if 'Attack(Player1)' in text and (n in used or 'ActionOverride([@],' in text):
            if SENT_MARK in text:                         # done already
                continue
            tra.text[n], oids = mark_call(text)
            sent |= oids
            changed |= bool(oids)
    if changed:
        tra.write(p)
    return sent


def repeat_blocks(oid):
    """(first, last) blocks of the creature's own script: the hunt ends when it is hostile; the hunt goes on."""
    order = C.order_var(oid)
    sent = f'  OR(2)\n    Global("{mark(oid)}","MYAREA",1)\n    Global({SENT_MARK},1)\n'
    return (f'// a hunt of object {oid} while neutral is over once it is hostile (translate.hunters)\n'
            f'IF\n{sent}  Allegiance(Myself,ENEMY)\nTHEN\n{RESPONSE}{over(oid)}    Continue()\nEND\n\n',
            f'\n// object {oid}, sent after the party while neutral: GemRB may have dropped its attack (translate.hunters)\n'
            f'IF\n{sent}  OR(2)\n    Global("{order}","GLOBAL",0)\n'
            f'    Global("{order}","GLOBAL",{C.ORDER_KIND["HUNT"]})\n'
            f'  ActionListEmpty()\n  !Allegiance(Myself,ENEMY)\n  See([PC])\n  !StateCheck([PC],2080)\n'
            f'  !GlobalTimerNotExpired("DS_HUNT","LOCALS")\nTHEN\n{RESPONSE}'
            f'    SetGlobalTimer("DS_HUNT","LOCALS",{PAUSE})\n    Attack([PC])\nEND\n')


def over(oid):
    """The actions that end the hunt."""
    return f'    SetGlobal("{mark(oid)}","MYAREA",0)\n    SetGlobal({SENT_MARK},0)\n'


def own_script(oid, text):
    """The creature's own script with repeat_blocks; a block that opens a dialog ends the hunt."""
    def block(m):
        cond, then, acts = m[0].partition('THEN\n')
        if not TALKS.search(acts):
            return m[0]
        return cond + then + acts.replace(RESPONSE, RESPONSE + over(oid))
    first, last = repeat_blocks(oid)
    return first + BLOCK.sub(block, text).rstrip('\n') + '\n' + last


def repeat_hunts(areas, src):
    """Stage A, once every script of `areas` (rooms and parts too) is written -> the ids of the creatures marked."""
    names = {a.name.upper() for a in areas}
    baf = os.path.join(src, 'baf')
    sent, used = set(), set()
    for p in sorted(glob.glob(os.path.join(baf, '*.baf'))):
        if os.path.basename(p)[:6].upper() not in names:
            continue
        with open(p, encoding='utf-8') as f:
            old = f.read()
        used.update(map(int, PYTHON.findall(old)))
        if '"HU' in old:
            continue                                      # done already (a rerun on the same sources)
        new, oids = mark_area(old)
        if oids:
            with open(p, 'w', encoding='utf-8', newline='\n') as f:
                f.write(new)
            sent.update(oids)
    sent |= mark_calls(src, used)
    done = []
    for oid in sorted(sent):
        p = os.path.join(baf, f'{C.obj_script_name(oid)}.baf')
        if not os.path.exists(p):
            print(f'  object {oid} has a HUNT but no script of its own (scenery): no hunt to repeat')
            continue
        with open(p, encoding='utf-8') as f:
            old = f.read()
        if f'"{mark(oid)}"' not in old:
            with open(p, 'w', encoding='utf-8', newline='\n') as f:
                f.write(own_script(oid, old))
        done.append(oid)
    return done


def _selftest():
    send = 'IF\n  True()\nTHEN\n  RESPONSE #100\n%s    ActionOverride("DS7",Attack(Player1))\n    ActionOverride("DS7_2",Attack(Player1))\n%sEND\n'
    got, sent = mark_area(send % ('', ''))
    assert sent == {7} and got.count('SetGlobal("HU7","MYAREA",1)\n    ActionOverride("DS7",') == 1 and got.count('HU7') == 1, got
    foe, calm = '    ChangeEnemyAlly("DS7",255)\n', '    ChangeEnemyAlly("DS7",128)\n'
    assert mark_area(send % (foe, '')) == (send % (foe, ''), set())
    assert not mark_area(send % ('', foe))[1] and mark_area(send % (foe, calm))[1] == {7}
    both, sent = mark_area(send % (foe, '') + '\n' + send % ('', ''))
    assert sent == {7} and both.index('HU7') > both.index('END'), both
    own = ('IF\n  Global("TL7","GLOBAL",1)\nTHEN\n  RESPONSE #100\n    ActionOverride(Player1,StartDialogOverride("S1","X"))\nEND\n\n'
           'IF\n  Global("TN7","GLOBAL",1)\nTHEN\n  RESPONSE #100\n    SetGlobal("TN7","GLOBAL",0)\nEND\n')
    out = own_script(7, own)
    assert out.count('SetGlobal("HU7","MYAREA",0)') == 2 and out.index('TN7') < out.index('DS_HUNT'), out
    copies = 'each(1,15,of(0),of(o(1,DS7),o(2,DS7_2),o(3,DS9_P1)),1,0,0,3)'
    hunt = 'ActionOverride([@],Attack(Player1))'
    got = mark_call(f'{copies}|{hunt}')
    assert got == (f'{copies}|ActionOverride([@],SetGlobal("DS_SENT","LOCALS",1))|{hunt}', {7, 9}), got
    foes = f'{copies}|ChangeEnemyAlly([@],255)|{hunt}'
    assert mark_call(foes) == (foes, set())
    cases = '0|#7|ChangeEnemyAlly("DS7",255)|ActionOverride("DS7",Attack(Player1))|#8|ActionOverride("DS8",Attack(Player1))'
    got, sent = mark_call(cases)
    assert sent == {8} and got.count('DS_SENT') == 1 and got.index('#8') < got.index('DS_SENT'), got
    print('hunters selftest ok')


if __name__ == '__main__':
    _selftest()
