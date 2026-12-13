"""UI-mix art: the DS pieces the new in-game windows are built from (task art-ui-panels).

The chosen layout is mockup A, BG2 columns (tools/uimix_mockups.py, .okf/ideas/ui-mix.md): a menu
button column left, a portrait column right, the message log and the action bar in a bottom panel, plus
the journal, map, record and spellbook windows. Their sizes follow the screen (logical height 720-1440,
width = height x the desktop aspect, DSOptions), and GemRB 0.9.5 can neither scale nor tile a picture:
View::DrawBackground blits a background at the view's top-left, clipped to the view (View.cpp:239-247,
257-274). So a panel of any size is put together at run time (DSUIMix.Frame) from pieces written here:

  DSUS<k>.png    the stone panel (dialogui's panel, BMP 3007 / DS2 12003, nine-sliced at SCALE 3, rim RIM
                 px) without its right and bottom rims, BG_SIZES[k]; the window background, cut by the
                 window's own edge. DSUIMix takes the smallest (by area) that covers the window.
  DSUSRR.png     the right rim strip (top-right corner, then the rim): RIM x MAX_H, a button's background
  DSUSRB.png     the bottom rim strip (bottom-left corner, then the rim): MAX_W x RIM
  DSUSCBR.png    the bottom-right corner, RIM x RIM
  DSI<id>.bam    every ICON of the game as a BTN x BTN button (frames: 0 up, 1 pressed, 2 selected with a
                 DS gold rim, 3 disabled). ICONs from FRAMED on carry their own stone frame and are scaled to
                 fill it; the others sit in DS1's 34x34 slot box (ICON SLOT) at 3x, as in the mockups.
                 DS2 lacks the action icons 6001/6003/6005/6010; each UI task picks ids the game has.
  DSUPFRM.png    the portrait frame (BMP 12000): DS1's 48x47 inventory frame at 2x (96x94); DS2's 73x73 one
                 as is (it fits DS2's 72x72 faces; at 2x it would not fit the 150 px column)

Called by build_game.extract (Stage A, the art is the game's, so it is built, not committed).
Standalone: uimixui.py <game dir> <out dir>         the pieces
            uimixui.py --sheet <game dir> <pieces dir> <png>   a contact sheet (frame, rims, mockup icons)
"""
import os, sys
sys.path.insert(0, os.path.dirname(__file__))
from gff import GFF, game_file
import dsimg

SCALE = 3                         # dialogui.SCALE: the panel at 3x, like the dialog window
RIM = 24                          # dialogui.RIM (8) x SCALE: the stone's rim on screen
MAX_W, MAX_H = 3840, 1600         # the largest window: height 1440 at up to 2.67:1 (DSOptions.HEIGHTS)
# window backgrounds, smallest first (DSUIMix.BG_SIZES): a menu/portrait column, a bottom bar, a dialog-
# sized window, a large one, and the whole screen
BG_SIZES = ((400, MAX_H), (MAX_W, 400), (1024, 768), (1600, 1200), (MAX_W, MAX_H))
PREFIX = 'DSUS'                   # stone; DSUIMix.KITS
BTN = 68                          # icon button size (the mockups' slots)
SLOT, FRAMED = 11100, 10000       # uimix_mockups: the slot box ICON; ICONs from FRAMED carry a frame
RING_ICON, RING = 10100, 2        # the framed ICON whose ui3d render gives every framed ICON its stone ring (px)
PORT_FRAME = 12000                # BMP: DS1's 48x47 inventory portrait frame
GOLD = (251, 211, 69, 255)        # storeui.GOLD: the selected rim


def panel_pieces(panel):
    """The stone panel -> {name: image}: the window backgrounds, the right and bottom rim strips and the
    bottom-right corner. Every piece is cut from one nine-slice, so its tiles line up with the others'."""
    from dialogui import nine_slice
    big = nine_slice(panel, MAX_W + RIM, MAX_H + RIM, scale=SCALE)
    out = {f'{PREFIX}{k}': big.crop((0, 0, w, h)) for k, (w, h) in enumerate(BG_SIZES)}
    out[PREFIX + 'RR'] = big.crop((MAX_W, 0, MAX_W + RIM, MAX_H))
    out[PREFIX + 'RB'] = big.crop((0, MAX_H, MAX_W, MAX_H + RIM))
    out[PREFIX + 'CBR'] = big.crop((MAX_W, MAX_H, MAX_W + RIM, MAX_H + RIM))
    return out


def chunk(res, pal, kind, n):
    """-> RGBA image of chunk `kind` `n`, the right way up (dsimg.upright)."""
    return dsimg.decode_upright(res.get(kind, n), 0, kind).to_image(pal).convert('RGBA')


def stone_pieces(res, pal):
    """-> (slot_box, ring): the BTN x BTN slot box (ICON SLOT at 2x) and the stone ring of a framed ICON
    (RING_ICON's outer RING px at BTN, picture cleared), each the ui3d render (Lanczos from its 3x) when
    art/ui3d has one, else DS's pixels (nearest); None where the game lacks the ICON."""
    import ui3d
    from PIL import Image, ImageDraw
    have = res.types.get('ICON', {})
    slot_box = ring = None
    if SLOT in have:
        slot_box = ui3d.resample(ui3d.swap(res, f'ICON{SLOT}', chunk(res, pal, 'ICON', SLOT)), BTN // 34)
    if RING_ICON in have:
        src = ui3d.swap(res, f'ICON{RING_ICON}', chunk(res, pal, 'ICON', RING_ICON))
        ring = src.resize((BTN, BTN), Image.LANCZOS if src.info.get('prescale') else Image.NEAREST)
        r = BTN * RING // 16
        ImageDraw.Draw(ring).rectangle((r, r, BTN - 1 - r, BTN - 1 - r), fill=(0, 0, 0, 0))
    return slot_box, ring


def icon_face(res, pal, icon, slot_box, ring=None):
    """ICON `icon` as a BTN x BTN button face (uimix_mockups.Art.slot); a framed 16x16 ICON gets `ring` (the
    rendered stone ring, stone_pieces) over its own DS frame."""
    from PIL import Image
    im = chunk(res, pal, 'ICON', icon)
    if icon >= FRAMED or slot_box is None:
        face = im.resize((BTN, BTN), Image.NEAREST)
        if ring is not None and icon >= FRAMED and im.width == 16 and 15 <= im.height <= 17:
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
    """Write the UI-mix pieces of the game (DS1 or DS2) into out_dir; -> the resrefs written."""
    from PIL import Image
    from dialogui import panel_art
    from storeui import _write_bam
    res = GFF(game_file(game_dir, 'RESOURCE.GFF'))
    pal = dsimg.palette(res.get('PAL ', 1000))
    written = []
    for name, im in panel_pieces(panel_art(game_dir)).items():
        im.save(os.path.join(out_dir, name.lower() + '.png'))
        written.append(name)
    icons = sorted(res.types.get('ICON', {}))
    slot_box, ring = stone_pieces(res, pal)
    for icon in icons:
        try:
            face = icon_face(res, pal, icon, slot_box, ring)
        except Exception as e:                        # an ICON that does not decode: skip it, say which
            print(f'uimixui: ICON {icon} skipped ({e})')
            continue
        _write_bam(os.path.join(out_dir, f'dsi{icon}.bam'), icon_frames(face))
        written.append(f'DSI{icon}')
    if PORT_FRAME in res.types['BMP ']:
        import ui3d
        fr = chunk(res, pal, 'BMP ', PORT_FRAME)
        k = 2 if fr.width < 60 else 1                 # DS1's 48x47 at 2x (96x94); DS2's 73x73 as is (its 72x72 faces)
        # the 3D render if art/ui3d has one (ui3d-raw-pieces), Lanczos from its 3x; else DS's pixels, nearest
        ui3d.resample(ui3d.swap(res, PORT_FRAME, fr), k).save(os.path.join(out_dir, 'dsupfrm.png'))
        written.append('DSUPFRM')
    return written


def sheet(game_dir, pieces_dir, path, icons=(10105, 11105, 11102, 10100, 11103, 11104, 10103, 10102,
                                             6001, 10111, 6003, 6005, 3044, 10112, 6010)):
    """A contact sheet: a 600 x 300 frame assembled from the written pieces as DSUIMix.Frame does, each rim
    piece, the portrait frame, and the given icons in their four BAM frames (drawn from the game data by
    the functions the BAMs are written with; the menu and action icons of mockup A by default)."""
    from PIL import Image, ImageDraw
    load = lambda n: Image.open(os.path.join(pieces_dir, n.lower() + '.png')).convert('RGBA')
    res = GFF(game_file(game_dir, 'RESOURCE.GFF'))
    pal = dsimg.palette(res.get('PAL ', 1000))
    have = res.types.get('ICON', {})
    slot_box, ring = stone_pieces(res, pal)
    W = 1400
    out = Image.new('RGBA', (W, 1100), (40, 40, 48, 255))
    d = ImageDraw.Draw(out)
    # a framed 600 x 300 window, put together like DSUIMix.Frame
    w, h = 600, 300
    k = min((bw * bh, k) for k, (bw, bh) in enumerate(BG_SIZES) if bw >= w and bh >= h)[1]   # DSUIMix.Background
    win = load(f'{PREFIX}{k}').crop((0, 0, w, h))
    win.alpha_composite(load(PREFIX + 'RR').crop((0, 0, RIM, h - RIM)), (w - RIM, 0))
    win.alpha_composite(load(PREFIX + 'RB').crop((0, 0, w - RIM, RIM)), (0, h - RIM))
    win.alpha_composite(load(PREFIX + 'CBR'), (w - RIM, h - RIM))
    out.alpha_composite(win, (20, 40))
    d.text((20, 20), f'Frame 600x300 = {PREFIX}{k} + {PREFIX}RR + {PREFIX}RB + {PREFIX}CBR', fill='white')
    x, y = 660, 40
    for n in (PREFIX + 'RR', PREFIX + 'CBR', 'DSUPFRM', PREFIX + 'RB'):
        if not os.path.exists(os.path.join(pieces_dir, n.lower() + '.png')):
            continue
        full = load(n)
        im = full.crop((0, 0, min(full.width, W - 680), min(full.height, 300)))
        if x + im.width > W - 20:                     # the long bottom strip goes on its own line
            x, y = 660, 300
        out.alpha_composite(im, (x, y))
        d.text((x, y - 20), f'{n} {full.width}x{full.height}', fill='white')
        x += max(im.width, 150) + 30
    y = 380
    d.text((20, y), 'Icons DSI<id>: up, pressed, selected, disabled', fill='white')
    y += 24
    col = 0
    for n in icons:
        if n not in have or not os.path.exists(os.path.join(pieces_dir, f'dsi{n}.bam')):
            continue
        x0 = 20 + col * 340
        d.text((x0, y), f'DSI{n}', fill='white')
        for i, im in enumerate(icon_frames(icon_face(res, pal, n, slot_box, ring))):
            out.alpha_composite(im, (x0 + i * (BTN + 6), y + 16))
        col += 1
        if col == 4:
            col, y = 0, y + BTN + 40
    out.convert('RGB').save(path)
    return path


if __name__ == '__main__':
    if len(sys.argv) == 5 and sys.argv[1] == '--sheet':
        print(sheet(sys.argv[2], sys.argv[3], sys.argv[4]))
    elif len(sys.argv) == 3:
        os.makedirs(sys.argv[2], exist_ok=True)
        n = art(sys.argv[1], sys.argv[2])
        print(f'{len(n)} pieces -> {sys.argv[2]} ({sum(x.startswith("DSI") for x in n)} icons)')
    else:
        sys.exit(__doc__)
