"""DS2 build: the tables DSImportParty.py converts a DS1 party with (task ds2-import-ds1-party).

  dsd1item.2da   DS1 item (DI<id>) -> DS2 item, from DS2's own ITEMS.BIN (what CHARTRAN.EXE reads): u16 pairs
                 (DS1 object id, DS2 object id). A DS1 item without a row becomes its value in money, as CHARTRAN
                 does for an id not in the file and for a DS2 id that OBJEX.GFF lacks.
  dsd1spel.2da   DS1 spell (DSSP<SPIN id>) -> the DS2 spell of the same name; no row = DS2 lacks it.
"""
import os, struct
import spells
from gff import game_file

# DS1 wizard SPIN 1-69 -> DS2. CHARTRAN.EXE's own table (unpacked image 0xF4E8, 0-based) is the same but for two
# slips: it drops Minor Malison (35) and Lower Resistance (65), which DS2 has, instead of Monster Summoning I (36)
# and III (66), which DS2 lacks, and turns those two into Minor Malison and Lower Resistance. The port goes by name.
WIZARD = {i: i for i in (*range(1, 36), *range(53, 66))}
WIZARD.update({i: i - 1 for i in (*range(37, 43), 51, 52, 67, 68, 69)})
WIZARD.update({i: i - 2 for i in range(44, 50)})
# DS1 priest SPIN 70-138 -> DS2 by name (CHARTRAN carries no priest spells: a DS2 priest knows them by level).
# 91-94, Conjure Lesser Elemental, are not in DS2.
PRIEST = dict(zip((*range(70, 91), *range(95, 139)), (
    116, 117, 118, 119, 120, 121, 122, 123, 124, 125, 127, 128, 130, 132, 133, 134, 135, 137, 139, 140, 142,
    147, 148, 149, 150, 151, 153, 154, 156, 157, 158, 159, 160, 165, 166, 167, 168, 169, 170, 171, 172, 173, 174,
    175, 176, 179, 180, 181, 183, 184, 190, 191, 192, 193, 195, 196, 197, 198, 199, 200, 201, 203, 204, 205, 208)))
assert len(PRIEST) == 65 and PRIEST[138] == 208
SPELLS = {**WIZARD, **PRIEST}


def _write(path, col, rows):
    lines = ['2DA V1.0', '*', ' ' * 10 + col] + [f'{a:<10}{b}' for a, b in rows]
    open(path, 'w', encoding='utf-8', newline='\n').write('\n'.join(lines) + '\n')


def item_map(ds2_dir):
    """{DS1 object id: DS2 object id} of ITEMS.BIN ({} without the file). CHARTRAN takes an id's first pair."""
    path = game_file(ds2_dir, 'ITEMS.BIN')
    if not os.path.exists(path):
        return {}
    out = {}
    for a, b in struct.iter_unpack('<HH', open(path, 'rb').read()):
        out.setdefault(a, b)
    return out


def write(out_dir, ds2_dir, itms):
    """itms: {DS2 object id: ITM resref} of the converted items (items.convert). -> (item rows, spell rows)."""
    rows = [(f'DI{a:05d}', itms[b]) for a, b in sorted(item_map(ds2_dir).items()) if b in itms]
    _write(os.path.join(out_dir, 'dsd1item.2da'), 'ITM', rows)
    _write(os.path.join(out_dir, 'dsd1spel.2da'), 'SPL',
           [(spells.resref(a), spells.resref(b)) for a, b in sorted(SPELLS.items())])
    return len(rows), len(SPELLS)
