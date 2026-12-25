"""DS2 special-defense codes that a script gives a creature (GPL SET / REQUEST 49 of field 19, combat +0xF).

The code picks the creature's immunities in DS2.EXE (.okf/reference/2e-dark-sun/monster-defenses.md "DS2 codes in
DS2.EXE"); actors.ds2_defenses puts those of its record into its CRE. A script that writes the byte casts
DSDF<old><new>: the difference between the two codes. GPL 96 and 91 give their fresh victims and slaves code 17 (immune
to psionics); GPL 21 turns the Lord Warrior's 13 into 13 | 16 = 29, past the table's 18 codes: no defense left.
"""
import os
import re

_SPELL = re.compile(r'"DSDF(\d\d)(\d\d)"')
CODES = 18
# resistance byte of the CRE -> the opcode that sets that resistance (param 2 = 1: to the value)
_OPCODES = {'RES_FIRE': 30, 'RES_COLD': 28, 'RES_ELEC': 29, 'RES_ACID': 27, 'RES_MFIRE': 84, 'RES_MCOLD': 85,
            'RES_SLASH': 86, 'RES_CRUSH': 87, 'RES_PIERCE': 88, 'RES_MISSILE': 89}


def spell(old, new):
    return f'DSDF{old:02d}{new:02d}'


def _defenses(code):
    import actors
    return actors.ds2_defenses({'special_def': code if code < CODES else 0})


def leftovers(old, new):
    """The CRE effects of code `old` that a change to `new` should end but no effect can: a protection of the CRE's own
    lasts for good."""
    return [b for b in _defenses(old)[1] if b not in _defenses(new)[1]]


def effects(old, new):
    """Spell feature blocks for a creature of code `old` that gets `new`."""
    from ie import formats as F
    (r0, fx0), (r1, fx1) = _defenses(old), _defenses(new)
    out = [F.eff_v1(op, r1.get(getattr(F, name), 0), 1, target=2) for name, op in _OPCODES.items()
           if r0.get(getattr(F, name), 0) != r1.get(getattr(F, name), 0)]
    for b in fx1:
        if b not in fx0:
            out.append(b[:2] + bytes([2]) + b[3:])          # target 2: the creature it is cast on
    return out


def write(bino, *script_dirs):
    """The spells that the scripts and dialogs in `script_dirs` cast -> their names."""
    import difficulty
    import readahead
    pairs = set()
    for d in script_dirs:
        if os.path.isdir(d):
            for _, t in readahead.texts([os.path.join(d, f) for f in os.listdir(d)], newline=None):
                pairs.update((int(a), int(b)) for a, b in _SPELL.findall(t))
    for old, new in sorted(pairs):
        with open(os.path.join(bino, spell(old, new) + '.SPL'), 'wb') as f:
            f.write(difficulty.write_spl(effects(old, new)))
    return [spell(*p) for p in sorted(pairs)]
