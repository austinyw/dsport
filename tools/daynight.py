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
region area takes the class of its main open map; the classes of unbuilt sub-areas wait for their rooms to open. Games 3-8 set the bits in their own area sources.
"""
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
    n = name.upper()
    return any(n in s for s in OUTDOOR.values())


def area_type(name: str, area_type: int) -> int:
    """The ARE area type of a DS1/DS2 area: outdoor + day/night on the outdoor ones, cleared on the rest.
    Other areas (games 3-8, test areas) keep theirs."""
    n = name.upper()
    if not (n.startswith('D1') or n.startswith('D2')):
        return area_type
    return (area_type | DAY_NIGHT) if is_outdoor(n) else (area_type & ~DAY_NIGHT)


def _selftest():
    assert area_type('D1RG03', F.AT_CITY) == F.AT_CITY | 3
    assert area_type('D1RG28', F.AT_CITY | 3) == F.AT_CITY
    assert area_type('D2RG38', 0x88) == 0x88 and area_type('D2RG01', 0x88) == 0x8B
    assert area_type('D23B07', 0x88) == 0x8B and area_type('D23B00', 0x88) == 0x88
    assert area_type('X3AR01', 0x83) == 0x83
    print('daynight selftest ok:', {g: len(s) for g, s in OUTDOOR.items()}, 'outdoor areas')


if __name__ == '__main__':
    _selftest()
