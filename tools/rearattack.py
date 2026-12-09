"""Rear-attack stand-in: +2 to hit against a target that is busy attacking someone else (task combat-flank-backstab).

The 2e rear attack (+2 to hit, PHB p181) needs the defender's facing, which stock GemRB's to-hit ignores (no
upstream PR, user 2026-12-08). The stand-in: an attacker whose target is attacking someone other than the attacker
gets +2 to hit. The shield part of the rule (a rear attack ignores the shield) is not done: no opcode drops only
the shield AC, and only for one attacker.

"Busy" from the attacker A's side, with T = LastTargetedBy(A) (A's target) and X = LastTargetedBy(T) (T's target;
GemRB's objects.LastTarget, core/GameScript/Matching.cpp:534): T and X exist and live, T is not immune to backstab
(stat IE_DISABLEBACKSTAB 175, set by opcode 0x124 Protection:Backstab: a creature with no back has no rear either),
and X is not A.

Two routes, because a script response cancels the current action (GameScript::Update calls Stop() for the first
block that matches while the actor is busy, core/GameScript/GameScript.cpp:1919), which for a PC would drop the
player's attack order:
- Party (gemrb/GUIScripts/darksun/DSRearAttack.py): a GUIScript timer tests each PC with GemRB.EvaluateString and
  applies or removes a ToHitModifier effect (source DSREAR). "X is not PCn" is !IsPlayerNumber(X, n) (trigger.ids
  0x40E9, tools/gen_ids.py), which does not depend on the Sender.
- Monsters and allies (DSDIFF, the race-slot script of every non-party creature, tools/difficulty.py; not DSCOMBAT,
  which a creature's own object script can pre-empt, e.g. Chaero DS41): one block on top, at most once every TIMER
  seconds. "X is not
  me" is !Range(X,0): Range is the squared search-map distance <= (0 + 1)^2 (DiffMode 0 = LESS_OR_EQUALS,
  core/GameScript/Triggers.cpp:1556, includes/ie_types.h:146), which only the creature itself meets. It removes
  the old bonus (DSREAR0, opcode 321) and applies DSREAR (opcode 54 +2 for DURATION seconds), so the bonus never
  stacks and lapses at most DURATION seconds after the target turns to the attacker. Party members skip it.

Stage A writes DSREAR.SPL and DSREAR0.SPL into bin/override (build_game.py).
"""
import os, struct

BONUS = 2
SPELL, REMOVE = 'DSREAR', 'DSREAR0'
VAR_TIMER = 'DSREARTM'
TIMER = 3          # seconds between re-checks in DSDIFF
DURATION = 4       # seconds the DSDIFF bonus lasts (one more than TIMER: no gap while the target stays busy)
STATE_DEAD = 0x800
STAT_DISABLEBACKSTAB = 175
FX_TOHIT, FX_REMOVE_BY_RES = 54, 321
TIMING_DURATION = 0

TARGET = 'LastTargetedBy(Myself)'
TARGETS_TARGET = f'LastTargetedBy({TARGET})'


def write_spl(fx_blocks) -> bytes:
    """SPL V1: one extended header (innate, target living actor) with the given 0x30-byte feature blocks."""
    import difficulty
    return difficulty.write_spl(fx_blocks)


def fx(opcode, p1=0, p2=0, timing=1, duration=0, res=''):
    """SPL feature block (0x30 bytes): target self, 100% probability."""
    return struct.pack('<HBBIIBBIBB8sIIIII', opcode, 1, 0, p1 & 0xFFFFFFFF, p2, timing, 0, duration, 100, 0,
                       res.encode('ascii').ljust(8, b'\0'), 0, 0, 0, 0, 0)


def busy_triggers(me_not_target):
    """Triggers (one per line) for 'my target is busy attacking someone else'; me_not_target: the 'X is not me'
    test on TARGETS_TARGET."""
    return [f'Exists({TARGET})', f'!StateCheck({TARGET},{STATE_DEAD})',
            f'!CheckStatGT({TARGET},0,{STAT_DISABLEBACKSTAB})',
            f'Exists({TARGETS_TARGET})', f'!StateCheck({TARGETS_TARGET},{STATE_DEAD})', me_not_target]


def monster_block():
    """(triggers, actions) of DSDIFF's first block."""
    trig = ['!InParty(Myself)', f'!GlobalTimerNotExpired("{VAR_TIMER}","LOCALS")'] + \
        busy_triggers(f'!Range({TARGETS_TARGET},0)')
    acts = [f'SetGlobalTimer("{VAR_TIMER}","LOCALS",{TIMER})', f'ApplySpellRES("{REMOVE}",Myself)',
            f'ApplySpellRES("{SPELL}",Myself)', 'Continue()']
    return trig, acts


def write(bino):
    open(os.path.join(bino, SPELL + '.SPL'), 'wb').write(
        write_spl([fx(FX_TOHIT, BONUS, 0, TIMING_DURATION, DURATION)]))
    open(os.path.join(bino, REMOVE + '.SPL'), 'wb').write(
        write_spl([fx(FX_REMOVE_BY_RES, 0, 0, 1, 0, SPELL)]))


def selftest():
    import tempfile
    trig, acts = monster_block()
    assert trig[0] == '!InParty(Myself)' and acts[-1] == 'Continue()'
    assert acts.index(f'ApplySpellRES("{REMOVE}",Myself)') < acts.index(f'ApplySpellRES("{SPELL}",Myself)')
    assert DURATION > TIMER
    with tempfile.TemporaryDirectory() as d:
        write(d)
        b = open(os.path.join(d, SPELL + '.SPL'), 'rb').read()
        op, _t, _p, p1, _p2, timing, _r, dur = struct.unpack_from('<HBBIIBBI', b, 0x72 + 0x28)
        assert (op, p1, timing, dur) == (FX_TOHIT, BONUS, TIMING_DURATION, DURATION), (op, p1, timing, dur)
        b = open(os.path.join(d, REMOVE + '.SPL'), 'rb').read()
        op = struct.unpack_from('<H', b, 0x72 + 0x28)[0]
        res = b[0x72 + 0x28 + 0x14:0x72 + 0x28 + 0x1C].rstrip(b'\0').decode()
        assert (op, res) == (FX_REMOVE_BY_RES, SPELL), (op, res)
    print('rearattack selftest ok')


if __name__ == '__main__':
    selftest()
