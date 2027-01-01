"""Neutral creatures sent after the party (DS HUNT) keep at it (task neutral-hunters-drop-attack).

GemRB 0.9.5 can drop an Attack just short of weapon range: another actor on the last step makes the walker give up, and
the action ends (.okf/engine/gemrb-facts.md, "can GemRB drop an attack short of weapon range"). A hostile creature
attacks again by itself (DSCOMBAT); a neutral one stands there for good, unless its own idle handler attacks.

An `ActionOverride("DS<oid>",Attack(Player1))` in a response that leaves the creature neutral sets the mark
HU<oid> of that area. The creature's own script repeats the attack while the mark is set, it is idle and it sees the party.
It goes for the nearest member, as a hostile creature does: a second Attack(Player1) is dropped at the same spot as long as
the others stand in the way.
The mark goes when the creature turns hostile (so one that is calmed later does not start again) or when its script opens
a dialog (the walk was to a talk). It is MYAREA: copies of the creature in other areas have no part in the hunt.

Two other scripts would keep that block from its turn, since both order Attack(Player1) again and again:
- the creature's own idle handler (TN<oid>, ActionListEmpty()): a copy in front of it goes for the nearest member in sight
  while the creature is neutral, marked or not. The handler itself still brings a creature that sees nobody: GemRB finds
  [PC] only in sight.
- an area's idle handler that holds on every pass (its ActionOverride clears the creature's queue each time): it gives the
  order only while the mark is not set, and the creature's script also walks to a Player1 out of its sight.

An order that Python gives (runtime.py: SetToken("DSOP",@n) and the text n) marks the creature itself instead, DS_SENT in
its LOCALS, since the call picks who is sent."""
import glob, os, re, sys
if __name__ == '__main__':
    sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from plain import dsrc
import dscombat
from translate import core as C

BLOCK = re.compile(r'^IF\b.*?^END\b', re.M | re.S)
DIALOG_ACTIONS = re.compile(r'\bDO ~[^~]*~')
SENT = re.compile(r'^( *)ActionOverride\("DS(\d+)(?:_\d+)?",Attack\(Player1\)\)', re.M)
SIDE = re.compile(r'ChangeEnemyAlly\("DS(\d+)(?:_\d+)?",(\d+)\)')
TALKS = re.compile(r'\b(?:StartDialog\w*|Dialogue)\(')
PYTHON = re.compile(r'SetToken\("DSOP",@(\d+)\)')
ORDERED = re.compile(r'^ActionOverride\((\[@\]|"DS(\d+)(?:_\w+)?"),Attack\(Player1\)\)$')
LOOP = re.compile(r'^  Global\("TN(\d+)","GLOBAL",\d+\)', re.M)
IDLE = re.compile(r'^  (?:ActionListEmpty\(\)|Global\("DSIDLE","LOCALS",1\))$', re.M)
OWN_HUNT = '    Attack(Player1)\n'
SEEN = '  !Allegiance(Myself,ENEMY)\n  See([PC])\n  !StateCheck([PC],2080)\n'
COPY = re.compile(r'\bo\([^,()]+,DS(\d+)')                 # a creature that `each`, `called`, ... choose from
SENT_MARK = '"DS_SENT","LOCALS"'
ENEMY = '255'
PAUSE = 2                                                 # seconds between two tries: nobody may be in reach
RESPONSE = '  RESPONSE #100\n'


def mark(oid):
    return f'HU{oid}'


def is_loop(block):
    """Does an idle handler of the area run this block on every pass (it does not write its own TN variable)?"""
    cond, _, acts = block.partition('THEN\n')
    m = LOOP.search(cond)
    return bool(m) and f'Global("TN{m[1]}",' not in acts


def once(block, oids):
    """A loop block as two: the whole of it while a mark of `oids` is not set, and without their orders when all are. Nor
    does the second arm a trigger of theirs again (T?<oid>): its handler would win every pass of the creature's script
    over the hunt (the worshippers of D1RG28, TL63)."""
    cond, then, acts = block.partition('THEN\n')
    any_of = f'  OR({len(oids)})\n' if len(oids) > 1 else ''
    unset = any_of + ''.join(f'  {"  " if any_of else ""}Global("{mark(o)}","MYAREA",0)\n' for o in oids)
    are_set = ''.join(f'  Global("{mark(o)}","MYAREA",1)\n' for o in oids)
    theirs = re.compile(rf'^ *SetGlobal\("(?:T[A-Z]|HU)(?:{"|".join(oids)})",')
    rest = ''.join(ln for ln in acts.splitlines(True)
                   if not ((m := SENT.match(ln)) and m[2] in oids) and not theirs.match(ln))
    return f'{cond}{unset}{then}{acts}\n\n{cond}{are_set}{then}{rest}'


def mark_area(text, scripted, loops=None, *, owner=None, dialog=False):
    """Mark each response independently. MYAREA belongs to the sender (in a dialog, the speaker).
    Only an area idle loop needs splitting: a creature runs its own idle handler when its queue empties."""
    sent = set()

    def block(m):
        b = m[0]
        actions = b.replace('ChangeEnemyAlly(Myself,', f'ChangeEnemyAlly("DS{owner}",') if owner else b
        side = dict(SIDE.findall(actions))                # the last one of the response counts
        first = {}
        for s in SENT.finditer(b):
            if side.get(s[2]) != ENEMY:
                first.setdefault(s[2], s)
        for oid, s in sorted(first.items(), key=lambda x: -x[1].start()):
            b = f'{b[:s.start()]}{s[1]}SetGlobal("{mark(oid)}","MYAREA",1)\n{b[s.start():]}'
        sent.update(map(int, first))
        again = [o for o in first if scripted(int(o))]
        if again and not (owner or dialog) and is_loop(b):
            b = once(b, again)
            if loops is not None:
                loops.update(map(int, again))
        return b
    pattern = DIALOG_ACTIONS if dialog else BLOCK
    return (pattern.sub(block, text), sent) if 'Attack(Player1)' in text else (text, sent)


def ward_orders(text, monsters):
    """The sender can see Player1 even when the ordered undead cannot.

    Keep the response (including HU for a later visible target) on both paths.
    Use complementary tests since shared action atoms end with Continue().
    """
    from actors import UNDEAD_RACE
    ward = dscombat.warded('Player1')

    def block(match):
        original = match[0]
        cond, then, acts = original.partition('THEN\n')
        if ward in cond:
            return original
        kept = ''.join(line for line in acts.splitlines(True)
                       if not ((order := SENT.match(line))
                               and monsters.get(int(order[2]), {}).get('race') == UNDEAD_RACE))
        if kept == acts:
            return original
        return (f'{cond}  {ward}\n{then}{kept}\n\n'
                f'{cond}  !{ward}\n{then}{acts}')

    return BLOCK.sub(block, text) if '",Attack(Player1))' in text else text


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
    """mark_call for the texts used by scripts and dialogs, including renamed groups."""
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


def repeat_blocks(oid, loop=False):
    """(first, last) blocks of the creature's own script: the hunt ends when it is hostile; the hunt goes on. `loop`: an
    area's idle handler sends it, so it also comes from out of sight."""
    order = C.order_var(oid)
    sent = f'  OR(2)\n    Global("{mark(oid)}","MYAREA",1)\n    Global({SENT_MARK},1)\n'
    idle = (f'IF\n{sent}  OR(2)\n    Global("{order}","GLOBAL",0)\n'
            f'    Global("{order}","GLOBAL",{C.ORDER_KIND["HUNT"]})\n  ActionListEmpty()\n')
    then = (f'  !GlobalTimerNotExpired("DS_HUNT","LOCALS")\nTHEN\n{RESPONSE}'
            f'    SetGlobalTimer("DS_HUNT","LOCALS",{PAUSE})\n')
    far = f'\n{idle}  !Allegiance(Myself,ENEMY)\n  !See([PC])\n  !StateCheck(Player1,2080)\n{then}{OWN_HUNT}END\n'
    return (f'// a hunt of object {oid} while neutral is over once it is hostile (translate.hunters)\n'
            f'IF\n{sent}  Allegiance(Myself,ENEMY)\nTHEN\n{RESPONSE}{over(oid)}    Continue()\nEND\n\n',
            f'\n// object {oid}, sent after the party while neutral: GemRB may have dropped its attack (translate.hunters)\n'
            f'{idle}{SEEN}{then}    Attack([PC])\nEND\n{far if loop else ""}')


def over(oid):
    """The actions that end the hunt."""
    return f'    SetGlobal("{mark(oid)}","MYAREA",0)\n    SetGlobal({SENT_MARK},0)\n'


def own_script(oid, text, loop=False, *, sent=True, undead=False):
    """The creature's own script with repeat_blocks; a block that opens a dialog ends the hunt; its idle handler goes for
    the nearest member in sight."""
    def block(m):
        cond, then, acts = m[0].partition('THEN\n')
        # Both the no-orders fallback and bafbuild.own_hunt_block name Player1.
        # Guard only that attack. The neutral See([PC]) copy can still find
        # another, unwarded PC. Leave one-shot story responses intact.
        named = m[0]
        idle = f'  Global("TN{oid}","GLOBAL",' in cond and IDLE.search(cond)
        standing = f'  Global("{C.order_var(oid)}","GLOBAL",{C.ORDER_KIND["HUNT"]})\n' in cond
        if undead and OWN_HUNT in acts and (idle or standing) and not TALKS.search(acts):
            named = cond + '  !' + dscombat.warded('Player1') + '\n' + then + acts
        if (idle and OWN_HUNT in acts
                and f'ChangeEnemyAlly(Myself,{ENEMY})' not in acts and not TALKS.search(acts)):
            return f'{cond}{SEEN}{then}{acts.replace(OWN_HUNT, "    Attack([PC])" + chr(10))}\n\n{named}'
        if not sent or not TALKS.search(acts):
            return named
        return cond + then + acts.replace(RESPONSE, RESPONSE + over(oid))
    if not sent:
        return BLOCK.sub(block, text)
    first, last = repeat_blocks(oid, loop)
    return first + BLOCK.sub(block, text).rstrip('\n') + '\n' + last


def repeat_hunts(areas, src, monsters):
    """Stage A, once every script of `areas` (rooms and parts too) is written -> the ids of the creatures marked."""
    from actors import UNDEAD_RACE
    names = {a.name.upper() for a in areas}
    baf = os.path.join(src, 'baf')
    sent, used, loops = set(), set(), set()

    def script(oid):
        return os.path.join(baf, f'{C.obj_script_name(oid)}.baf')
    idle, undead = set(), set()
    for p in sorted(glob.glob(os.path.join(baf, '*.baf')) + glob.glob(os.path.join(src, 'dlg', '*.d'))):
        name = os.path.basename(p)
        dialog = p.endswith('.d')
        actor = re.fullmatch(r'DS(\d+)\.baf', name)
        if not (dialog or actor or name[:6].upper() in names):
            continue
        with open(p, encoding='utf-8') as f:
            old = f.read()
        used.update(map(int, PYTHON.findall(old)))
        if '"HU' in old:
            continue                                      # done already (a rerun on the same sources)
        owner = int(actor[1]) if actor else None
        if actor and OWN_HUNT in old and SEEN not in old:
            if f'Global("TN{owner}",' in old:
                idle.add(owner)
            if monsters.get(owner, {}).get('race') == UNDEAD_RACE:
                undead.add(owner)
        new, oids = mark_area(old, lambda oid: os.path.exists(script(oid)), loops, owner=owner, dialog=dialog)
        if not dialog:
            new = ward_orders(new, monsters)
        if new != old:
            with open(p, 'w', encoding='utf-8', newline='\n') as f:
                f.write(new)
            sent.update(oids)
    sent |= mark_calls(src, used)
    done = []
    for oid in sorted(sent | idle | undead):
        p = script(oid)
        if not os.path.exists(p):
            print(f'  object {oid} has a HUNT but no script of its own (scenery): no hunt to repeat')
            continue
        with open(p, encoding='utf-8') as f:
            old = f.read()
        if '"DS_HUNT"' not in old:
            new = own_script(oid, old, oid in loops, sent=oid in sent, undead=oid in undead)
            if new == old:
                continue
            with open(p, 'w', encoding='utf-8', newline='\n') as f:
                f.write(new)
        done.append(oid)
    return done


def _selftest():
    send = 'IF\n  True()\nTHEN\n  RESPONSE #100\n%s    ActionOverride("DS7",Attack(Player1))\n    ActionOverride("DS7_2",Attack(Player1))\n%sEND\n'
    got, sent = mark_area(send % ('', ''), bool)
    assert sent == {7} and got.count('SetGlobal("HU7","MYAREA",1)\n    ActionOverride("DS7",') == 1 and got.count('HU7') == 1, got
    foe, calm = '    ChangeEnemyAlly("DS7",255)\n', '    ChangeEnemyAlly("DS7",128)\n'
    assert mark_area(send % (foe, ''), bool) == (send % (foe, ''), set())
    assert not mark_area(send % ('', foe), bool)[1] and mark_area(send % (foe, calm), bool)[1] == {7}
    assert not mark_area(send % (foe.replace('"DS7"', 'Myself'), ''), bool, owner=7)[1]
    choice = '  IF ~~ THEN DO ~\n%s      ActionOverride("DS7",Attack(Player1))\n    ~ EXIT\n'
    got, sent = mark_area(choice % foe + choice % '', bool, dialog=True)
    assert sent == {7} and got.count('HU7') == 1 and got.index('HU7') > got.index('EXIT'), got
    both, sent = mark_area(send % (foe, '') + '\n' + send % ('', ''), bool)
    assert sent == {7} and both.index('HU7') > both.index('END'), both
    own = ('IF\n  Global("TL7","GLOBAL",1)\nTHEN\n  RESPONSE #100\n    ActionOverride(Player1,StartDialogOverride("S1","X"))\nEND\n\n'
           'IF\n  Global("TN7","GLOBAL",1)\nTHEN\n  RESPONSE #100\n    SetGlobal("TN7","GLOBAL",0)\nEND\n')
    out = own_script(7, own)
    assert out.count('SetGlobal("HU7","MYAREA",0)') == 2 and out.index('TN7') < out.index('DS_HUNT'), out
    assert 'Attack([PC])' not in out[:out.index('DS_HUNT')] and '!See([PC])' not in out, out
    idle = ('IF\n  Global("TN7","GLOBAL",1)\n  ActionListEmpty()\n  !StateCheck(Player1,2080)\nTHEN\n  RESPONSE #100\n'
            '    SetGlobal("OR7","GLOBAL",18)\n%s    Attack(Player1)\nEND\n')
    out = own_script(7, idle % '', True)
    alone = own_script(7, idle % '', sent=False)
    assert alone.count('Attack([PC])') == 1 and alone.endswith(idle % '') and 'HU7' not in alone
    assert out.count('Attack([PC])') == 2 and out.index('Attack([PC])') < out.index('Attack(Player1)'), out
    assert out.count('Attack(Player1)') == 2 and out.count('  !See([PC])') == 1, out
    assert own_script(7, idle % '    ChangeEnemyAlly(Myself,255)\n').count('Attack([PC])') == 1
    loop = ('IF\n  Global("TN9","GLOBAL",1)\nTHEN\n  RESPONSE #100\n    SetGlobal("TL7","GLOBAL",4)\n    SetGlobal("TL8","GLOBAL",4)\n'
            '    ActionOverride("DS7",Attack(Player1))\n%sEND\n')
    loops = set()
    got, sent = mark_area(loop % '', bool, loops)
    assert loops == sent == {7} and got.count('IF\n') == 2 and got.count('Attack(Player1)') == 1, got
    assert got.count('"TL7"') == 1 and got.count('"TL8"') == 2 and got.index('"HU7","MYAREA",0') < got.index('Attack') < got.index('  Global("HU7","MYAREA",1'), got
    assert mark_area(loop % '', lambda oid: False)[0].count('IF\n') == 1
    assert mark_area(loop % '    SetGlobal("TN9","GLOBAL",0)\n', bool)[0].count('IF\n') == 1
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
