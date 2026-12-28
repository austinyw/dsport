"""UI-mix art: every ICON of the game as a button (task art-ui-panels; in clay sockets since ui-hide-and-clay).

  DSI<id>.bam    ICON <id> as a BTN x BTN button (frames: 0 up, 1 pressed, 2 selected with a gold rim, 3 disabled).
                 ICONs from FRAMED on fill it, their own stone frame covered by a hide one (frame_ring); the others sit in
                 a clay socket (ui_kit.socket), which is also what the empty slot box ICON SLOT looks like. DS2 lacks the
                 action icons 6001/6003/6005/6010 (DSUIMix.HasIcon).

The panels, text buttons and the console's own icons are tools/ui_kit.py's.
Called by build_game.extract (Stage A, the art is the game's, so it is built, not committed).
Standalone: uimixui.py <game dir> <out dir>
"""
import os, sys
sys.path.insert(0, os.path.dirname(__file__))
from gff import GFF, game_file
import dsimg

BTN = 68                          # icon button size
SLOT, FRAMED = 11100, 10000       # the empty slot box ICON; ICONs from FRAMED carry a frame
RING = BTN * 2 // 16              # a framed 16x16 ICON's own frame is 2 px wide
GOLD = (251, 211, 69, 255)        # storeui.GOLD: the selected rim


def chunk(res, pal, kind, n):
    """-> RGBA image of chunk `kind` `n`, the right way up (dsimg.upright)."""
    return dsimg.decode_upright(res.get(kind, n), 0, kind).to_image(pal).convert('RGBA')


def frame_ring():
    """-> a BTN x BTN hide frame, RING px wide, open in the middle."""
    import ui_kit
    from PIL import Image
    ring = ui_kit.button_face(BTN, BTN)
    hole = BTN - 2 * RING
    well = Image.new('RGBA', (hole + 2, hole + 2))
    ui_kit.well(well, (0, 0, hole + 2, hole + 2))
    ring.paste(well, (RING - 1, RING - 1))
    ring.paste((0, 0, 0, 0), (RING, RING, RING + hole, RING + hole))
    return ring


def icon_face(res, pal, icon, slot_box, ring):
    """ICON `icon` as a BTN x BTN button face: a framed one fills it (a 16x16 one under `ring`), another sits in `slot_box`."""
    from PIL import Image
    if icon == SLOT:
        return slot_box.copy()
    im = chunk(res, pal, 'ICON', icon)
    if icon >= FRAMED:
        face = im.resize((BTN, BTN), Image.NEAREST)
        if im.width == 16 and 15 <= im.height <= 17:
            face.alpha_composite(ring)
        return face
    out = slot_box.copy()
    k = 3 if im.width * 3 <= BTN - 8 and im.height * 3 <= BTN - 8 else 2
    ic = im.resize((im.width * k, im.height * k), Image.NEAREST)
    out.alpha_composite(ic, ((BTN - ic.width) // 2, (BTN - ic.height) // 2))
    return out


def icon_frames(face):
    """-> [up, pressed, selected, disabled] (storeui's pressed/disabled looks, the gold selected rim)."""
    from PIL import ImageDraw
    from storeui import _disabled, _pressed
    sel = face.copy()
    d = ImageDraw.Draw(sel)
    for i in range(3):
        d.rectangle((i, i, BTN - 1 - i, BTN - 1 - i), outline=GOLD)
    return [face, _pressed(face), sel, _disabled(face)]


def art(game_dir, out_dir):
    """Write the icons of the game (DS1 or DS2) into out_dir; -> the resrefs written."""
    import ui_kit
    from storeui import _write_bam
    res = GFF(game_file(game_dir, 'RESOURCE.GFF'))
    pal = dsimg.palette(res.get('PAL ', 1000))
    written = []
    slot_box, ring = ui_kit.socket(BTN, BTN), frame_ring()
    for icon in sorted(res.types.get('ICON', {})):
        try:
            face = icon_face(res, pal, icon, slot_box, ring)
        except Exception as e:                        # an ICON that does not decode: skip it, say which
            print(f'uimixui: ICON {icon} skipped ({e})')
            continue
        _write_bam(os.path.join(out_dir, f'dsi{icon}.bam'), icon_frames(face))
        written.append(f'DSI{icon}')
    return written


if __name__ == '__main__':
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    os.makedirs(sys.argv[2], exist_ok=True)
    print(f'{len(art(sys.argv[1], sys.argv[2]))} icons -> {sys.argv[2]}')
