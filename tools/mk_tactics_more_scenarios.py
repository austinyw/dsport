"""Writes tests/scenarios/difficulty_tactics_more.json and ds2_difficulty_tactics_more.json (task
difficulty-smarter-enemies-more-build). Run from the worktree root: python tools/mk_tactics_more_scenarios.py ds1 ds2."""
import json, os, sys
ONLY = [t for t in os.environ.get('ONLY', '').split(',') if t]   # debug: only these phases, written to build/

HELPERS = r'''import GemRB, DSHarness
COUNTERS = ('DSTINT', 'DSTSHT', 'DSTHRD', 'DSTHLP', 'DSTARC', 'DSTGRD', 'DSTWST', 'DSTSPR', 'DSTATK')
def _names():
    out, miss, gid = {}, 0, 10000
    while miss < 400:
        gid += 1
        try:
            out[gid] = GemRB.GetPlayerName(gid, 2).lower()
            miss = 0
        except RuntimeError:
            miss += 1
    return out
PARTY = {GemRB.GetPlayerName(pc, 2).lower() for pc in range(1, GemRB.GetPartySize() + 1)}
def _clear():
    # a queued DestroySelf waits for a cast in progress; the area's ActionOverride clears the caster's actions first
    left = {n for n in _names().values() if n not in PARTY}
    for n in left:
        GemRB.ExecuteString('ActionOverride("%s",DestroySelf())' % n)
    for gid, n in _names().items():
        if n not in PARTY:
            GemRB.ExecuteString('DestroySelf()', gid)
def _phase(level):
    _clear()
    GemRB.SetVar('Difficulty Level', level)
    for pc in range(1, GemRB.GetPartySize() + 1):
        for st, v in ((83, 1), (1, 999), (0, 999), (58, 0)):
            GemRB.SetPlayerStat(pc, st, v)
    for v in COUNTERS:
        GemRB.SetGlobal(v, 'GLOBAL', 0)
def _mk(*made):
    DSHarness._before = set(_names())
    DSHarness._made = made
    for cre, off in made:
        GemRB.ExecuteString('CreateCreatureObjectOffset("%s",Player1,[%s])' % (cre, off), 1)
def _new():
    names = _names()
    new = sorted(g for g in names if g not in DSHarness._before)
    assert len(new) == len(DSHarness._made), (DSHarness._made, new)
    for gid in new:
        for st, v in ((83, 1), (1, 999), (0, 999)):
            GemRB.SetPlayerStat(gid, st, v)
        GemRB.ExecuteString('ChangeEnemyAlly(Myself,ENEMY)', gid)
    print('DSHARNESS made', [(g, names[g]) for g in new])
    DSHarness._G = new
    return new
def _show(tag):
    n = {v: GemRB.GetGameVar(v) for v in COUNTERS}
    print('DSHARNESS equipped', [(g, GemRB.GetEquippedQuickSlot(g), GemRB.GetEquippedAmmunition(g)) for g in DSHarness._G])
    print('DSHARNESS', tag, 'slider', GemRB.GetVar('Difficulty Level'), n)
    return n
DSHarness._phase, DSHarness._mk, DSHarness._new, DSHarness._show = _phase, _mk, _new, _show
_clear()
print('DSHARNESS party', sorted(PARTY))'''


def py(code, label=None, time=None):
    s = {'py': 'import GemRB, DSHarness\n' + code}
    if label:
        s['label'] = label
    if time:
        s['time'] = time
    return s


def pair(tag, level, made, post, counter, wait, label, extra=''):
    """Balanced (slider 2) then `level`: create `made` [(cre, offset)], then run `post` with G = their global ids
    in creation order; the counter is 0 at Balanced and above 0 at `level`."""
    if ONLY and tag not in ONLY:
        return []
    lv = {3: 'Hard', 4: 'Hideous'}[level]
    mk = 'DSHarness._mk(%s)' % ', '.join(f"('{c}', '{o}')" for c, o in made)
    after = f"G = DSHarness._new()\n{post}"
    return [py("DSHarness._phase(2)", time=500), py(mk, time=500), py(after, time=wait),
            py(f"n = DSHarness._show('balanced {tag}')\nassert n['{counter}'] == 0, n",
               f'Balanced: {tag}: {counter} stays 0'),
            py(f"DSHarness._phase({level})", time=500), py(mk, time=500), py(after, time=300),
            {'until': f'GlobalGT("{counter}","GLOBAL",0)', 'timeout': wait + 4000},
            py(f"n = DSHarness._show('{lv.lower()} {tag}')\nassert n['{counter}'] > 0, n{extra}", label)]


def scenario(game):
    ds2 = game == 'ds2'
    melee, caster = ('D1C00136', 'D1C00208') if ds2 else ('D1C00035', 'D1C00014')
    holder = 'D1C00208' if ds2 else 'D1C00017'   # DS1 D1C00017 memorises Hold Person (DSSP087) and one other spell
    missile = 'DSSP064'     # a level-5 spell: casting speed 5, the longest casting stance
    bow, arrows = ('DI00700', 'DI00701') if ds2 else ('DI01017', 'DI01010')   # DS1: darts (thrown; DS1 arrows convert with no ability)
    steps = [{'wait': 1000}, py(HELPERS[len('import GemRB, DSHarness\n'):], 'helpers; every other creature removed',
                                1500)]
    archer = (f"import sys\nW, Q = GemRB.GetSlots(G[0], 256, 0), GemRB.GetSlots(G[0], 512, 0)\nprint('DSHARNESS archer slots', W, Q)\nfor res, slot in (('{arrows}', Q[0]), ('DI01015', 10)):\n"
              "    print('DSHARNESS archer make', res, slot); sys.stdout.flush()\n"
              "    GemRB.CreateItem(G[0], res, slot, 20)\n"
              "print('DSHARNESS archer equip'); sys.stdout.flush()\nGemRB.ExecuteString('EquipRanged()', G[0])\n"
              "print('DSHARNESS archer done', GemRB.GetEquippedQuickSlot(G[0]), GemRB.GetEquippedAmmunition(G[0]))")
    steps += pair('interrupt', 3, [(melee, '40.0')], "for pc in range(1, GemRB.GetPartySize() + 1):\n"
                  f"    GemRB.ExecuteString('SpellNoDecRES(\"{missile}\",NearestEnemyOf(Myself))', pc)",
                  'DSTINT', 8000, 'Hard: the monster attacks a casting PC (tactic 7)')
    steps += pair('shout', 3, [(melee, '40.0'), (melee, '400.0')], 'GemRB.SetPlayerStat(G[0], 147, 0)  # G[0]: the last made (400 px)',
                  'DSTHRD', 6000, 'Hard: the first monster shouts, the far one hears it and comes (tactic 8)',
                  "\nassert n['DSTSHT'] > 0, n")
    steps += pair('helpless', 4, [(melee, '40.0')], 'GemRB.SetPlayerStat(2, 58, 1)',
                  'DSTHLP', 6000, 'Hideous: the monster attacks the held Player2 (tactic 10)')
    steps += pair('archer', 3, [(melee, '40.0')], archer, 'DSTARC', 6000,
                  'Hard: the archer steps back from the enemy next to it (tactic 11)')
    steps += pair('spread', 4, [(melee, '60.0'), (melee, '60.40'), (melee, '170.0')], '',
                  'DSTSPR', 6000, 'Hideous: the third monster goes for the second nearest PC (tactic 14)')
    steps += pair('guard', 4, [(holder, '40.0'), (melee, '140.0')], '',
                  'DSTGRD', 15000, 'Hideous: the melee monster attacks the PC next to its casting ally (tactic 12)')
    # guard and wasted last: their caster's Hold leaves PCs held (tactic 10 would then fire in later phases)
    steps += pair('wasted', 3, [(holder, '40.0')], "for pc in range(1, GemRB.GetPartySize() + 1):\n    GemRB.SetPlayerStat(pc, 58, 1)", 'DSTWST', 8000,
                  'Hard: Hold is not rolled at the held nearest PC (tactic 13)')
    out = {'name': ('ds2_' if ds2 else '') + 'difficulty_tactics_more',
           'about': ABOUT[game]}
    if ds2:
        out['game'] = 'ds2'
    else:
        out['start'] = {'area': 'D1RG1E', 'pos': [1704, 408], 'pre_globals': {'DS_AREA': 1030, 'PA2639_1': 1}}
    out['timeout'] = 300
    out['steps'] = steps
    return out


ABOUT = {
    'ds1': ("Hard and Hideous enemy tactics 7-14 (task difficulty-smarter-enemies-more-build, tools/dscombat.py "
            "'More tactics'). In D1RG1E with pregen party 1 (every other creature removed, PCs at 999 HP), each "
            "tactic runs once at Balanced (slider 2), where its GLOBAL counter stays 0, and once at its level (Hard 3 "
            "or Hideous 4), where it counts. 7 DSTINT: Player1 casts Magic Missile (SpellNoDecRES) with an Animated "
            "Statue (D1C00035) beside it. 8 DSTSHT/DSTHRD: a statue 250 px off sees the party and shouts, one 650 px "
            "off sees none and answers. 10 DSTHLP: Player2 held (stat IE_HELD 58). 11 DSTARC: a statue with a bow in "
            "a weapon slot and arrows in the quiver (GemRB.CreateItem, EquipRanged) beside the party. 12 DSTGRD: "
            "caster DS14 casts at the party next to it, a statue 140 px off guards it. 13 DSTWST: DS14 with Hold "
            "Person learnt (GemRB.LearnSpell) and the nearest PC held. 14 DSTSPR: two statues next to Player1, a third "
            "behind them. Tactic 9 (heal item) has no scenario yet: no port item heals on use "
            "(difficulty-hideous-enemy-fruit)."),
    'ds2': ("DS2's DSCOMBAT has tactics 7-14 too (task difficulty-smarter-enemies-more-build): the same steps as "
            "difficulty_tactics_more in DS2's start area D2RG32, with DS2 creatures (melee D2C00450, caster Draxan "
            "D1C00208, Hold Monster DSSP064 for tactic 13)."),
}

for g in sys.argv[1:]:
    s = scenario(g)
    path = f"build/{s['name']}.json" if ONLY else f"tests/scenarios/{s['name']}.json"
    open(path, 'w', newline='\n').write(json.dumps(s, indent=1) + '\n')
    print('wrote', path)
