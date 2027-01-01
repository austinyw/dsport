"""Creatures that walk a round of their own may push past others (task ds1-palace-guards-stuck).

A DS no-orders handler (CREATE_NOORDERS_TRIGGER) sends its creature from point to point with GOXY, a MoveToPoint here.
GemRB lets an actor nudge a standing one aside only if the party controls it or it has the stat IE_NPCBUMP
(Actor::ValidTarget GA_CAN_BUMP); any other walker backs off and waits. Two of them face to face then wait for each
other for ever: DS1 palace guards 120 and 250 start in one group and stood at their post like that. So a creature whose
no-orders handler has two points or more gets the stat by a permanent effect in its CRE, when its script goes in. GemRB
bumps nobody during a fight, and a bumped creature steps back when its place is free again.

A creature that a dialog sends to the party (core.PARTY_POINT) gets it too (build_game.translate_game, task
ds1-item-30042-region-1d): its walk ends touching Player1, and its next walk stalled there, about 1 time in 10, until
the party moved away.

DS2's scheduled NPCs (translate/schedule.py) get it too: they come in and leave by the same gate, so one on its way out
met those on their way in and stood there until the next hour's order (task ds2-schedule-clock-rate).

The same applies to GOXY after a talk. With the party close around the speaker GemRB can find no path,
and walk_blocks has already cleared the order. For DS2's giant leader this also repeated the talk forever.
"""
import re

from translate import core, schedule

IE_NPCBUMP = 190
MOD_ABSOLUTE = 1

_POINT = re.compile(r'MoveToPoint\((\[\d+\.\d+\])\)')      # the creature's own walk, not an ActionOverride


def round_points(lines, oid):
    """The points the no-orders handlers of object `oid` walk it to: blocks on TN<oid>, or on TNOWN in the LOCALS of the
    one copy a talk registered (slave 129, task gap-trigger-one-copy), and their resume points PN<oid>_n."""
    handler = re.compile(rf'Global\("(TN{oid}|PN{oid}_\d+)","(GLOBAL|LOCALS)",[1-9]\d*\)|Global\("TNOWN","LOCALS",[1-9]\d*\)')
    points, mine, conditions = set(), False, False
    for line in lines:
        s = line.strip()
        if s == 'IF':
            mine, conditions = False, True
        elif s == 'THEN':
            conditions = False
        elif conditions:
            mine = mine or bool(handler.fullmatch(s))
        elif mine and (m := _POINT.fullmatch(s)):
            points.add(m.group(1))
    return points


def walks_round(lines, oid):
    return len(round_points(lines, oid)) > 1


def walks_schedule(lines, oid):
    """Is this the script of an NPC with a day schedule (schedule.leave_blocks)?"""
    return any(f'"{schedule.leave_var(oid)}"' in line for line in lines)


def walks_after_talk(points):
    """The PARTY_POINT and GOXY cases of bafbuild.walk_blocks, including computed destinations."""
    return any(x != core.TRANSFORM_X and (x, y) not in (core.FLEE_POINT, core.GO_POINT)
               and not isinstance(y, tuple)  # FETCH
               for x, y in points)


def let_bump(cre):
    """CRE bytes with IE_NPCBUMP set."""
    from ie import formats as F
    return F.add_effect(cre, F.eff_v1(F.FX_SET_STAT, 1, (MOD_ABSOLUTE << 16) | IE_NPCBUMP))
