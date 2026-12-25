"""The DS object id of a creature, readable by a script (task gpl-sites-items-fields).

GPL reads the id of whatever object a register holds (`NAMETONUM(gname[12])`, `obj_special(0x2C).0`, DS1 `.72`). No IE
action or trigger gives a name or an id as a number, but GetStat reads a stat, so every converted creature carries its
id in one: a permanent effect in its CRE (`effect`) sets STAT, on each copy of it too. GemRB saves the effect with
the creature. A script that gives a creature another id (`obj.72 = name(-N)`) also casts STAMP N on it (`stamp`,
actions.rename_actions): that effect joins the queue behind the CRE's, so it wins.

STAT is 179, IE_SCRIPTINGSTATE24: nothing in GemRB's core, its opcodes or the port's spells, items and GUIScripts uses
it, and Actor's maximum_values has 0 for it (no limit; most scripting states stop at 255).

What has no such effect reads 0: party members made in character generation, containers, doors, info points, and
creatures already met in a save made before this build. translate/runtime.py's `ident` refuses the first four.
"""
import os
import re

STAT = 179
MOD_ABSOLUTE = 1
_STAMP = re.compile(r'"DSI(\d{5})"')


def effect(oid):
    """EFF v1 block for the CRE of object `oid`."""
    from ie import formats as F
    return F.eff_v1(F.FX_SET_STAT, oid, (MOD_ABSOLUTE << 16) | STAT)


def stamp(oid):
    """The SPL that gives its target the id `oid`."""
    return f'DSI{oid:05d}'


def write(bino, *script_dirs):
    """The stamps that the scripts and dialogs in `script_dirs` cast -> their ids."""
    import difficulty
    import readahead
    from ie import formats as F
    ids = set()
    for d in script_dirs:
        if os.path.isdir(d):
            for _, t in readahead.texts([os.path.join(d, f) for f in os.listdir(d)], newline=None):
                ids.update(map(int, _STAMP.findall(t)))
    for oid in sorted(ids):
        with open(os.path.join(bino, stamp(oid) + '.SPL'), 'wb') as f:
            # target 2: the creature it is cast on (1 is the caster)
            f.write(difficulty.write_spl([F.eff_v1(F.FX_SET_STAT, oid, (MOD_ABSOLUTE << 16) | STAT, target=2)]))
    return sorted(ids)
