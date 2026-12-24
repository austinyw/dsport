"""Day/night for the converted games (task day-night-cycle, user 2026-12-18): the outdoor areas of DS1 and DS2.

The originals are always day. The port marks every outdoor area AT_OUTDOOR | AT_DAYNIGHT, so GemRB's
Game::GetGlobalTint darkens it on the game clock (dark red 21:00-22:59 and 02:00-03:59, dark blue 23:00-01:59);
indoor areas (buildings, caves, dungeons, tents) stay untinted. Stage B applies it when it writes each ARE
(areasrc._build_area_from_vals), by area name, so the Stage A sources need no rebuild.

AT_OUTDOOR alone would open the Rest button in GemRB (Game::CanPartyRest), so gemrb.ini sets
AreaVisitedVar = 1 (IWD's rule: outdoor is not enough to rest); AT_CAN_REST_INDOORS still decides, as before
(DS1: never, DS2: everywhere). AT_CITY stays on, so closed doors keep blocking walking as before.

Classified from each area's map picture (work/<game>/src/areas/<AREA>_mini.png, sheets in the task):
open desert, mesas, oases, forest, fields, village and city streets, the open-air arena are outdoor;
buildings, temples, caves, mines, dungeons, tents are indoor. DS2 region areas (D2RGxx) hold every
sub-map of their region but the open rooms (submaps.OPEN_ROOMS, built as sub-areas D2<rr><nn>), so a
region area takes the class of its main open map; the classes of unbuilt sub-areas wait for
their rooms to open. Games 3-8 set the bits in their own area sources.

Doors: AREImporter sets DOOR_TRANSPARENT on every door of an AT_OUTDOOR area each time it loads one, from a save
too, so the party saw the room behind a closed door. door_sight (end of Stage A: moving an area between the lists
needs one) gives each outdoor area's script a block that clears the flag again on the doors that block sight in DS.
"""
import os

from ie import formats as F

OUTDOOR = {
    'ds1': {f'D1RG{r}' for r in ('02 03 04 05 07 08 09 0A 0B 0F 12 14 1A 1F 21 22 23 26 2A').split()},
    'ds2': {f'D2RG{r}' for r in ('01 32 34 37 3B 41 42 44').split()}
           | {f'D2{s}' for s in ('0103 0104 0106 3400 3B07 4100 4101 4102 4103 4104 4106 4108 4109 '
                                 '4200 4203 4400 4401').split()},
}
# the borderline ones (indoor until the user says otherwise; task day-night-cycle "Open for the user")
BORDERLINE = {'D1RG0D': 'sand islets around a stone building', 'D1RG2B': 'walled ruin maze with plants',
              'D2RG3F': 'lava field (D23F00)', 'D2RG45': 'building with a mesa corner (D24500)',
              'D2RG32': 'city: streets among roofless buildings (outdoor)'}
DAY_NIGHT = F.AT_OUTDOOR | F.AT_DAYNIGHT


def is_outdoor(name: str) -> bool:
    from translate import submaps                         # a DS1 part (D1<rr><nn>) says it in its table
    n = name.upper()
    return any(n in s for s in OUTDOOR.values()) or n in submaps.outdoor_parts()


def area_type(name: str, area_type: int) -> int:
    """The ARE area type of a DS1/DS2 area: outdoor + day/night on the outdoor ones, cleared on the rest.
    Other areas (games 3-8, test areas) keep theirs."""
    n = name.upper()
    if not (n.startswith('D1') or n.startswith('D2')):
        return area_type
    return (area_type | DAY_NIGHT) if is_outdoor(n) else (area_type & ~DAY_NIGHT)


def sight_doors(area) -> list:
    """Names of the area's doors that block sight when closed: they have blocking cells and no DOOR_TRANSPARENT."""
    return [d['name'] for d in area.doors
            if not d['flags'] & F.DOOR_TRANSPARENT and (d.get('closed_ib') or d.get('open_ib'))]


def door_block(names) -> str:
    """The area script's first block: SetDoorFlag clears DOOR_TRANSPARENT and repaints the door's search cells.
    OnCreation is true when the area was loaded from its ARE, just when the importer set the flag (a master area that
    stayed loaded keeps its doors as they are). GemRB runs a new area's script on its first tick (Scriptable::
    TickScripting) and nothing explores before that tick, so the room behind is never uncovered. It has to come
    first: a block without Continue() or a waiting action before it would let a fog update in between."""
    acts = ''.join(f'    SetDoorFlag("{n}",{F.DOOR_TRANSPARENT},0)\n' for n in names)
    return ('// closed doors block sight outdoors too: GemRB makes them see-through on every load (daynight.door_sight)\n'
            f'IF\n  OnCreation()\nTHEN\n  RESPONSE #100\n{acts}    Continue()\nEND\n\n')


def door_sight(areas, src) -> int:
    """Stage A, once every area script is written: put door_block first in the script of each outdoor area with
    such doors. A sub-area that still names its region's script (the party never goes there) is left alone.
    Returns the number of doors."""
    n = 0
    for a in areas:
        names = sight_doors(a) if is_outdoor(a.name) else []
        if not names or (a.script and a.script != a.name):
            continue
        path = os.path.join(src, 'baf', a.name + '.baf')
        old = open(path, encoding='utf-8').read() if os.path.exists(path) else ''
        open(path, 'w', encoding='utf-8', newline='\n').write(door_block(names) + old)
        a.script = a.name
        n += len(names)
    return n


def _selftest():
    assert area_type('D1RG03', F.AT_CITY) == F.AT_CITY | 3
    assert area_type('D1RG28', F.AT_CITY | 3) == F.AT_CITY
    assert area_type('D2RG38', 0x88) == 0x88 and area_type('D2RG01', 0x88) == 0x8B
    assert area_type('D23B07', 0x88) == 0x8B and area_type('D23B00', 0x88) == 0x88
    assert area_type('X3AR01', 0x83) == 0x83
    a = F.Area('D2RG32', 64, 64)
    a.doors = [{'name': 'DR1', 'flags': 0, 'closed_ib': [(1, 1)]}, {'name': 'DR2', 'flags': 0},
               {'name': 'DR3', 'flags': F.DOOR_TRANSPARENT, 'closed_ib': [(1, 1)]}]
    assert sight_doors(a) == ['DR1'] and 'SetDoorFlag("DR1",512,0)' in door_block(['DR1'])
    print('daynight selftest ok:', {g: len(s) for g, s in OUTDOOR.items()}, 'outdoor areas')


if __name__ == '__main__':
    _selftest()
