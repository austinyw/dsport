"""Writes tests/scenarios/difficulty_tactics_more.json and ds2_difficulty_tactics_more.json (task
difficulty-smarter-enemies-more-build). Run from the worktree root: python tools/mk_tactics_more_scenarios.py ds1 ds2."""
import json, os, sys
ONLY = [t for t in os.environ.get('ONLY', '').split(',') if t]   # debug: only these phases, written to build/

HELPERS = r'''import GemRB, DSHarness
COUNTERS = ('DSTINT', 'DSTSHT', 'DSTHRD', 'DSTPOT', 'DSTHLP', 'DSTARC', 'DSTGRD', 'DSTWST', 'DSTSPR', 'DSTATK', 'DSTCST', 'DSTWND')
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
    # (by name it reaches only the first copy: pair() runs several passes); scripts off, or a script that picks its next attack
    # drops the queued DestroySelf (statues of the spread phase lived on into the guard phase)
    for gid, n in _names().items():
        if n not in PARTY:
            for i in range(8):
                GemRB.SetPlayerScript(gid, '', i)
    for n in {n for n in _names().values() if n not in PARTY}:
        GemRB.ExecuteString('ActionOverride("%s",DestroySelf())' % n)
    for gid, n in _names().items():
        if n not in PARTY:
            GemRB.ExecuteString('DestroySelf()', gid)
def _phase(level):
    _clear()
    # creatures are made next to Player1: every PC back to where the scenario began (fights move them)
    for pc in range(1, GemRB.GetPartySize() + 1):
        pos = GemRB.GetGameVar('DSTP%d' % pc)      # (y << 16) | x, saved by the helpers step
        assert pos, ('no start position', pc)
        GemRB.ExecuteString('ActionOverride("%s",JumpToPoint([%d.%d]))' % (GemRB.GetPlayerName(pc, 2), pos & 0xFFFF, pos >> 16))
    GemRB.SetVar('Difficulty Level', level)
    for pc in range(1, GemRB.GetPartySize() + 1):
        # a Hold/Fear/Blind cast in an earlier phase: a held Player1 never runs the creation queued on it
        for r in ('DSSP064', 'DSSP087', 'DSSP137', 'DSSP079', 'DSSP096'):
            GemRB.RemoveEffects(pc, r)
        for st, v in ((83, 1), (1, 999), (0, 999), (58, 0)):
            GemRB.SetPlayerStat(pc, st, v)
        # the PCs' own AI off: their casts and fights (DS2's casters) set off other tactics and move them around
        for slot in range(8):
            GemRB.SetPlayerScript(pc, '', slot)
    for v in COUNTERS:
        GemRB.SetGlobal(v, 'GLOBAL', 0)
def _mk(*made):
    left = [(g, n) for g, n in _names().items() if n in DSHarness._used]
    assert not left, ('creatures of an earlier phase left', left)
    DSHarness._used |= {'ds%d' % int(cre[3:]) for cre, _ in made}
    DSHarness._before = set(_names())
    DSHarness._made = made
    for cre, off in made:
        # by Player1 (the area's queue, or the hovered actor's, once made nothing in 2.5 s)
        GemRB.ExecuteString('CreateCreatureObjectOffset("%s",Player1,[%s])' % (cre, off), 1)
def _new(neutral=''):     # neutral: a script name that stays neutral for now
    names = _names()
    want = {'ds%d' % int(cre[3:]) for cre, _ in DSHarness._made}   # script names (area creatures can spawn late)
    new = sorted(g for g in names if g not in DSHarness._before and names[g] in want)
    assert len(new) == len(DSHarness._made), (DSHarness._made, new)
    for gid in new:
        for st, v in ((83, 1), (1, 999), (0, 999)):
            GemRB.SetPlayerStat(gid, st, v)
        if names[gid] != neutral:
            GemRB.ExecuteString('ChangeEnemyAlly(Myself,ENEMY)', gid)
    print('DSHARNESS made', [(g, names[g]) for g in new])
    DSHarness._G = new
    return new
def _held(gid, res):     # GetSlotItem crashes on a creature (no PCStats)
    return GemRB.FindItem(gid, res) >= 0
def _pc(obj):
    return next((i for i in range(1, GemRB.GetPartySize()+1)
                 if GemRB.EvaluateString('IsPlayerNumber(%s,%d)' % (obj,i))), 0)
def _position(obj):     # saved now, read by the next _distance (PCs move in a fight: their spots now, not at the start)
    GemRB.SetGlobal('DSTLOC', 'GLOBAL', 0)
    GemRB.ExecuteString('SaveObjectLocation("GLOBALDSTLOC","",%s)' % obj, 0)
    for i in range(1, GemRB.GetPartySize()+1):
        GemRB.SetGlobal('DSTQ%d' % i, 'GLOBAL', 0)
        GemRB.ExecuteString('SaveObjectLocation("GLOBALDSTQ%d","",Player%d)' % (i, i), 0)
def _distance():
    p = GemRB.GetGameVar('DSTLOC')
    qs = [GemRB.GetGameVar('DSTQ%d' % i) for i in range(1, GemRB.GetPartySize()+1)]
    assert p and all(qs), ('missing actor/PC position', p, qs)
    return min(((p & 65535)-(q & 65535))**2 + ((p >> 16)-(q >> 16))**2 for q in qs)
DSHarness._pc, DSHarness._position, DSHarness._distance = _pc, _position, _distance
def _show(tag):
    n = {v: GemRB.GetGameVar(v) for v in COUNTERS}
    print('DSHARNESS equipped', [(g, GemRB.GetEquippedQuickSlot(g), GemRB.GetEquippedAmmunition(g)) for g in DSHarness._G])
    print('DSHARNESS', tag, 'slider', GemRB.GetVar('Difficulty Level'), n)
    return n
DSHarness._phase, DSHarness._mk, DSHarness._new, DSHarness._show = _phase, _mk, _new, _show
DSHarness._clear, DSHarness._used, DSHarness._held = _clear, set(), _held
for pc in range(1, GemRB.GetPartySize() + 1):
    GemRB.ExecuteString('SaveObjectLocation("GLOBALDSTP%d","",Myself)' % pc, pc)
_clear()
print('DSHARNESS party', sorted(PARTY))'''


LOW_HP = 200         # of 999: below tactic 9's 35 %


def py(code, label=None, time=None):
    s = {'py': 'import GemRB, DSHarness\n' + code}
    if label:
        s['label'] = label
    if time:
        s['time'] = time
    return s


def pair(tag, level, made, post, counter, wait, label, extra='', cue=None, kept='', settle=0, healed='', pre='', expect_pc=0,
         retry=7000):
    """Balanced (slider 2) then `level`: create `made` [(cre, offset)], then run `post` with G = their global ids
    in creation order; the counter is 0 at Balanced and above 0 at `level`. cue (trigger, name): the made `name` stays
    neutral until the trigger holds, then turns hostile. extra / kept: more checks at `level` / at Balanced; settle: ms
    between the counter and the checks at `level`; retry: ms the check at `level` may take; healed: a trigger, false at Balanced and true at `level`."""
    if ONLY and tag not in ONLY:
        return []
    lv = {3: 'Hard', 4: 'Hideous'}[level]
    mk = pre + 'DSHarness._mk(%s)' % ', '.join(f"('{c}', '{o}')" for c, o in made)
    after = f"G = DSHarness._new({repr(cue[1]) if cue else ''})\n{post}"

    def run(time):
        if not cue:
            return [py(after, time=time)]
        return [py(after, time=100), {'until': cue[0], 'timeout': 8000},
                py(f"GemRB.ExecuteString('ChangeEnemyAlly(Myself,ENEMY)', "
                   f"[g for g in DSHarness._G if GemRB.GetPlayerName(g, 2).lower() == '{cue[1]}'][0])", time=time)]
    clear = [py("DSHarness._clear()", time=250)] * 6      # each pass removes one of several copies in an attack (5 at most)
    observe = []
    if tag in ('shout', 'archer'):
        obj = '"ds%d"' % int(made[-1][0][3:])
        observe = [{'wait': 4000 if tag == 'shout' else 1800}, py(f"DSHarness._position('{obj}')", time=300)]
        # read the spots saved by the step before (or by the try before), then save them again for a retry
        extra += "\nd = DSHarness._distance()\nDSHarness._position('" + obj + "')\nassert d " + \
                 ('< 300**2' if tag == 'shout' else '> 50**2') + ", d"
    elif tag == 'wasted':
        settle = 6000
        extra += "\nassert not any(GemRB.CountEffects(i,'State:Hold',-1,-1) for i in range(1,GemRB.GetPartySize()+1))"
    elif not healed:
        # A nested quoted script name fails in EvaluateString. Select by formation instead.
        actor = {1: 'Nearest', 2: 'SecondNearest', 5: 'FifthNearest'}[len(made)] + 'EnemyOf(Player1)'
        expected = {'spread': f'SecondNearestEnemyOf({actor})',
                    'guard': 'NearestEnemyOf(NearestEnemyOf(Player1))',
                    'helpless': 'Player2'}.get(tag)
        extra += f"\nt = DSHarness._pc('LastTargetedBy({actor})')\nassert t, ('no PC targeted', GemRB.EvaluateString('Exists({actor})'), DSHarness._pc('NearestEnemyOf({actor})'))"
        if tag == 'guard':
            # the PC nearest the casting ally, by position (the block attacks NearestEnemyOf(caster)); a formation
            # selector picked the wrong PC once the guard came up from below (gate failure 2: Player4 hit, Player2
            # expected). Saved locations are read in the next step. Not saved by the caster: the save waited behind its
            # casts, and the reader took the spot an earlier phase had left in DSTLOC.
            caster = '"ds%d"' % int(made[0][0][3:])
            observe = [py(f"DSHarness._position('{caster}')", time=300),
                       dict(py("p = GemRB.GetGameVar('DSTLOC')\n"
                          "qs = {i: GemRB.GetGameVar('DSTQ%d' % i) for i in range(1, GemRB.GetPartySize()+1)}\n"
                          "assert p and all(qs.values()), ('missing caster/PC position', p, qs)\n"
                          "d = {i: ((p & 65535)-(q & 65535))**2 + ((p >> 16)-(q >> 16))**2 for i, q in qs.items()}\n"
                          # near-ties: the PCs stand within a few px of each other (run 2026-12-20: 88, 94, 100,
                          # 124 px) and the engine measures between circle edges, so every PC within 16 px (one
                          # PC radius) of the nearest counts as next to the caster
                          "print('DSHARNESS caster distances', d)\nm = min(d.values())**0.5\n"
                          "DSHarness._expected = [i for i in d if d[i]**0.5 <= m + 16]"), retry=5000)]
        elif expect_pc:
            observe = [py(f"DSHarness._expected = {expect_pc}")]
        elif expected:
            observe = [py(f"DSHarness._expected = DSHarness._pc('{expected}')")]
            extra += "\ne = DSHarness._expected\nassert t == e, (t,e)"
        if tag in ('spread', 'guard'):
            # Spread: only the approaching creature has scripts. It may overtake the stationary allies. Guard: it walks
            # up past its caster, so no formation selector finds it; nothing else hurts the PCs (the caster's Hold
            # does no damage), so the expected PC's HP shows the attack
            extra ="\ne = DSHarness._expected\ne = e if isinstance(e, list) else [e]\n" \
                   "assert any(i and GemRB.GetPlayerStat(i,0) < 999 for i in e), (e,[GemRB.GetPlayerStat(i,0) for i in range(1,5)])"
    return [*clear, py("DSHarness._phase(2)", time=500), py(mk, time=2500), *run(wait),
            py(f"n = DSHarness._show('balanced {tag}')\nassert n['{counter}'] == 0, n{kept}",
               f'Balanced: {tag}: {counter} stays 0'),
            *([{'expect': '!' + healed}] if healed else []),
            *clear, py(f"DSHarness._phase({level})", time=500), py(mk, time=2500), *run(300),
            {'until': f'GlobalGT("{counter}","GLOBAL",0)', 'timeout': wait + 4000},
            *([{'wait': settle}] if settle else []),
            *observe,
            dict(py(f"n = DSHarness._show('{lv.lower()} {tag}')\nassert n['{counter}'] > 0, ('{counter} is 0', n){extra}", label),
                 retry=retry if not healed and tag != 'wasted' else 0),
            *([{'expect': healed}] if healed else [])]


def scenario(game):
    ds2 = game == 'ds2'
    melee = 'D1C00136' if ds2 else 'D1C00035'
    mname = 'ds%d' % int(melee[3:])     # its script name
    holder = 'D1C00160' if ds2 else 'D1C00017'   # memorises Hold Monster DSSP064 (DS2) / Hold Person DSSP087 (DS1)
    gspell = 'DSSP064'      # guard: casting speed 5, cast at the nearest PC (DS1's has a short range)
    cure = 'DSSP195' if ds2 else 'DSSP113'  # casting Hold could disable the attacker before its attack
    bow, arrows = ('DI00700', 'DI00701') if ds2 else ('DI01017', 'DI01070')
    heal = 'DI31930' if ds2 else 'DI31021'      # DS2's Heal potion, DS1's Pear (Cure Serious Wounds)
    steps = [{'wait': 1000}, py(HELPERS[len('import GemRB, DSHarness\n'):], 'helpers; every other creature removed',
                                1500)]
    if not ds2:
        # The party's spots after the start travel vary: Player3 and Player4 stood at (-32,30) and (0,-18) from
        # Player1 in 2 of 4 runs of 2026-12-21, so Player4 was second nearest in the spread phase, not Player1. _phase
        # puts the PCs on these spots.
        steps.append(py("p = GemRB.GetGameVar('DSTP1')\n"
                        "for pc, (x, y) in ((2, (-32, -18)), (3, (32, -18)), (4, (-32, 6))):\n"
                        "    GemRB.SetGlobal('DSTP%d' % pc, 'GLOBAL', (((p >> 16) + y) << 16) | ((p & 65535) + x))",
                        "every phase starts from the same formation"))
    # arrows in the first quiver row, the bow in the first weapon row (rows: GemRB.GetSlots; CreateItem equips),
    # then EquipRanged (queued first, before _new's ChangeEnemyAlly)
    archer = (f"W, Q = GemRB.GetSlots(G[0], 256, 0), GemRB.GetSlots(G[0], 512, 0)\n"
              f"GemRB.CreateItem(G[0], '{arrows}', Q[0], 20)\nGemRB.CreateItem(G[0], '{bow}', W[1])\n"
              "GemRB.ExecuteString('EquipRanged()', G[0])")
    steps += pair('interrupt', 3, [(melee, '40.0')], "for pc in range(1, GemRB.GetPartySize() + 1):\n"
                  f"    GemRB.ExecuteString('SpellNoDecRES(\"{cure}\",Myself)', pc)",
                  'DSTINT', 8000, 'Hard: the monster attacks a casting PC (tactic 7)')
    steps += pair('shout', 3, [(melee, '40.0'), (holder, '400.0')], 'GemRB.SetPlayerStat(G[0], 147, 0)\nGemRB.SetGlobal("DSTLOC","GLOBAL",0)',
                  'DSTHRD', 6000, 'Hard: the first monster shouts, the far one hears it and comes (tactic 8)',
                  "\nassert n['DSTSHT'] > 0, n")
    # Player2 stands in the open past the monster (60 px from it, Player1 40 px): the formation can block the way to
    # its start spot, and the attack only counts as targeted (LastTarget) once in weapon range (GSUtils.cpp AttackCore)
    steps += pair('helpless', 4, [(melee, '40.0')], 'GemRB.SetPlayerStat(2, 58, 1)',
                  'DSTHLP', 6000, 'Hideous: the monster attacks the held Player2 (tactic 10)',
                  pre="p = GemRB.GetGameVar('DSTP1')\nGemRB.ExecuteString('ActionOverride(\"%s\",JumpToPoint([%d.%d]))'"
                      " % (GemRB.GetPlayerName(2, 2), (p & 65535) + 100, p >> 16))\n")
    # the carried item is the scenario's (which enemies carry one is difficulty-hideous-enemy-fruit's)
    steps += pair('heal item', 4, [(melee, '40.0')],
                  f"GemRB.CreateItem(G[0], '{heal}')\nassert DSHarness._held(G[0], '{heal}')\n"
                  f"GemRB.SetPlayerStat(G[0], 0, {LOW_HP})",
                  'DSTPOT', 6000, 'Hideous: the monster at 20 % HP uses its healing item and is healed (tactic 9)',
                  f"\nG = DSHarness._G\n"
                  f"assert n['DSTPOT'] == 1 and not DSHarness._held(G[0], '{heal}'), n",
                  kept=f"\nG = DSHarness._G\n"
                       f"assert DSHarness._held(G[0], '{heal}')", settle=500,
                  # GetPlayerStat hides a creature's HP ("?"): a trigger reads it
                  healed=f'HPGT("{mname}",{LOW_HP})')
    # DS2: above Player1 (40 px from it, 51 from Player2), where the lane is open: DS2's party stands tight (Player2
    # 32 px right, Player3 48 left, Player4 36 below), so from the right or below it fled from one PC into another.
    # DS1: left of the party, the most open side (28 px from Player2). RunAwayFrom takes random turns once its way is
    # blocked (PathFinder.cpp Map::RunAway) and about 1 retreat in 4 went nowhere (7 traced), so the check waits for up
    # to three more: the tactic starts again every 8 s while an enemy is close.
    # The arrows must be nocked at both levels (DS1), or a 0 at Balanced could just mean no ranged weapon.
    nocked = '' if ds2 else ("\na = GemRB.GetEquippedAmmunition(DSHarness._G[0])\n"
                             "assert a >= 0, ('the bow has no arrows equipped', a)")
    steps += pair('archer', 3, [(melee, '0.-40' if ds2 else '-60.-20')],
                  archer + '\nGemRB.SetGlobal("DSTLOC","GLOBAL",0)', 'DSTARC', 6000,
                  'Hard: the archer steps back from the enemy next to it (tactic 11)', nocked, kept=nocked,
                  retry=7000 if ds2 else 26000)
    # no casters in the party (IE_CLASS 232 = fighter; DS2's Player1 is class 53, a caster multiclass): Hideous tactic 5
    # would pick them first
    fighters = "for pc in range(1, GemRB.GetPartySize() + 1):\n    GemRB.SetPlayerStat(pc, 232, 2)"
    # Leave a clear lane from below. Stationary allies crowd the nearest PC from the sides.
    # DS1's party at D1RG1E [1704.408] (gemrb-live): Player2 (-32,-18), Player3 (32,-18), Player4 (-32,6). From
    # straight below Player4 was nearest, the monster went for Player1, came past Player4 and, after its 6 s, hit
    # Player4 (gate failure 2). So it comes from lower right: Player3 nearest (125 px), crowded from above, Player1
    # second (143 px), the lane below Player3 open.
    spread = ('60.-45', '40.-60', '80.-25', '15.-60', '130.60') if not ds2 else \
        ('55.0', '-55.0', '-65.35', '55.35', '0.145')
    steps += pair('spread', 4, [(holder, o) for o in spread[:4]] + [(melee, spread[4])],
                  fighters + f"\nfor g in G:\n    if GemRB.GetPlayerName(g,2).lower() != '{mname}':\n        for slot in range(8):\n            GemRB.SetPlayerScript(g, '', slot)",
                  'DSTSPR', 6000, 'Hideous: the far monster goes for the second nearest PC (tactic 14)',
                  expect_pc=0 if ds2 else 1)
    # DS2: from 140 px right of Player1 the statue never reached the party (no attack in 26 s); from below it does
    steps += pair('guard', 4, [(holder, '40.0'), (melee, '40.140' if ds2 else '140.0')],
                  # the caster casts twice at its nearest enemy (the other PCs can block its way to Player1) with its own scripts off: a script block that
                  # fires before the queue runs clears it (a queued SetInterrupt came too late)
                  fighters + f"""
c = [g for g in G if GemRB.GetPlayerName(g, 2).lower() != '{mname}'][0]
for i in range(8):
    GemRB.SetPlayerScript(c, '', i)
"""
                  # ExecuteString queues in front, so the last runs first: ChangeEnemyAlly before the casts (_new's
                  # own ChangeEnemyAlly now runs after them: the caster would cast as a neutral, not the guard's ally)
                  f"""for a in ('SpellNoDecRES("{gspell}",NearestEnemyOf(Myself))', 'SpellNoDecRES("{gspell}",NearestEnemyOf(Myself))', 'ChangeEnemyAlly(Myself,ENEMY)'):
    GemRB.ExecuteString(a, c)""",
                  'DSTGRD', 15000, 'Hideous: the melee monster attacks the PC next to its casting ally (tactic 12)',
                  # hostile from the start, the guard could pick a plain target before the cast began (the caster may
                  # walk a few steps first) and stay on it until the casts were over
                  cue=(f'AnimState("ds{int(holder[3:])}",2)', mname))
    # guard and wasted last: their caster's Hold leaves PCs held (tactic 10 would then fire in later phases)
    steps += pair('wasted', 3, [(holder, '40.0')], "for pc in range(1, GemRB.GetPartySize() + 1):\n    GemRB.SetPlayerStat(pc, 58, 1)", 'DSTWST', 8000,
                  'Hard: Hold is not rolled at the held nearest PC (tactic 13)')
    out = {'name': ('ds2_' if ds2 else '') + 'difficulty_tactics_more',
           'about': ABOUT[game]}
    out['base_fails'] = {}
    for st in steps:
        if st.get('expect', '!')[0] != '!':         # tactic 9's healing
            out['base_fails'][st['expect']] = "main's healing items have no ability and no block uses them"
        if 'AnimState' in st.get('until', ''):      # the guard phase's cue
            out['base_fails'][f"UNTIL timeout: {st['until']}"] = "main's trigger.ids has no AnimState (added for tactic 7)"
        elif 'until' in st:     # one per pair(): main's DSCOMBAT never counts, so the wait and the check both fail
            c = st['until'].split('"')[1]
            why = f"main's DSCOMBAT has no block for this tactic ({TACTIC[c]}), so nothing sets {c}"
            out['base_fails'][f"UNTIL timeout: {st['until']}"] = why
            out['base_fails'][f"AssertionError: ('{c} is 0'"] = 'same cause: ' + why
    if ds2:
        out['game'] = 'ds2'
    else:
        out['start'] = {'area': 'D1RG1E', 'pos': [1704, 408], 'pre_globals': {'DS_AREA': 1030, 'PA2639_1': 1}}
    out['timeout'] = 380  # main also waits out the missing counters and action retries
    out['steps'] = steps
    return out


TACTIC = {'DSTINT': '7, attack a casting PC', 'DSTHRD': '8, answer a shout', 'DSTPOT': '9, use a heal item',
          'DSTHLP': '10, attack a held PC',
          'DSTARC': '11, archers step back', 'DSTGRD': '12, guard a casting ally',
          'DSTWST': '13, no Hold at a held PC', 'DSTSPR': '14, spread out'}
ABOUT = {
    'ds1': ("Hard and Hideous enemy tactics (task difficulty-smarter-enemies-more-build, tools/dscombat.py 'More "
            "tactics'). In D1RG1E with pregen party 1 (every other creature removed, PCs at 999 HP), each tactic runs "
            "once at Balanced (slider 2), where its GLOBAL counter stays 0, and once at its level (Hard 3 or Hideous "
            "4), where it counts. 7 DSTINT: every PC casts Cure Serious Wounds (SpellNoDecRES) with an Animated Statue "
            "(D1C00035) beside Player1. 8 DSTSHT/DSTHRD: a statue beside the party shouts; a caster 400 px off with visual "
            "range 0 sees no one, hears it and answers. 9 DSTPOT: a statue at 200 of 999 HP carries a Pear (DI31021, Cure Serious "
            "Wounds): at Hideous it eats it (gone, HP up), at Balanced it keeps it. 10 DSTHLP: Player2 held (stat IE_HELD 58). 14 DSTSPR: four "
            "stationary allies above Player3, a statue below right (Player3 nearest, Player1 second, which it hits); the PCs made fighters (IE_CLASS) so Hideous tactic 5 "
            "(casters first) does not pick them. 12 DSTGRD: D1C00017 casts Hold Monster at the nearest PC; a statue "
            "140 px off turns hostile once the cast stance shows (AnimState) and guards it. 13 DSTWST: D1C00017 memorises Hold Person (DSSP087) and every PC is held. 12 and 13 run "
            "last: their Hold leaves PCs held. 11 DSTARC (task difficulty-tactic-11-ds1-archer): a statue 28 px left "
            "of Player2 given a Bow (DI01017) and Arrows (DI01070) and EquipRanged has its arrows equipped at both levels; "
            "at Hard it steps back until it stands over 50 px from every PC."),
    'ds2': ("DS2's DSCOMBAT has the same tactics (task difficulty-smarter-enemies-more-build): the steps of "
            "difficulty_tactics_more in DS2's start area with DS2 creatures (melee D1C00136; 9: the Heal potion DI31930; Hold Monster caster D1C00160), plus "
            "11 DSTARC: the melee creature given a bow (DI00700) and arrows (DI00701) and EquipRanged."),
}
for g in sys.argv[1:]:
    s = scenario(g)
    path = f"build/{s['name']}.json" if ONLY else f"tests/scenarios/{s['name']}.json"
    open(path, 'w', newline='\n').write(json.dumps(s, indent=1) + '\n')
    print('wrote', path)
