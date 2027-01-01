"""A creature whose dying script pass was lost gets it back (task kill-branch-lost-to-order).

A creature that dies runs its script once more, and the blocks with Die() in that pass are its kill reward, its last words
and what follows from its death (bafbuild.death_paths, dying_first; instances.alive_blocks). GemRB uses the pass up without
running the script when an ActionOverride reached the creature after the blow (Scriptable::ExecuteScript returns while the
order waits), and the attack handlers order every copy to attack as one is hit.

- A creature has a mark from birth (LOCALS DSLP = <oid>, an effect of its CRE; its script sets it too, for one from an
  older save or with another creature's CRE) and its script takes it off in the dying pass. So a corpse that still has the
  mark lost its pass. The script alone is not enough: one ordered to attack as it appears may have no pass while it lives.
- Each area where the creature can be looks for such a corpse (find_block). It names the corpse DSLOST, notes whose it was
  (DSLOST, MYAREA: the number of its name) and makes a stand-in where it lies.
- The stand-in D1K<oid>, invisible, runs DK<oid>.baf (stand_in): the blocks of the dying pass, in its own first pass
  (OnCreation() for Die()). `Myself` is the stand-in, so what they make or drop appears at the corpse. What they ask of
  the creature itself (its LOCALS, who hit it, its HP) they ask of the corpse. Then it gives the corpse its name back
  and goes.

A name reaches the newest creature that bears it: of several created ones with one name, only the newest is seen.
Runs last (build_game, build_ds2), on the final scripts of every area and room."""
import collections, glob, os, re

if __name__ == "__main__":
    import sys
    sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import readahead

MARK, LOST, CORPSE = 'DSLP', 'DSLOST', '"DSLOST"'
SET_LOCAL = 0xBB
HEAD = '// its dying pass, if GemRB drops it (translate/lostpass.py)'
BLOCK = re.compile(r'^IF\n((?:(?!END\n|THEN\n).*\n)*)THEN\n((?:(?!END\n).*\n)*)END\n', re.M)
RENAME = re.compile(r'SetScriptName\("DS(\d+)(?:_\d+)?","DS((\d+)(?:_\d+)?)"\)')
# submap_rooms.copy_cre encodes copy 2..26 as B..Z, including woken copies.
NAMED_CREATE = re.compile(r'CreateCreature\w*\("(D1C([B-Z])(\d{4}))",')
AREA_SCRIPT = re.compile(r'D[12](?:RG)?[0-9A-F]{2}')         # an area's, a room's, or a region's in one
STEP = re.compile(r'PA\w*$')                                 # a handler's resume point or its orders (bafbuild.units_baf)
SETS = re.compile(r'\s*SetGlobal\("(\w+)","(GLOBAL|LOCALS)",(\d+)\)')
TESTS = re.compile(r'  Global\("(\w+)","(GLOBAL|LOCALS)",(\d+)\)$')
# the fight, the end and the side of the dying creature: nothing for the stand-in
OWN_FIGHT = re.compile(r'(?:Attack\(|DestroySelf\(\)|NoAction\(\)|(?:Kill|ChangeEnemyAlly|ChangeSpecifics)\(Myself\b)')
OF_CORPSE = re.compile(r'\b(?:HPLT|HPGT|HP|HPPercent\w*|Allegiance|CheckStat\w*|General|Specifics|Race|Class|StateCheck)\(Myself\b')


def region(area):
    """D1RG0B, D1RG0B03 and the room D10B03 -> 'D10B'."""
    return area[:2] + (area[4:6] if area[2:4] == 'RG' else area[2:4])


def dying_blocks(text):
    """[(condition lines, action lines)] of a creature script's dying pass: the blocks that need Die(), and the steps
    of a handler that run in the same pass because a Continue() block before them moved its resume point on."""
    out, points = [], set()
    for m in BLOCK.finditer(text):
        cond, acts = m[1].splitlines(), m[2].splitlines()
        if '  Die()' not in cond:
            step = {t.groups() for t in map(TESTS.match, cond) if t} & points
            if not step or '  !Die()' in cond or any('ActionListEmpty()' in c or 'DSIDLE' in c for c in cond):
                continue
        if any(a.strip() == 'Continue()' for a in acts):
            points |= {s.groups() for s in map(SETS.match, acts) if s and STEP.match(s[1]) and s[3] != '0'}
        out.append((cond, acts))
    return out


def corpse_test(line, names):
    """A condition line of the dying pass as the stand-in asks it -> lines."""
    pad, t = re.match(r'( *)(.*)', line).groups()
    neg = t.startswith('!')
    if t.lstrip('!') == 'Die()':
        return [f'{pad}OnCreation()']
    state = re.fullmatch(r'!?StateCheck\(Myself,(\d+)\)', t)
    if state and int(state[1]) & 2048:                      # not yet dead in that pass
        rest = int(state[1]) & ~2048
        return [f'{pad}{"!" * neg}StateCheck({CORPSE},{rest})' if rest else f'{pad}{"True" if neg else "False"}()']
    own = re.fullmatch(r'!?Name\("DS(\w+)",Myself\)', t)
    if own:                                                 # its name is DSLOST now
        k = names.index(own[1]) + 1 if own[1] in names else 0
        return [f'{pad}{"!" * neg}Global("{LOST}","MYAREA",{k})'] if k else [f'{pad}{"True" if neg else "False"}()']
    t = OF_CORPSE.sub(lambda m: m[0].replace('Myself', CORPSE), t).replace('LastHitter(Myself)', f'LastHitter({CORPSE})')
    if '"LOCALS"' in t or 'AttackedBy(' in t:
        return [f'{pad}NextTriggerObject({CORPSE})', pad + t]
    return [pad + t]


def corpse_act(line):
    """An action line of the dying pass as the stand-in does it, or None."""
    pad, a = re.match(r'( *)(.*)', line).groups()
    if OWN_FIGHT.match(a) or re.match(r'ForceAIScript\("\w+",Myself', a):
        return None
    a = a.replace('LastHitter(Myself)', f'LastHitter({CORPSE})')
    a = re.sub(r'^((?:GetStat|ChangeStat\w*)\(.*)\bMyself\b', rf'\1{CORPSE}', a)
    if '"LOCALS"' in a and not a.startswith('ActionOverride('):
        a = re.sub(r'^([^/]*\))', rf'ActionOverride({CORPSE},\1)', a)
    return pad + a


def stand_in(oid, blocks, names):
    """The stand-in's script. DSRAN: a game loaded while it stands there creates it again."""
    out = [f'// D1K{oid:05d}: {HEAD[3:]} of a DS{oid}; {CORPSE[1:-1]} is the corpse\n']

    def block(cond, acts):
        out.append('\n'.join(['IF', *cond, 'THEN', '  RESPONSE #100', *acts, 'END', '']))
    drops = ['    DropInventory()'] * any('GiveItemCreate(' in a and ',Myself,' in a for _c, acts in blocks for a in acts)
    for k, n in enumerate(names, 1):
        block(['  Global("DSRAN","LOCALS",1)', '  ActionListEmpty()', f'  Global("{LOST}","MYAREA",{k})'],
              drops + [f'    SetScriptName({CORPSE},"DS{n}")', f'    SetGlobal("{LOST}","MYAREA",0)', '    DestroySelf()'])
    block(['  Global("DSRAN","LOCALS",1)', '  OnCreation()'], ['    NoAction()'])
    block(['  Global("DSRAN","LOCALS",0)'], ['    SetGlobal("DSRAN","LOCALS",1)', '    Continue()'])
    for cond, acts in blocks:
        cond = [x for c in cond for x in corpse_test(c, names)]
        if '  OnCreation()' not in cond:
            cond.append('  OnCreation()')
        acts = [a for a in map(corpse_act, (a for a in acts if not a.startswith('  RESPONSE'))) if a]
        block(cond, acts or ['    NoAction()'])
    return '\n'.join(out)


def mark_blocks(oid):
    """The mark of a living creature, off again in its dying pass. On top of its script; SetGlobal is instant."""
    # The guide runs DS144 in the specifics slot alongside his original script.
    # Let only DS144 maintain the mark or both scripts overwrite it on every pass.
    from translate import core
    guard = '  !Name("DS144",Myself)\n' if core.GAME == 'ds1' and oid in (51, 135) else ''
    return (f'{HEAD}\nIF\n  Die()\nTHEN\n  RESPONSE #100\n    SetGlobal("{MARK}","LOCALS",0)\n    Continue()\nEND\n\n'
            f'IF\n  !Die()\n{guard}  !Global("{MARK}","LOCALS",{oid})\nTHEN\n  RESPONSE #100\n'
            f'    SetGlobal("{MARK}","LOCALS",{oid})\n    Continue()\nEND\n\n')


def marked(cre, oid):
    """CRE bytes with the mark: opcode 187 sets a LOCALS variable, named in the resource field, as the creature loads."""
    from ie import formats as F
    e = bytearray(F.eff_v1(SET_LOCAL, oid))
    e[20:28] = MARK.encode().ljust(8, bytes(1))
    return F.add_effect(cre, bytes(e))


def find_block(oid, k, name):
    """An area's look for the corpse of `name`, the k-th name of creature oid."""
    return (f'IF\n  GlobalGT("SPRITE_IS_DEADDS{name}","GLOBAL",0)\n  Global("{LOST}","MYAREA",0)\n'
            f'  StateCheck("DS{name}",2048)\n  NextTriggerObject("DS{name}")\n  Global("{MARK}","LOCALS",{oid})\n'
            f'  ActionListEmpty()\nTHEN\n  RESPONSE #100\n    SetGlobal("{LOST}","MYAREA",{k})\n'
            f'    ActionOverride("DS{name}",SetGlobal("{MARK}","LOCALS",0))\n    SetScriptName("DS{name}",{CORPSE})\n'
            f'    CreateCreatureObjectOffset("D1K{oid:05d}",{CORPSE},[0.0])\nEND\n\n')


def defer_drops(text, recoverable):
    """Keep the 2976 death pending while the stand-in has the item's target named DSLOST."""
    def guard(block):
        tests, actions = block.groups()
        death = re.search(r'GlobalsGT\("SPRITE_IS_DEAD(DS\d+(?:_\d+)?)","DH', tests)
        if (death and death[1] in recoverable and 'Global("TU2976"' in tests
                and re.search(rf'CreateCreatureObjectOffset\("D1I\d+","{death[1]}",', actions)):
            return block[0].replace('\nTHEN\n', f'\n  Global("{LOST}","MYAREA",0)\nTHEN\n')
        return block[0]
    return BLOCK.sub(guard, text)


def write(areas, src, made=()):
    """Mark the creatures, write the stand-ins and let the areas (Area objects, rooms too) look for lost passes.
    `made`: the creatures that scripts and dialogs create or move in, {(area or None, oid)} (instances.expand_sources). Returns the counts as text."""
    from translate import bafbuild
    bdir, odir = os.path.join(src, 'baf'), os.path.join(src, 'bin', 'override')
    texts = {os.path.basename(p)[:-4]: t for p, t in readahead.texts(sorted(glob.glob(os.path.join(bdir, '*.baf'))), newline=None)}
    scripts = {int(n[2:]): dying_blocks(t) for n, t in texts.items() if re.fullmatch(r'DS\d+', n) and '\n  Die()\n' in t}
    scripts = {o: b for o, b in scripts.items() if b}
    in_area = {(a.script or a.name).upper(): a.name.upper() for a in areas}
    # oid -> regions where it is (None: any); oid -> {name of a copy: regions}
    homes = collections.defaultdict(set)
    names = collections.defaultdict(lambda: collections.defaultdict(set))
    for a in areas:
        for act in a.actors:
            if act['oid'] in scripts:
                homes[act['oid']].add(region(a.name.upper()))
                n = act.get('script_name') or f'DS{act["oid"]}'
                if re.fullmatch(r'DS\d+(_\d+)?', n):
                    names[act['oid']][n[2:]].add(region(a.name.upper()))
    for area, oid in made:
        homes[oid].add(area and region(area.upper()))
    # created_names already folded adjacent create/rename pairs into the CRE.
    copies = collections.defaultdict(set)
    for n, t in texts.items():
        where = region(n) if AREA_SCRIPT.match(n) else None
        for resref, letter, digits in NAMED_CREATE.findall(t):
            oid = int(digits)
            names[oid][f'{oid}_{ord(letter) - ord("A") + 1}'].add(where)
            copies[oid].add(resref)
        for m in RENAME.finditer(t):
            if '_' in m[2] or m[1] != m[3]:
                names[int(m[1])][m[2]].add(where)
    finds, count = collections.defaultdict(dict), 0
    for oid, blocks in sorted(scripts.items()):
        own = [f'{oid}'] + sorted(set(names[oid]) - {f'{oid}'}, key=lambda n: [int(x) for x in n.split('_')])
        p = os.path.join(bdir, f'DS{oid}.baf')
        if HEAD in texts[f'DS{oid}']:
            continue                                        # done already (a rerun on the same sources)
        with open(p, 'w', encoding='utf-8', newline='\n') as f:
            f.write(mark_blocks(oid) + texts[f'DS{oid}'])
        text = stand_in(oid, blocks, own)
        with open(os.path.join(bdir, f'DK{oid}.baf'), 'w', encoding='utf-8', newline='\n') as f:
            f.write(text)
        for resref in [f'D1C{oid:05d}', *sorted(copies[oid])]:
            cre = os.path.join(odir, resref + '.CRE')
            if not os.path.exists(cre):
                continue
            with open(cre, 'rb') as f:
                b = f.read()
            with open(cre, 'wb') as f:
                f.write(marked(b, oid))
        bafbuild.write_sensor_cre(odir, f'D1K{oid:05d}', 'DSSTANDIN', f'DK{oid}')
        for script, area in in_area.items():
            for k, n in enumerate(own, 1):
                if {None, region(area)} & (homes[oid] if k == 1 else names[oid][n]):
                    finds[script][f'DS{n}'] = find_block(oid, k, n)
    for script, blocks in finds.items():
        if script not in texts:
            continue
        with open(os.path.join(bdir, f'{script}.baf'), 'w', encoding='utf-8', newline='\n') as f:
            text = texts[script]
            if script.startswith('D2') and '"TU2976"' in text and 'CreateCreatureObjectOffset("D1I' in text:
                text = defer_drops(text, blocks)
            f.write(f'{HEAD}\n' + ''.join(blocks.values()) + text)
        count += len(blocks)
    return f'{len(scripts)} creatures whose dying pass is given back when GemRB drops it, looked for by {count} area blocks'


def selftest():
    text = ('IF\n  Die()\n  Global("DSAL5","LOCALS",1)\nTHEN\n  RESPONSE #100\n    SetGlobal("DSAL5","LOCALS",0)\n'
            '    IncrementGlobal("DSAL5","MYAREA",-1)\n    Continue()\nEND\n\n'
            'IF\n  Die()\n  InParty(LastHitter(Myself))\n  !StateCheck(Myself,2048)\n  !Name("DS7",Myself)\nTHEN\n  RESPONSE #100\n'
            '    SetGlobal("PA5_1","LOCALS",2)\n    ChangeEnemyAlly(Myself,255)\n    Continue()\nEND\n\n'
            'IF\n  Global("PA5_1","LOCALS",2)\nTHEN\n  RESPONSE #100\n    GiveItemCreate("DI1",Myself,0,0,0)\nEND\n\n'
            'IF\n  Global("PA5_1","LOCALS",3)\nTHEN\n  RESPONSE #100\n    Attack(Player1)\nEND\n')
    blocks = dying_blocks(text)
    assert len(blocks) == 3, blocks                         # step 2 runs in the same pass, step 3 does not
    out = stand_in(5, blocks, ['5', '5_2', '7'])
    for want in ('  OnCreation()\n  NextTriggerObject("DSLOST")\n  Global("DSAL5","LOCALS",1)\n',
                 '    ActionOverride("DSLOST",SetGlobal("DSAL5","LOCALS",0))\n', '  InParty(LastHitter("DSLOST"))\n  True()\n'
                 '  !Global("DSLOST","MYAREA",3)\n', '    DropInventory()\n    SetScriptName("DSLOST","DS5_2")\n'):
        assert want in out, (want, out)
    assert 'Die()' not in out and 'ChangeEnemyAlly' not in out, out
    assert region('D1RG0B03') == region('D10B03') == region('D1RG0B') == 'D10B'


if __name__ == '__main__':
    selftest()
    print('ok')
