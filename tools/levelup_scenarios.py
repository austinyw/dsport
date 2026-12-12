"""Write the level-up scenarios (task rules-level-up-all-classes): tests/scenarios/levelup_<name>.json.

Each party member is raised to the game's level cap (DS1 9, DS2 15, rules.py LEVEL_CAP / DS2_LEVEL_CAP; task
levelup-ds2-party: ds2_levelup_party on DS2's default party): its XP is set to the members' highest cap threshold
times its active class count, then the real buttons run: the record window's Level Up (WIN_REC 23), the level-up
window's Proficiencies / Thief Skills (WIN_LVLUP 20 / 21) and the allocator's Done (WIN_CG_ALLOC 1), then Done
(WIN_LVLUP 22). The allocator rows are filled by DSCharGenScreens.AdjustAlloc, the function its +/- buttons call.
The check (CHECK) recomputes the rules from the rule formulas and tables, not from DSLevelUp:
levels at the cap (a dual's old class unchanged), THAC0 20 - rate*(level-1)//12 (warrior 12, priest 8, wizard 4, rogue and
psionicist 6; never raised), saves the best SAVE table value minus the racial table at CON (never raised), HP gain
within the dice bounds, lore.2da RATE per gained level (GemRB's lore maximum 100), the profs.2da slot gain as new stars (at least that for a dual from gladiator: its
old class comes back with the kit's stars), 25 thief points per thief level, MXSPL* slots, and (task
levelup-training-powers-spells) one new psionic power per psionicist level gained (DS1's Training pick; at most the
powers not yet known), picked through the Powers button (WIN_LVLUP 24) for a member with a psionicist class.
Run: python tools/levelup_scenarios.py   (rewrites the files)
"""
import json, os

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'tests', 'scenarios')

BEFORE = r'''import DSLevelUp as L, DSRecord, GUICommonWindows
from GUIDefines import *
from ie_stats import *
pc = %(pc)d
X = GemRB.LoadTable('xplevel')
ms = L.Members(pc)
act = [m for m in ms if m['active']]
GemRB.SetPlayerStat(pc, IE_XP, len(act) * max(X.GetValue(m['row'], '%(cap)d', GTV_INT) for m in act))
W = GemRB.LoadTable('weapprof')
S = GemRB.LoadTable('skills')
import DSHarness
DSHarness.LU = getattr(DSHarness, 'LU', {})
DSHarness.LU[pc] = {'members': ms, 'lore': GemRB.GetPlayerStat(pc, IE_LORE, 1), 'hp': GemRB.GetPlayerStat(pc, IE_MAXHITPOINTS, 1), 'thac0': GemRB.GetPlayerStat(pc, IE_TOHIT, 1),
    'saves': [GemRB.GetPlayerStat(pc, IE_SAVEVSDEATH + i, 1) for i in range(5)],
    'stars': sum(GemRB.GetPlayerStat(pc, W.GetValue(i, W.GetColumnIndex('ID'), GTV_INT)) & 7 for i in range(W.GetRowCount())),
    'skills': sum(GemRB.GetPlayerStat(pc, S.GetValue(i, S.GetColumnIndex('ID'), GTV_INT), 1) for i in range(2, S.GetRowCount())),
    'powers': len([p for p in L.Powers(pc) if p['known']])}
assert L.CanLevelUp(pc), 'PC %(pc)d cannot level at XP %%d' %% GemRB.GetPlayerStat(pc, IE_XP)
GemRB.GameSelectPC(pc, True, SELECT_REPLACE)
if not GemRB.GetView('WIN_REC'):
    GUICommonWindows.OpenRecordsWindow()
else:
    DSRecord.Open(pc)
assert GemRB.GetView('WIN_REC').GetControl(DSRecord.LEVELUP_ID).IsVisible(), 'no Level Up button'
print('[test] PC %(pc)d before', DSHarness.LU[pc])'''

FILL = r'''import DSCharGenScreens as Scr
assert GemRB.GetView('WIN_CG_ALLOC'), 'allocator not open'
i = 0
while Scr.A['pool'] > 0 and i < len(Scr.A['items']):
    if not Scr.AdjustAlloc(i, 1):
        i += 1
assert Scr.A['pool'] == 0, ('points left', Scr.A['pool'])'''

CHECK = r'''import DSLevelUp as L, DSHarness, DSRecord
from GUIDefines import *
from ie_stats import *
pc = %(pc)d
b = DSHarness.LU[pc]
assert not GemRB.GetView('WIN_LVLUP'), 'level-up window still open'
C, R = GemRB.LoadTable('classes'), GemRB.LoadTable('races')
rate = {'SAVEWAR': 12, 'SAVEPRS': 8, 'SAVEWIZ': 4, 'SAVEROG': 6}
lv = [GemRB.GetPlayerStat(pc, s) for s in (IE_LEVEL, IE_LEVEL2, IE_LEVEL3)]
ms = b['members']
for k, m in enumerate(ms):
    assert lv[k] == (%(cap)d if m['active'] else m['level']), ('level', m['row'], lv)
use = [(m, lv[k]) for k, m in enumerate(ms) if lv[k] > 0]
th = min(20 - rate[C.GetValue(m['row'], 'SAVE', GTV_STR)] * (l - 1) // 12 for m, l in use)
assert GemRB.GetPlayerStat(pc, IE_TOHIT, 1) == min(b['thac0'], th), ('THAC0', GemRB.GetPlayerStat(pc, IE_TOHIT, 1), b['thac0'], th)
race = R.GetRowName(R.FindValue('ID', GemRB.GetPlayerStat(pc, IE_RACE)))
rs = R.GetValue(race, 'SAVE', GTV_STR)
RT = GemRB.LoadTable(rs) if rs not in ('*', '-1', '0') else None
con = GemRB.GetPlayerStat(pc, IE_CON, 1) - 1
for row in range(5):
    v = min(GemRB.LoadTable(C.GetValue(m['row'], 'SAVE', GTV_STR)).GetValue(row, l - 1, GTV_INT) for m, l in use)
    if RT:
        v -= RT.GetValue(row, min(con, RT.GetColumnCount() - 1), GTV_INT)
    got = GemRB.GetPlayerStat(pc, IE_SAVEVSDEATH + row, 1)
    assert got == min(b['saves'][row], v), ('save', row, got, b['saves'][row], v)
act = [m for m in ms if m['active']]
floor = max([m['level'] for m in ms if not m['active']] or [0])
hi = 0
n = 0
for m in act:
    T = GemRB.LoadTable(C.GetValue(m['row'], 'HP', GTV_STR))
    for l in range(max(m['level'], floor), %(cap)d):
        sides, rolls, bonus = (T.GetValue(l, i, GTV_INT) for i in range(3))
        hi += max(1, int((rolls * sides + bonus) / float(len(act)) + 0.5))
        n += 1
gain = GemRB.GetPlayerStat(pc, IE_MAXHITPOINTS, 1) - b['hp']
assert n <= gain <= hi, ('HP gain', gain, n, hi)
row = DSRecord.ClassRow(pc)
P = GemRB.LoadTable('profs')
slots = lambda ls: P.GetValue(row, 'FIRST_LEVEL', GTV_INT) + (max(ls) - 1) // P.GetValue(row, 'RATE', GTV_INT)
W = GemRB.LoadTable('weapprof')
stars = sum(GemRB.GetPlayerStat(pc, W.GetValue(i, W.GetColumnIndex('ID'), GTV_INT)) & 7 for i in range(W.GetRowCount()))
want = slots([%(cap)d] * len(act)) - slots([m['level'] for m in act])
# a dual from gladiator whose new class passes the old one gets the kit's CLABGLAD stars back (Actor::ApplyClab2MC)
reactivated = GemRB.GetPlayerStat(pc, IE_KIT) and any(not m['active'] for m in ms)
assert (stars - b['stars'] >= want) if reactivated else (stars - b['stars'] == want), ('stars', stars, b['stars'], want)
S = GemRB.LoadTable('skills')
sk = sum(GemRB.GetPlayerStat(pc, S.GetValue(i, S.GetColumnIndex('ID'), GTV_INT), 1) for i in range(2, S.GetRowCount()))
th_old = [m['level'] for m in act if m['row'] == 'THIEF']
assert sk - b['skills'] == (25 * (%(cap)d - th_old[0]) if th_old else 0), ('thief points', sk, b['skills'])
from GUIDefines import IE_SPELL_TYPE_WIZARD as WZ, IE_SPELL_TYPE_PRIEST as PR
for m in act:
    t = {'MAGE': ('MXSPLWIZ', WZ), 'CLERIC': ('MXSPLPRS', PR), 'DRUID': ('MXSPLDRU', PR)}.get(m['row'])
    if t:
        want = GemRB.LoadTable(t[0]).GetValue('%(cap)d', '1', GTV_INT)
        assert GemRB.GetMemorizableSpellsCount(pc, t[1], 0, 0) >= want, ('slots', m['row'], want)
LO = GemRB.LoadTable('lore')
lore = sum(LO.GetValue(m['row'], 'RATE', GTV_INT) * (%(cap)d - m['level']) for m in act)
# GemRB caps IE_LORE at 100 (Actor.cpp maximum_values); DS2's Ar'Anda passes it (57 + 78)
assert GemRB.GetPlayerStat(pc, IE_LORE, 1) == min(100, b['lore'] + lore), ('lore', GemRB.GetPlayerStat(pc, IE_LORE, 1), b['lore'], lore)
psi = [m['level'] for m in act if m['row'] == 'CLASS13']
pw = len([p for p in L.Powers(pc) if p['known']])
assert pw - b['powers'] == (min(%(cap)d - psi[0], len(L.Powers(pc)) - b['powers']) if psi else 0), ('powers', pw, b['powers'], psi)
assert not L.CanLevelUp(pc), 'can still level'
rec = GemRB.GetView('WIN_REC')
assert rec and not rec.GetControl(DSRecord.LEVELUP_ID).IsVisible(), 'Level Up button still shown'
print('[test] PC %%d levelled: levels %%s THAC0 %%d HP +%%d stars +%%d skills +%%d powers +%%d' %% (pc, lv, GemRB.GetPlayerStat(pc, IE_TOHIT, 1), gain, stars - b['stars'], sk - b['skills'], pw - b['powers']))'''


def pc_steps(pc, profs, skills, powers=False, shot=None, cap=9, name="levelup"):
    st = [{"py": BEFORE % {"pc": pc, "cap": cap}, "time": 600},
          {"press": ["WIN_REC", 23], "time": 600},
          {"log": r"\[DSLevelUp\] opened on PC %d" % pc}]
    if shot:
        st.append({"shot": shot, "label": "the DS stone Level Up window over the record: the PC's name in yellow, "
                                          "each class's old and new level, HP gained, THAC0, the five saves and the "
                                          "points to assign; Proficiencies (and Thief Skills, and top right Powers for "
                                          "a psionicist) buttons, Done greyed, Cancel"})
    if profs:
        st += [{"press": ["WIN_LVLUP", 20], "time": 600}, {"py": FILL, "time": 200},
               {"press": ["WIN_CG_ALLOC", 1], "time": 600}]
    if skills:
        st += [{"press": ["WIN_LVLUP", 21], "time": 600}, {"py": FILL, "time": 200},
               {"press": ["WIN_CG_ALLOC", 1], "time": 600}]
    if powers:
        st += [{"shot": "%s_window_pc%d" % (name, pc), "label": "the Level Up window of a psionicist: the Powers "
                "button top right, clear of the gains, and 'Psionic powers to pick: N' under the gains"},
               {"press": ["WIN_LVLUP", 24], "time": 600}, {"py": FILL, "time": 200},
               {"shot": "%s_powers_pc%d" % (name, pc), "label": "the Psionic Powers allocator: every power a row, the "
                "known ones 'Known', the picks 'New', 'Picks left: 0', Done enabled"},
               {"press": ["WIN_CG_ALLOC", 1], "time": 600},
               {"log": r"\[DSLevelUp\] plan PC %d .*power picks \+[1-9]" % pc, "label": "psionicist gets power picks"}]
    st += [{"press": ["WIN_LVLUP", 22], "time": 600},
           {"py": CHECK % {"pc": pc, "cap": cap}, "retry": 3000}]
    return st


# name: (start party, about, [(pc, has new prof slots, has thief points, has psionic power picks)])
SCEN = {
    'party1': (1, "pregen party 1: gladiator, preserver, cleric/thief, psionicist",
               [(1, True, False), (2, True, False), (3, True, True), (4, True, False, True)]),
    'party2': (2, "pregen party 2: fighter, ranger/thief, cleric/fighter, druid",
               [(1, True, False), (2, True, True), (3, True, False), (4, True, False)]),
    'party3': (3, "pregen party 3: thief, fighter/preserver/thief, fighter/psionicist, druid/preserver",
               [(1, True, True), (2, True, True), (3, True, False, True), (4, True, False)]),
    'party6': (6, "DS1's default party: Gerakis gladiator, K'Ratchek fighter/druid/psionicist, Cermak preserver "
                  "dualled from gladiator 3 (the old class stays 3 and inactive), Cilla preserver/druid/thief",
               [(1, True, False), (2, True, False, True), (3, True, False), (4, True, True)]),
    'cleric_ranger': ([{"name": "Priest", "race": "HUMAN", "sex": "M", "class": "CLERIC"},
                       {"name": "Scout", "race": "HUMAN", "sex": "F", "class": "RANGER"}],
                      "a custom human cleric and ranger (no pregen is a single-class cleric)",
                      [(1, True, False), (2, True, False)]),
}

# DS2 (task levelup-ds2-party): the default party of parties_ds2.txt, levels 6-7, raised to DS2's cap 15
DS2_CAP = 15
DS2_SCEN = {
    'party': (None, "DS2's default party: Ar'Anda preserver/psionicist/thief 6/6/7, Terrannus cleric 7, "
                    "Thy'rokh fighter/druid 6/6, Gerakis gladiator 7",
              [(1, True, True, True), (2, True, False), (3, True, False), (4, True, False)]),
}


def write(fname, doc):
    with open(os.path.join(ROOT, fname + '.json'), 'w', encoding='utf-8', newline='\n') as f:
        json.dump(doc, f, indent=2)
        f.write('\n')
    print('wrote %s.json' % fname)


def scenario(name, start, about, pcs, cap, game_name):
    steps = [{"wait": 800}, {"log": r"\[DSLevelUp\] installed", "label": "DSUIMix installed DSLevelUp"}]
    for pc, profs, skills, *powers in pcs:
        steps += pc_steps(pc, profs, skills, bool(powers and powers[0]),
                          name + "_window" if pc == pcs[0][0] else None, cap, name)
    steps += [{"shot": name, "label": "the record of the last PC after its level-up: level %d "
                                      "in the class line, no Level Up button" % cap},
              {"no_log": "Traceback", "label": "no Python error"}]
    return {"name": name,
            "about": "Level-up to %s's cap %d through the real buttons (task %s), " % (game_name, cap,
                     'rules-level-up-all-classes' if cap == 9 else 'levelup-ds2-party') + about
                     + ". Generated by tools/levelup_scenarios.py, which says what is checked.",
            "start": start, "timeout": 30 + 20 * len(pcs), "steps": steps}


def main():
    for name, (party, about, pcs) in SCEN.items():
        start = {"area": "D1RG2A", "pos": [1416, 312], "party": party, "pre_globals": {"DS_AREA": 1042}}
        write('levelup_' + name, scenario('levelup_' + name, start, about, pcs, 9, 'DS1'))
    for name, (party, about, pcs) in DS2_SCEN.items():
        doc = scenario('ds2_levelup_' + name, {"area": "D2RG32"}, about, pcs, DS2_CAP, 'DS2')
        doc = dict([("name", doc.pop("name")), ("game", "ds2"),
                    ("covers_existing", "DS2 level-up already worked; this task found no game fault (only the "
                                        "check's lore maximum)")] + list(doc.items()))
        write('ds2_levelup_' + name, doc)


if __name__ == '__main__':
    main()
