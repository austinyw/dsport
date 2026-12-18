"""Dark Sun dialog window art -> GemRB message window backgrounds (task dialog-window-look).

Dark Sun draws its dialog in WIND 3007 over BMP 3007 (RESOURCE.GFF, palette PAL 1000): a 320x58
stone panel with a dark bevelled rim and rounded corners at rows 142-199 of a 320x200 frame
(index 0 = transparent). The original shows two such panels: the speaker's portrait and words at the
top of the screen, "WHAT DO YOU SAY?" and the replies at the bottom.

GemRB writes the speaker's words, the portrait and the replies into one TextArea (MsgSys), so we use
one panel at the bottom of the screen: the panel is scaled by SCALE (nearest neighbour, like the font)
and nine-sliced to each size the message window takes (DSDialogUI.py): corners and rim come from the
art, edges and centre are tiled. GemRB reads PNG for MOS.

Called by build_game.extract (Stage A); standalone: dialogui.py <game dir> <out dir>
"""
import os, sys
sys.path.insert(0, os.path.dirname(__file__))
from gff import GFF, game_file
import dsimg
import ui3d

BMP, TOP, ROWS = 3007, 0, 58        # the panel inside BMP 3007 (rows 0-57 upright; 142 was the upside-down row)
# (BMP, top row) of the 320x58 panel per game: DS2's RESOURCE.GFF has no BMP 3007; its grey stone panel is
# BMP 12003, rows 0-57 of a 320x200 frame (ds2-ui-art-rules). panel_art takes the first one the game has.
# Rows count from the top of the upright image (dsimg.decode_upright, image-orientation-by-encoding).
PANELS = ((BMP, TOP), (12003, 0))
# Rows (start, end) of the panel that nine_slice repeats for the centre and the left/right rims, per panel
# BMP; default: all between the rims. DS2's 12003 shades from about 130 (row 8) down to 102 (row 49) while
# DS1's 3007 is flat, so its full band tiled as light lines every 126 px (task ds2-stone-seam); rows
# 19-44 are flat (119-122).
CENTRE_ROWS = {12003: (19, 44)}
# Rows (start, end) the left/right rims repeat, per panel BMP; default: CENTRE_ROWS. 12003's left rim goes on
# shading through rows 19-43 (132 -> 102), a +28 step at every repeat; its rows 26-36 are flat (117-126).
RIM_ROWS = {12003: (26, 37)}
# The 98x32 stone button face (store, start menu): DS1 BMP 5016, DS2 BMP 19003 (the same art)
BUTTONS = (5016, 19003)
SCALE = 3                           # 320x200 -> 960 px, the font uses 2 (fonts.SCALE)
RIM = 8                             # unscaled corner/rim size kept as is by the nine-slice
# The message window's heights (closed, dialog open), see DSDialogUI.SIZES. GemRB blits a window
# background unscaled, so there is one panel per screen width: DSP<w> and DSPD<w> (task widescreen);
# DSDialogUI takes the widest that fits the screen and centres it.
HEIGHTS = {'DSP': 156, 'DSPD': 300}
WIDTHS = (1024, 1280, 1366, 1600, 1920, 2560)
SIZES = {f'{p}{w}': (w, h) for p, h in HEIGHTS.items() for w in WIDTHS}
CONT_BAM, CONT_BTN = 'DSDLGBTN', (196, 44)   # the continue/end button (DSDialogUI.CONT_BTN)


def panel_art(game_dir):
    """-> RGBA PIL image of the 320x58 panel (DS1 or DS2, see PANELS)."""
    res = GFF(game_file(game_dir, 'RESOURCE.GFF'))
    pal = dsimg.palette(res.get('PAL ', 1000))
    bmp, top = next((b, t) for b, t in PANELS if b in res.types['BMP '])
    im = dsimg.decode_upright(res.get('BMP ', bmp)).to_image(pal).convert('RGBA')
    im = im.crop((0, top, im.width, top + ROWS))
    if bmp in CENTRE_ROWS:
        im.info['centre_rows'] = CENTRE_ROWS[bmp]   # read by nine_slice
    if bmp in RIM_ROWS:
        im.info['rim_rows'] = RIM_ROWS[bmp]
    return ui3d.swap(res, bmp, im)         # the 3D render if art/ui3d has one (ui3d-panels)


def button_bmp(res):
    """-> the id of the game's stone button face (BUTTONS) in RESOURCE.GFF `res`."""
    return next(b for b in BUTTONS if b in res.types['BMP '])


def nine_slice(art, w, h, scale=SCALE, rim=RIM):
    """-> a w x h RGBA image: `art` scaled, its corners kept, its rims and centre tiled. The centre and the
    left/right rims repeat the art's rows art.info['centre_rows'] (unscaled) if set (CENTRE_ROWS), the rims
    art.info['rim_rows'] if set (RIM_ROWS)."""
    from PIL import Image
    rows = art.info.get('centre_rows')
    rim_rows = art.info.get('rim_rows', rows)
    if art.info.get('prescale'):        # a render tiles mirrored (below): no shading step to avoid, so all rows
        rows = rim_rows = None
    a = ui3d.resample(art, scale)        # nearest; a 3D render (ui3d.swap) Lanczos from its 3x
    b = rim * scale
    aw, ah = a.size
    out = Image.new('RGBA', (w, h), (0, 0, 0, 0))
    # A 3D render's texture does not wrap: every other tile is mirrored, so tiles meet without a seam (ui3d-panels)
    mirror = bool(art.info.get('prescale'))

    def tile(src, x0, y0, x1, y1):
        """Fill out[x0:x1, y0:y1] with src repeated (mirrored every other tile if `mirror`)."""
        sw, sh = src.size
        for j, y in enumerate(range(y0, y1, sh)):
            for i, x in enumerate(range(x0, x1, sw)):
                s = src
                if mirror and i % 2:
                    s = s.transpose(Image.FLIP_LEFT_RIGHT)
                if mirror and j % 2:
                    s = s.transpose(Image.FLIP_TOP_BOTTOM)
                out.paste(s.crop((0, 0, min(sw, x1 - x), min(sh, y1 - y))), (x, y))

    cx0, cy0, cx1, cy1 = b, b, aw - b, ah - b           # centre of the art
    ty0, ty1 = (rows[0] * scale, rows[1] * scale) if rows else (cy0, cy1)   # the rows tiled down
    field = art.info.get('field')       # a render's stone field (ui3d.FIELDS): the whole centre in one piece
    if field:
        fd = Image.open(field).convert('RGBA')
        if scale != art.info['prescale']:
            fd = fd.resize((fd.width * scale // art.info['prescale'], fd.height * scale // art.info['prescale']),
                           Image.LANCZOS)
        field = fd if fd.width >= w - 2 * b and fd.height >= h - 2 * b else None
    if field:
        out.paste(field.crop((0, 0, w - 2 * b, h - 2 * b)), (b, b))
    else:
        tile(a.crop((cx0, ty0, cx1, ty1)), b, b, w - b, h - b)
    tile(a.crop((cx0, 0, cx1, b)), b, 0, w - b, b)                 # top rim
    tile(a.crop((cx0, cy1, cx1, ah)), b, h - b, w - b, h)          # bottom rim
    ry0, ry1 = (rim_rows[0] * scale, rim_rows[1] * scale) if rim_rows else (cy0, cy1)
    tile(a.crop((0, ry0, b, ry1)), 0, b, b, h - b)                 # left rim
    tile(a.crop((cx1, ry0, aw, ry1)), w - b, b, w, h - b)          # right rim
    for sx, sy, dx, dy in ((0, 0, 0, 0), (cx1, 0, w - b, 0), (0, cy1, 0, h - b), (cx1, cy1, w - b, h - b)):
        out.paste(a.crop((sx, sy, sx + b, sy + b)), (dx, dy))
    return out


# The paper and bone window frames (task ui-ds2-frame-art, ds2-captures "Window frames"), RESOURCE.GFF
# BMP ids, palette PAL 1000, index 0 transparent. Both games ship the same ids; DS1's paper is pinker.
#   15000 111x87 paper with a rule and a button box (DS2 item pop-up, capture 019); 15001 110x67 plain
#   paper; 15002 145x87 paper; 17000 189x117 rolled scroll with knobs (unused by DS1's decree: CINE BMA 9); 13008 137x85
#   lashed-bone frame round a 3 x 2 slot grid (DS2 loot window, capture 018); 12001 320x200 frame
#   holding the full-width torn note sheet (capture 020), DS2 only.
# Pieces for windows of any size, per game ('ds1' if the GFF has BMP 3007, else 'ds2'): rims (left,
# top, right, bottom) in unscaled pixels, kept clear of the slots; optional boxes replacing the cut
# pieces. The bone frame's bars stick out top right and bottom left in both games (DS1's looked the other way
# only while its RLE frames were decoded upside down; image-orientation-by-encoding), with slightly different
# art per game, so its left/right edges come from a clean stretch of pole (the rims' strips cross bar ends)
# and its fill from the grey between the left pole and the first slot. DS1's numbers are its old ones
# mirrored in the 85-row image (the same pixels, now upright).
FRAMES = {
    'DSPAP': (15001, {'ds1': ((12, 12, 12, 12), {}), 'ds2': ((12, 12, 12, 12), {})}),
    'DSBON': (13008, {
        'ds1': ((35, 24, 37, 20), {'L': (0, 29, 35, 59), 'R': (100, 29, 137, 59), 'C': (28, 27, 36, 63)}),
        'ds2': ((35, 22, 37, 19), {'L': (0, 26, 35, 60), 'R': (100, 26, 137, 60), 'C': (28, 24, 36, 64)})}),
}
WHOLE = {'DSBONE': 13008, 'DSSCROL': 17000, 'DSPAPI': 15000, 'DSNOTE': 12001}   # written whole
PIECES = ('TL', 'T', 'TR', 'L', 'C', 'R', 'BL', 'B', 'BR')


def bmp_art(res, pal, bmp):
    """-> RGBA image of BMP `bmp`, cropped to its opaque box (12001 is a sheet inside a 320x200 frame)."""
    im = dsimg.decode_upright(res.get('BMP ', bmp)).to_image(pal).convert('RGBA')
    return ui3d.swap(res, bmp, im.crop(im.split()[3].getbbox()))


def frame_pieces(art, rims, boxes=None, f=1):
    """-> {piece: image} for PIECES: corners, edges between them, fill; `boxes` {piece: box} replaces
    the cut piece with another crop of the art (an edge or fill tile). `art` at f x its DS size (a 3D render):
    rims and boxes (DS pixels) are multiplied by f."""
    l, t, r, b = (v * f for v in rims)
    w, h = art.size
    xs, ys = (0, l, w - r, w), (0, t, h - b, h)
    out = {}
    for k, name in enumerate(PIECES):
        i, j = k % 3, k // 3
        box = (boxes or {}).get(name)
        out[name] = art.crop(tuple(v * f for v in box) if box else (xs[i], ys[j], xs[i + 1], ys[j + 1]))
    return out


def assemble(pieces, w, h):
    """-> a w x h RGBA window built from frame_pieces (edges and fill tiled), unscaled pixels."""
    from PIL import Image
    p = pieces
    l, t = p['TL'].size
    r, b = p['BR'].size
    out = Image.new('RGBA', (w, h), (0, 0, 0, 0))

    def tile(src, x0, y0, x1, y1):
        sw, sh = src.size
        for y in range(y0, y1, sh):
            for x in range(x0, x1, sw):
                out.alpha_composite(src.crop((0, 0, min(sw, x1 - x), min(sh, y1 - y))), (x, y))
    tile(p['C'], l, t, w - r, h - b)
    tile(p['T'], l, 0, w - r, t)
    tile(p['B'], l, h - b, w - r, h)
    tile(p['L'], 0, t, l, h - b)
    tile(p['R'], w - r, t, w, h - b)
    for name, xy in (('TL', (0, 0)), ('TR', (w - r, 0)), ('BL', (0, h - b)), ('BR', (w - r, h - b))):
        out.alpha_composite(p[name], xy)
    return out


def frames(game_dir, out_dir, scale=SCALE):
    """Write the paper/bone frames as <prefix><piece>.png (DSPAPTL ...) and WHOLE images, scaled by
    `scale` (nearest neighbour, like the dialog panel). Ids the game lacks are skipped -> written refs."""
    from PIL import Image
    res = GFF(game_file(game_dir, 'RESOURCE.GFF'))
    pal = dsimg.palette(res.get('PAL ', 1000))
    have = res.types['BMP ']
    def up(im, k=1):                  # k: the piece is a 3D render at k x (ui3d.swap)
        size = (im.width * scale // k, im.height * scale // k)
        return im if size == im.size else im.resize(size, Image.NEAREST if k == 1 else Image.LANCZOS)
    game = 'ds1' if BMP in have else 'ds2'
    written = []
    scaled = {}                       # prefix -> {piece: image at `scale`}, for loot_window
    for prefix, (bmp, per_game) in FRAMES.items():
        if bmp in have:
            art = bmp_art(res, pal, bmp)
            k = art.info.get('prescale', 1)
            for name, im in frame_pieces(art, *per_game[game], f=k).items():
                scaled.setdefault(prefix, {})[name] = up(im, k)
                scaled[prefix][name].save(os.path.join(out_dir, (prefix + name).lower() + '.png'))
                written.append(prefix + name)
    whole = {}
    for ref, bmp in WHOLE.items():
        if bmp in have:
            art = bmp_art(res, pal, bmp)
            whole[ref] = up(art, art.info.get('prescale', 1))
            whole[ref].save(os.path.join(out_dir, ref.lower() + '.png'))
            written.append(ref)
    if scale == SCALE and 'DSBONE' in whole and 'DSBON' in scaled:
        loot_window(whole['DSBONE'], scaled['DSBON'], game).save(os.path.join(out_dir, LOOT_REF.lower() + '.png'))
        written.append(LOOT_REF)
    if scale == SCALE and 'DSPAP' in scaled:
        assemble(scaled['DSPAP'], *ITEM_INFO_SIZE).save(os.path.join(out_dir, ITEM_INFO_REF.lower() + '.png'))
        written.append(ITEM_INFO_REF)
        assemble(scaled['DSPAP'], *INV_PAPER_FRAME[2:]).save(os.path.join(out_dir, INV_PAPER_REF.lower() + '.png'))
        written.append(INV_PAPER_REF)
    return written


# The item info window (task item-info-paper-frame): DS2 shows an item's name and buttons on a small paper
# pop-up (capture 019); the port's pop-up is GemRB's item info window (demo GUIINV.chu window 5, 513x481, shown by
# InventoryCommon.UpdateItemDisplay). DSITEMI, its background, is a paper sheet assembled from the DSPAP pieces at
# that size. gemrb/GUIScripts/darksun/DSItemInfo.py sets it.
ITEM_INFO_REF = 'DSITEMI'
ITEM_INFO_SIZE = (513, 481)

# The inventory's paper sheet (task inventory-paper-sheet): DS2 draws the figure on a cream paper sheet (captures
# 011-015). DSINVPAP is a sheet assembled from the DSPAP pieces the size of the dark square the demo GUIINV.chu
# window 2 (800x600) draws round the paper doll: x, y, w, h in the window, measured on a shot.
# gemrb/GUIScripts/darksun/GUIINV.py moves the paper doll button (control 50) onto it and sets it as its background.
INV_PAPER_REF = 'DSINVPAP'
INV_PAPER_FRAME = (305, 71, 188, 199)


# The loot window (task loot-window-bone-frame): GemRB's container window (Container.py, GUIW window 8) shows the
# pile in a 3 x 2 grid, the bone frame's own grid, and beside it the PC's backpack (2 x 2, scrolled), gold and
# encumbrance; DS2's loot window (capture 018) shows the pile only. DSLOOT, the window's background, is the
# bone frame (DSBONE) for the pile and, LOOT_GAP px to its right, a second copy for the backpack: its third
# slot column is covered with the frame's grey fill, room for the backpack's scroll bar and the labels (a
# wider frame tiled from the DSBON pieces showed steps and seams at every join, see ds2-captures).
# At SCALE: slot columns' x and rows' y per game (measured on DSBONE; DS1's is the 3D render, art/ui3d),
# LOOT_SLOT a slot's inner size. gemrb/GUIScripts/darksun/DSLoot.py places the buttons on the same numbers.
LOOT_REF = 'DSLOOT'
LOOT_SLOTS = {'ds1': ((108, 169, 239), (69, 135)), 'ds2': ((111, 177, 243), (72, 138))}
LOOT_SLOT = (54, 51)
LOOT_GAP = 12


def loot_window(bone, pieces, game):
    """-> the DSLOOT image: `bone` (DSBONE at SCALE) twice, LOOT_GAP px apart, the second one's third slot
    column covered with the frame's fill (DSBON piece C) to leave room for a scroll bar and the labels."""
    from PIL import Image
    w, h = bone.size
    right = bone.copy()
    xs, ys = LOOT_SLOTS[game]
    sw, sh = LOOT_SLOT
    fill = pieces['C']
    x0, y0, x1, y1 = xs[2] - 4, ys[0] - 4, xs[2] + sw + 4, ys[1] + sh + 4
    for y in range(y0, y1, fill.height):
        for x in range(x0, x1, fill.width):
            right.paste(fill.crop((0, 0, min(fill.width, x1 - x), min(fill.height, y1 - y))), (x, y))
    out = Image.new('RGBA', (2 * w + LOOT_GAP, h), (0, 0, 0, 0))
    out.alpha_composite(bone, (0, 0))
    out.alpha_composite(right, (w + LOOT_GAP, 0))
    return out


def main(game_dir, out_dir):
    art = panel_art(game_dir)
    for ref, (w, h) in SIZES.items():
        nine_slice(art, w, h).save(os.path.join(out_dir, ref.lower() + '.png'))
    frames(game_dir, out_dir)          # paper/bone frame art for the loot and note windows
    continue_button(game_dir, out_dir)


def continue_button(game_dir, out_dir):
    """The game's stone button face (BUTTONS) -> DSDLGBTN.bam, the dialog's continue/end button
    (GUIW window 9, placed by DSDialogUI): nine-sliced to CONT_BTN at scale 2; frames up, pressed, disabled."""
    import storeui
    res = GFF(game_file(game_dir, 'RESOURCE.GFF'))
    bmp = button_bmp(res)
    face = ui3d.swap(res, bmp, storeui._bmp(res, dsimg.palette(res.get('PAL ', 1000)), bmp))
    up = nine_slice(face, *CONT_BTN, scale=2)
    storeui._write_bam(os.path.join(out_dir, CONT_BAM.lower() + '.bam'),
                       [up, storeui._pressed(up), storeui._disabled(up)])


if __name__ == '__main__':
    main(sys.argv[1], sys.argv[2])
