"""Neutral creatures an area script sends after the party (DS HUNT) keep at it (task neutral-hunters-drop-attack).

GemRB 0.9.5 can drop an Attack just short of weapon range: another actor on the last step makes the walker give up, and
the action ends (.okf/engine/gemrb-facts.md, "can GemRB drop an attack short of weapon range"). A hostile creature
attacks again by itself (DSCOMBAT); a neutral one stands there for good, unless its own idle handler attacks.

An area script's `ActionOverride("DS<oid>",Attack(Player1))` in a response that leaves the creature neutral sets the mark
HU<oid> of that area. The creature's own script repeats the attack while the mark is set, it is idle and it sees the party.
It goes for the nearest member, as a hostile creature does: a second Attack(Player1) is dropped at the same spot as long as
the others stand in the way.
The mark goes when the creature turns hostile (so one that is calmed later does not start again) or when its script opens
a dialog (the walk was to a talk). It is MYAREA: copies of the creature in other areas have no part in the hunt."""
import collections, glob, os, re, sys
if __name__ == '__main__':
    sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from translate import core as C

BLOCK = re.compile(r'^IF\b.*?^END\b', re.M | re.S)
SENT = re.compile(r'^( *)ActionOverride\("DS(\d+)(?:_\d+)?",Attack\(Player1\)\)', re.M)
SIDE = re.compile(r'ChangeEnemyAlly\("DS(\d+)(?:_\d+)?",(\d+)\)')
TALKS = re.compile(r'\b(?:StartDialog\w*|Dialogue)\(')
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


def repeat_blocks(oid):
    """(first, last) blocks of the creature's own script: the hunt ends when it is hostile; the hunt goes on."""
    m, order = mark(oid), C.order_var(oid)
    return (f'// a hunt of object {oid} while neutral is over once it is hostile (translate.hunters)\n'
            f'IF\n  Global("{m}","MYAREA",1)\n  Allegiance(Myself,ENEMY)\nTHEN\n{RESPONSE}'
            f'    SetGlobal("{m}","MYAREA",0)\n    Continue()\nEND\n\n',
            f'\n// object {oid}, sent after the party while neutral: GemRB may have dropped its attack (translate.hunters)\n'
            f'IF\n  Global("{m}","MYAREA",1)\n  OR(2)\n    Global("{order}","GLOBAL",0)\n'
            f'    Global("{order}","GLOBAL",{C.ORDER_KIND["HUNT"]})\n'
            f'  ActionListEmpty()\n  !Allegiance(Myself,ENEMY)\n  See([PC])\n  !StateCheck([PC],2080)\n'
            f'  !GlobalTimerNotExpired("DS_HUNT","LOCALS")\nTHEN\n{RESPONSE}'
            f'    SetGlobalTimer("DS_HUNT","LOCALS",{PAUSE})\n    Attack([PC])\nEND\n')


def own_script(oid, text):
    """The creature's own script with repeat_blocks; a block that opens a dialog ends the hunt."""
    def block(m):
        cond, then, acts = m[0].partition('THEN\n')
        if not TALKS.search(acts):
            return m[0]
        return cond + then + acts.replace(RESPONSE, f'{RESPONSE}    SetGlobal("{mark(oid)}","MYAREA",0)\n')
    first, last = repeat_blocks(oid)
    return first + BLOCK.sub(block, text).rstrip('\n') + '\n' + last


def repeat_hunts(areas, src):
    """Stage A, once every script of `areas` (rooms and parts too) is written -> the ids of the creatures marked."""
    names = {a.name.upper() for a in areas}
    baf = os.path.join(src, 'baf')
    sent = collections.Counter()
    for p in sorted(glob.glob(os.path.join(baf, '*.baf'))):
        if os.path.basename(p)[:6].upper() not in names:
            continue
        with open(p, encoding='utf-8') as f:
            old = f.read()
        if '"HU' in old:
            continue                                      # done already (a rerun on the same sources)
        new, oids = mark_area(old)
        if oids:
            with open(p, 'w', encoding='utf-8', newline='\n') as f:
                f.write(new)
            sent.update(oids)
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
    print('hunters selftest ok')


if __name__ == '__main__':
    _selftest()
