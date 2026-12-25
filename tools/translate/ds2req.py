"""DS2 REQUEST codes with an effect of their own (task gpl-sites-ds2-requests; DSUN.EXE overlay 35, decoded in
.okf/reference/ds2-request-codes.md): combat music level (52), first strike (25), the party gathers (51), game over
(19), a creature's hit points, value and defense code (49), and the shake that dies away (GPL 24@0x0919).

`request` is asked by actions.ds2_request before its own table: (actions, why), or None for a code or a form it does
not know.
"""
from translate import core as C

PARTY = range(1, 7)

# 52: byte 14E7 (1 in a new game, kept across regions). The combat song is picked when a fight starts
# (file 0x1D54C): < 4 the low bucket of DJ.DAT's class-3 songs, 4-7 the middle one, > 8 the high one; exactly 8 passes
# bucket 0 and index 0 = the first song of the low bucket. The areas' battle slot starts at the low bucket
# (ds2music.BATTLE); music_blocks sets it from the level.
MUSIC, MUSIC_NOW = 'DSCML', 'DSCMB'          # the level (GLOBAL), the bucket the area's battle slot holds (MYAREA)
# 25: +30 initiative for one side in the first round of the next combat (roll 0x5B710; 0x5B5A0 resets it after that
# round). Side 0 = allegiances 0/4/5/6 (the party's), 1 = 2/7/8, 2 = 3/9/10. No other value matches a side there.
FIRST_STRIKE = {0: 'DSFSTR0', 1: 'DSFSTR1', 2: 'DSFSTR1'}
FIRST_STRIKE_SECS = 10                       # a DS2 combat round
DEF17 = 'DSDEF17'                            # defense code 17 of a combat record: psionic immunity
F49_HP, F49_VALUE, F49_DEFENSE = 13, 3, 19
# 27 with a length rolled at run time: (amplitude * 10 + axis, lowest, highest steps). Global SHAKE_VAR = index + 1.
SHAKE_VAR = 'DSSHKR'
# 28: the price the party pays and the price it gets, of the next store (functions 0x914A5 and 0x915B8): 0 as is,
# 1..100 so much more, -100..-1 so much more too (the exe subtracts the negative), > 100 that percentage, < -100 200 + x percent
PRICES = ('DSPRICEA', 'DSPRICEB')
# 26: (colour = r*100 + g*10 + b, b = units*10 + speed). GUIScripts/darksun/DSTint.py plays the values the scripts put in
# TINT0..7 (colour * 1000 + b, 1 = back to the region's palette), lowest first, so a run of tints stays in order.
TINT, TINT_SLOTS, TINT_BACK = 'DSTINT', 8, 1
ROLLED_SHAKES = [(14, 10, 30)]               # GPL 197@0x0076: the rumble under region 3D, every minute or so
FADE_CHUNK, FADE_LOOP, FADE_END = 24, 0x0929, 0x0948

# Single statements with nothing to do, (chunk, address): why. DSUN.EXE's SET_FIELD (0x8E35D) writes field f of the
# object's own record: kind 2 (a creature) knows 13; kind 1 (an item or scenery, every id without a monster record)
# only 0, 1, 3, 7, 8 and 10, any other field takes the default arm (0x8E597) that writes nothing. GPL 244 changes the
# camp's sleepers (550 -> 2978 or 6550, 97/98 -> 6097/6098: item records in extract/ds2/records) first, then sets 13.
NOTHING = {
    (244, 0x01b0): 'field 13 is a creature\'s hit points; the object just made (2978) is no creature and has none',
    (244, 0x0785): 'field 13 is a creature\'s hit points; the sleeping figure just made (id + 6000) has none',
    (244, 0x0816): 'field 13 is a creature\'s hit points; the sleeping figure just made (id + 6000) has none',
    # the roll (ovr35+0x80B: skill chance against RAND, no message, no state) is not assigned; the next ACCUM
    # (gnum[3] > 400) overwrites the accumulator
    # ovr35+0x62C stores the 4 in DGROUP:4458, a byte that is only saved with the game; REQUEST 19 (game over) follows at
    # once (0x017f), as the whole party is dead from the gas
    (88, 0x0176): 'it sets a byte of the running game, which the next statement ends (the party is dead)',
    (238, 0x0844): 'the skill roll changes nothing by itself and no statement reads its result',
}


# 53: BMP 11016 of RESOURCE.GFF, 29 frames of the Elder Brain's jar bursting, 400 ms each (sprites.brain_bam)
BRAIN_BAM, BRAIN_BMP, BRAIN_FRAMES, BRAIN_TICKS = 'DSBRAIN', 11016, 29, 6


def request(code, ins, env, chunk, ctx):
    a, b = (C.static(e, env, chunk) for e in (*ins.args[2:4], ('num', 0))[:2])     # harness.cinematic_lines gives one
    why = NOTHING.get((chunk, ins.addr))
    if why:
        return [], f'REQUEST {code}; no effect: {why}'
    if code == 52:
        return music_level(ins.args[2], a, env, chunk, ctx)
    if code == 26:
        return tint(a, b, ins, chunk, ctx)
    if code == 25:
        if not isinstance(a, int):
            return None
        spl = FIRST_STRIKE.get(a)
        if spl is None:
            return [], f'FIRST_STRIKE; no effect: {a} is no side (0-2), so the initiative roll gives nobody a bonus'
        return [f'ApplySpellRES("{spl}",Player{i})' for i in PARTY], None
    if code == 51:                          # out of the normal mode: every party member is put next to the leader
        return [f'ActionOverride(Player{i},JumpToObject(Player1))' for i in PARTY if i > 1], None
    if code == 19 and b == 0:               # the party is dead or lost: GemRB's game over (DSDeathScreen)
        return [f'Kill(Player{i})' for i in reversed(PARTY)], None
    if code == 27 and isinstance(a, int) and a > 0:
        rl = C.rand_linear(C._subst_rand(ins.args[3], env, chunk), env, chunk)
        key = rl and (a, rl[1], rl[1] + rl[0] - 1)
        if key in ROLLED_SHAKES:
            return [f'SetGlobal("{SHAKE_VAR}","GLOBAL",{ROLLED_SHAKES.index(key) + 1})'], None
    if code == 53:                          # DSUN.EXE (0x8A191) takes the object off the map, centres the view on it, plays
        who = C.obj_ref(ins.args[1], env, chunk)            # the frames where it stood (400 ms each) and goes on after them
        if who:
            return [f'MoveViewObject({who},0)', f'CreateVisualEffectObject("{BRAIN_BAM}",{who})', 'StartCutSceneMode()',
                    f'ActionOverride(Player1,SmallWait({BRAIN_FRAMES * BRAIN_TICKS}))',
                    'ActionOverride(Player1,EndCutSceneMode())', f'ActionOverride({who},DestroySelf())'], None
    if code == 28:                          # DSStore.py applies them, and clears them when the store closes
        out = []
        for var, arg, v in ((PRICES[0], ins.args[2], a), (PRICES[1], ins.args[3], b)):
            name = None if isinstance(v, int) else C.var_name(*C.unwrap(arg)[1:3], chunk) if C.unwrap(arg)[0] == 'var' else None
            if not isinstance(v, int) and not name:
                return [], 'STORE_PRICES with a computed modifier'
            out.append(f'SetGlobal("{var}","GLOBAL",{0 if name else v})')
            if name:
                out.append(f'AddGlobals("{var}","{name}")')
        return out, None
    if code == 49:
        return field(ins, a, b, env, chunk)
    return None


def field(ins, f, v, env, chunk):
    """SET_FIELD of a creature's hit points or defense code -> as request."""
    who = C.obj_ref(ins.args[1], env, chunk)
    if not who or not isinstance(v, int):
        return None
    if f == F49_HP and v > 0:
        return [f'ChangeStat({who},0,{v},0)'], None                    # IE_HITPOINTS, set
    if f == F49_DEFENSE and v == 17:
        return [f'ActionOverride({who},ApplySpellRES("{DEF17}",Myself))'], None
    return None


def tint(colour, b, ins, chunk, ctx):
    """PALETTE_TINT (DSUN.EXE 0x8D95F): b // 10 * 6.4 units added to each channel whose digit in `colour` is set, b % 10 at
    a time, 90 - 10 * (b % 10) ms each. DS2 waits for the last step, so a script does too."""
    if not isinstance(colour, int) or not isinstance(b, int):
        return [], 'PALETTE_TINT with a computed colour'
    if b < 10:
        v, ticks = TINT_BACK, 0                 # nobody waits for the way back: it ends in steps that change nothing
    elif not colour:
        return [], ('PALETTE_TINT; no effect: colour 0 has no channel to add to'
                    + (', and speed 9 waits 0 ms a step' if b % 10 == 9 else ''))
    else:
        units = b // 10 * 640 // 100
        v, ticks = colour * 1000 + b, -(-(-(-units // (b % 10)) * (90 - 10 * (b % 10)) * 15) // 1000)
    # the slot is the statement's place among the chunk's tints: a run of them fills slots in its own order
    k = sum(1 for i in ctx.chunk(chunk).ins if i.name == 'REQUEST' and i.addr < ins.addr
            and C.static(i.args[0], {}, chunk) == 26) % TINT_SLOTS
    acts = [f'SetGlobal("{TINT}{k}","GLOBAL",{v})']
    if ticks and not getattr(ctx, 'in_dialog', False):
        acts.append(f'SmallWait({ticks})')
    return acts, None


def music_level(arg, level, env, chunk, ctx):
    if isinstance(level, int):
        return [f'SetGlobal("{MUSIC}","GLOBAL",{level})'], None
    rl = C.rand_linear(C._subst_rand(arg, env, chunk), env, chunk)
    if rl and rl[1] >= 0:
        return [f'SetGlobalRandom("{MUSIC}","GLOBAL",{rl[1]},{rl[1] + rl[0] - 1})'], None
    from translate import runtime
    got = runtime.store(MUSIC, arg, env, chunk, ctx)
    return (got[0], None) if got else ([], 'COMBAT_MUSIC_LEVEL with a computed level')


def shake_steps(amp_axis):
    """a of SHAKE (amplitude * 10 + axis) -> ScreenShake's x, y (DS pixels on 320x200; GemRB's view is about 2x)."""
    amp, axis = 2 * (amp_axis // 10), amp_axis % 10
    return (0, amp) if axis == 1 else (amp, 0) if axis == 2 else (amp, amp)


def fading_shake(ch, k, env, chunk):
    """The WHILE of GPL 24@0x0919 (gnum[1] times SHAKE(gnum[1] * 10 + gnum[2], lnum[4] steps), one weaker than the
    other) in a script -> its actions, None: another loop, or values only known at run time. SHAKE blocks in DS2;
    ScreenShake only starts one, so each waits for the one before (dialogs: core.merge_shakes)."""
    if C.GAME != 'ds2' or (chunk, ch.ins[k].addr) != (FADE_CHUNK, FADE_LOOP):
        return None
    n, axis, steps = (C.static(('var', t, i), env, chunk) for t, i in (('gnum', 1), ('gnum', 2), ('lnum', 4)))
    if not all(isinstance(v, int) and v > 0 for v in (n, axis, steps)):
        return None
    out = []
    for amp in range(n, 0, -1):
        x, y = shake_steps(amp * 10 + axis)
        out += [f'ScreenShake([{x}.{y}],{steps})', f'SmallWait({steps})']
    env[C.var_key(('var', 'gnum', 1), chunk)] = 0
    return out + [f'SetGlobal("{C.var_name("gnum", 1, chunk)}","GLOBAL",0)']


def area_blocks(area):
    """The blocks every DS2 area script carries: the battle song follows the combat music level, and a rolled shake."""
    rows = getattr(area, 'combat_rows', None)
    out = ''
    if rows:
        level = [('OR(2)', f'GlobalLT("{MUSIC}","GLOBAL",4)', f'Global("{MUSIC}","GLOBAL",8)'),
                 (f'GlobalGT("{MUSIC}","GLOBAL",3)', f'GlobalLT("{MUSIC}","GLOBAL",8)'),
                 (f'GlobalGT("{MUSIC}","GLOBAL",8)',)]
        out += '\n// REQUEST 52 (COMBAT_MUSIC_LEVEL): the battle song of this area\n'
        for k, (row, tests) in enumerate(zip(rows, level)):
            out += ('IF\n' + f'  !Global("{MUSIC_NOW}","MYAREA",{k})\n' + ''.join(f'  {t}\n' for t in tests) +
                    f'THEN\n  RESPONSE #100\n    SetMusic(3,{row})\n    SetGlobal("{MUSIC_NOW}","MYAREA",{k})\n'
                    '    Continue()\nEND\n\n')
    return out


def shake_blocks(text):
    """The area block that rolls the length of a rolled shake, for an area whose scripts ask for one."""
    out = ''
    for i, (a, lo, hi) in enumerate(ROLLED_SHAKES, 1):
        if f'SetGlobal("{SHAKE_VAR}","GLOBAL",{i})' not in text:
            continue
        x, y = shake_steps(a)
        out += f'\n// REQUEST 27 (SHAKE) for {lo}-{hi} steps\nIF\n  Global("{SHAKE_VAR}","GLOBAL",{i})\nTHEN\n'
        for n in range(lo, hi + 1):
            out += (f'  RESPONSE #1\n    SetGlobal("{SHAKE_VAR}","GLOBAL",0)\n    ScreenShake([{x}.{y}],{n})\n'
                    '    Continue()\n')
        out += 'END\n'
    return out


# GPL 149@0x07f9: the robber 60 takes all the party's money (gname[10]), or 10000 to 20000 of more than 32000, and puts
# it in the purse 900 he picks up; the purse falls when he dies. Here he carries the sum himself (IE_GOLD), which GemRB
# drops with his things (Inventory::DropItemAtLocation).
ROBBERY, ROBBER, ROBBERY_CAP, _LOOT = 149, '"DS60"', 32000, '_robbery'


def robbery_amount(value, env, chunk):
    """SET lnum[2] = gname[10] or a rolled sum in GPL 149: which of the two CHANGE_MONEY will take."""
    if C.GAME == 'ds2' and chunk == ROBBERY:
        if C.unwrap(value) == ('var', 'gname', C.REG_MONEY):
            env[_LOOT] = 'all'
        elif env.get(_LOOT):
            env.pop(_LOOT)


def robbery(env, chunk):
    """The actions of GPL 149@0x0817 CHANGE_MONEY(lnum[2] * -1), else None."""
    if C.GAME != 'ds2' or chunk != ROBBERY:
        return None
    if env.pop(_LOOT, None):
        return [f'ActionOverride({ROBBER},TakePartyGold({ROBBERY_CAP}))']
    name, tmp = C.var_name('lnum', 2, chunk), 'DSGOLD'
    return [f'SetGlobal("{tmp}","GLOBAL",0)', f'AddGlobals("{tmp}","{name}")',
            f'BitGlobal("{tmp}","GLOBAL",-1,3)', f'IncrementGlobal("{tmp}","GLOBAL",1)',
            f'GiveObjectGoldGlobal("{tmp}","GLOBAL",Myself)', f'GivePartyGoldGlobal("{tmp}","GLOBAL")',
            f'GiveObjectGoldGlobal("{name}","GLOBAL",{ROBBER})']
