"""Sight beyond GemRB's visual range (task get-los-visual-range).

DS sight tests (CREATE_INLOS/NOTINLOS_TRIGGER, GET_LOS) reach up to 20 cells and more, translated as See(X) +
Range(X, 3 per cell). GemRB's See also caps the distance at the Sender's IE_VISUALRANGE (CanSee, core
GameScript/GSUtils.cpp), 28 for every creature: about 9 cells. So a creature whose own script tests a longer sight
gets that stat raised by a permanent effect in its CRE (`widen`, called when the script goes into the CRE).

The stat is also how far a creature picks its combat targets and casts, so only a neutral one keeps it: DSDIFF, the
race script of every monster, applies RESET_SPL as soon as it is hostile or on the party's side (`reset_block`). The sight
handlers run for a creature that is not hostile only (bafbuild.dispatch_guard), so a hostile one needs no long sight.
"""
import os, re, struct

IE_VISUALRANGE = 147
DEFAULT = 28              # Scriptable::VOODOO_VISUAL_RANGE outside PST, in Range units (3 per DS cell)
MARGIN = 2                # Range(X, r) is true up to r + 1 on the search map's grid, See measures pixels
MAX = 255                 # GemRB's maximum of the stat
RESET_SPL = 'DSSIGHT0'
MOD_ABSOLUTE = 1

_SEE = re.compile(r'!?See\(([^()]*)\)')
_RANGE = re.compile(r'!?Range\(([^(),]*),(\d+)\)')


def reach(lines):
    """The longest r of a Range(X,r) that stands beside a See(X) in one block's conditions, 0 if none."""
    best, see, ranges = 0, set(), []
    for line in lines:
        s = line.strip()
        if s == 'IF':
            see, ranges = set(), []
        elif s == 'THEN':
            best = max([best] + [r for x, r in ranges if x in see])
        elif m := _SEE.fullmatch(s):
            see.add(m.group(1))
        elif m := _RANGE.fullmatch(s):
            ranges.append((m.group(1), int(m.group(2))))
    return best


def visual_range(lines):
    """The IE_VISUALRANGE a creature with this script needs, None if the default covers it."""
    r = reach(lines)
    return min(r + MARGIN, MAX) if r >= DEFAULT else None


def _effect(value):
    from ie import formats as F
    return F.eff_v1(F.FX_SET_STAT, value, (MOD_ABSOLUTE << 16) | IE_VISUALRANGE)


def widen(cre, value):
    """CRE bytes with one more effect: the visual range set to `value`. The effect list moves to the end of the
    file, so no other offset changes."""
    b = bytearray(cre)
    off, n = struct.unpack_from('<II', b, 0x2C4)
    assert not n or b[0x33] == 0, 'EFF v1 effect blocks expected'
    old = bytes(b[off:off + 0x30 * n])
    b[0x33] = 0
    struct.pack_into('<II', b, 0x2C4, len(b), n + 1)
    return bytes(b + old + _effect(value))


def reset_block():
    """(triggers, actions) of the DSDIFF block that gives a hostile or allied creature its normal sight back."""
    return (['!Allegiance(Myself,NEUTRAL)', f'CheckStatGT(Myself,{DEFAULT},{IE_VISUALRANGE})'],
            [f'ApplySpellRES("{RESET_SPL}",Myself)', 'Continue()'])


def write(bino):
    import difficulty
    from ie import formats as F
    with open(os.path.join(bino, RESET_SPL + '.SPL'), 'wb') as f:
        f.write(difficulty.write_spl([difficulty.fx(F.FX_SET_STAT, DEFAULT, (MOD_ABSOLUTE << 16) | IE_VISUALRANGE)]))
