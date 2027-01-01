"""Extra outdoor patrols and ambient actors. See .okf/gameplay/night-encounters.md."""
import struct
from pathlib import Path

from ie.formats import resref

DAY = sum(1 << i for i in range(5, 20))
NIGHT = DAY ^ 0xFFFFFF

# Clear search-map patches away from entrances and original actors. Keep
# centres >800 px apart: GetSpawnRadius only returns the first match.
RAMPAGERS = (171, 171)
SHADOWS = (153, 153)
TEMPLAR = (34, 195, 195)
SLAVERS = (124, 123, 123)
ELVES = (137, 138, 138)
WARRIORS = (406, 406)
POINTS = {
    'D1RG02': [(5832, 2286, NIGHT, RAMPAGERS)],
    'D1RG04': [(456, 4386, NIGHT, RAMPAGERS), (520, 2346, DAY, TEMPLAR)],
    'D1RG05': [(1608, 606, NIGHT, SHADOWS), (5128, 2166, DAY, SLAVERS)],
    'D1RG07': [(5640, 966, NIGHT, RAMPAGERS), (1736, 606, DAY, SLAVERS)],
    'D1RG08': [(5768, 4386, NIGHT, RAMPAGERS), (5768, 2046, DAY, TEMPLAR)],
    'D1RG09': [(5640, 606, NIGHT, SHADOWS), (2504, 4446, DAY, TEMPLAR)],
    'D1RG0A': [(3912, 4446, NIGHT, RAMPAGERS), (840, 606, DAY, SLAVERS)],
    'D1RG0F': [(4872, 4506, NIGHT, (170,))],
    'D1RG12': [(5064, 426, NIGHT, SHADOWS), (456, 3966, DAY, SLAVERS)],
    'D1RG14': [(5256, 4386, NIGHT, RAMPAGERS)],
    'D1RG1F': [(264, 366, NIGHT, SHADOWS)],
    'D1RG21': [(968, 306, NIGHT, RAMPAGERS)],
    'D1RG22': [(5896, 1026, NIGHT, SHADOWS)],
    'D1RG23': [(5640, 486, NIGHT, RAMPAGERS)],
    'D2RG01': [(4680, 4326, NIGHT, (418, 418)), (2568, 786, DAY, ELVES)],
    'D2RG32': [(5896, 666, NIGHT, (60, 299, 299))],
    'D2RG3B': [(2056, 186, NIGHT, WARRIORS), (5832, 4506, DAY, ELVES)],
    'D2RG41': [(2056, 4206, NIGHT, WARRIORS), (456, 4026, DAY, (198,))],
    'D2RG44': [(2760, 246, NIGHT, (523, 523))],
}


def templates(areas):
    return {oid for a in areas.values() for _, _, _, group in POINTS.get(a.name, ()) for oid in group}


def ref(mask, oid):
    return ('DAY' if mask == DAY else 'NGT') + str(oid)


def populate(area):
    name = area.name
    for x, y, mask, group in POINTS.get(name, ()):
        area.spawns.append(dict(name='Day patrol' if mask == DAY else 'Night hunt',
                                x=x, y=y, creatures=[ref(mask, i) for i in group], schedule=mask))
    # Three Gedron villagers stay up. Leave the two special serfs (including
    # the tavern keeper) and two of the twelve ordinary ones in place.
    serfs = 0
    for a in area.actors:
        if name == 'D1RG26' and a['oid'] == 66:
            serfs += 1
            if serfs <= 10:
                a['schedule'] = DAY
        if (a['name'] == 'Villager' and
                (name in ('D1RG03', 'D10305', 'D10306', 'D1RG0B', 'D1RG1F') or name.startswith('D10B'))
                or name == 'D1RG12' and a['name'] == 'Butterfly'
                or name == 'D2RG32' and a['name'] in ('Pedestrian', 'Citizen')):
            a['schedule'] = DAY


def leave(mask, guards):
    # Time(6) tests bit 5 (05:30 through 06:29), Time(0) tests bit 23.
    hours = [f'    Time({(i+1) % 24})' for i in range(24) if mask & (1 << i)]
    return '\n'.join(['IF', *guards, f'  OR({len(hours)})', *hours,
                      'THEN', '  RESPONSE #100', '    DestroySelf()', 'END', '', ''])


def scripts(src, game):
    folder = Path(src, 'baf')
    safe = ['  CombatCounter(0)', '  !Detect([PC])'] + [
        f'  !Range(Player{i},32)' for i in range(1, 7)]
    for script, depart in [('DAYEXIT', NIGHT), ('NGTEXIT', DAY)]:
        (folder / (script + '.baf')).write_text(leave(depart, safe), encoding='ascii', newline='\r\n')
    # These walkers come from CreateCreature, with no ARE actor record.
    # Keep the scripted caravan arrival pair (208/209) and quest crowds.
    area, walkers = (('D1RG1A', (206, 207, 211)) if game == 'ds1'
                     else ('D2RG32', (110, 111, 112, 113, 296, 297)))
    for oid in walkers:
        path = folder / f'DS{oid}.baf'
        if path.exists():
            prefix = leave(NIGHT, [f'  AreaCheck("{area}")'])
            path.write_text(prefix + path.read_text(encoding='utf8'), encoding='utf8', newline='\r\n')


def copies(game, override, strref):
    """After name resolution. Retain inventory, XP, difficulty and combat AI."""
    import rules
    for mask, oid in sorted({(m, i) for area, points in POINTS.items() if area[1] == game[-1]
                             for _, _, m, group in points for i in group}):
        source = Path(override, f'D1C{oid:05}.CRE')
        if not source.exists():  # partial build without this region
            continue
        b = bytearray(source.read_bytes())
        name = ref(mask, oid)
        b[0x248:0x258] = resref(name[:3] + 'EXIT') + bytes(8)
        b[0x260:0x268] = bytes(8)
        b[0x270] = 255
        b[0x274] = 0
        b[0x280:0x2A0] = name.encode('ascii').ljust(32, b'\0')
        b[0x2CC:0x2D4] = bytes(8)
        if game == 'ds2' and oid in ELVES:
            label = strref('Elven Leader' if oid == 137 else 'Elven Slaver')
            struct.pack_into('<II', b, 8, label, label)
            struct.pack_into('<I', b, 0x28, rules.pc_anim_id(3, oid == 137))
        Path(override, name + '.CRE').write_bytes(b)
