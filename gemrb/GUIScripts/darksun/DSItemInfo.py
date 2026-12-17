# Dark Sun port: the item info window on paper (task item-info-paper-frame).
#
# DS2 shows an item's name and buttons on a small paper pop-up (capture 019 in .okf/reference/ds2-captures.md).
# The port's pop-up is GemRB's item info window (demo GUIINV.chu window 5, 513x481: name, icons, the description
# text area and three buttons), filled by InventoryCommon.UpdateItemDisplay. The build writes a paper sheet of
# that size as DSITEMI (tools/dialogui.py, from the DSPAP pieces); this module wraps UpdateItemDisplay to put the
# window on it, in DS2's dark red ink, the description kept inside the paper's rims with its scroll bar.
import GemRB
import InventoryCommon
from GUIDefines import *
from ie_restype import RES_PNG

BG = "DSITEMI"
W, H = 513, 481                  # dialogui.ITEM_INFO_SIZE: the CHU window's size
INK = {'r': 113, 'g': 12, 'b': 0, 'a': 255}       # DS2's text on paper (DSNote.INK)
LABELS = (0x0fffffff, 0x10000000, 0x1000000b)    # title, item name, "not identified"
TEXT, SCROLL, NAME = 5, 6, 0x10000000
NAME_FRAME = {'x': 42, 'y': 111, 'w': 274, 'h': 18}   # stock 26,111 290x18: lined up with the text
TEXT_FRAME = {'x': 42, 'y': 132, 'w': 402, 'h': 286}   # stock 23,132 435x286: into the paper's 36 px rim
SCROLL_X = 450                   # stock 480: on the torn right rim
_orig = {}


def Dress(win):
	"""Put the item info window `win` on the paper sheet (a no-op without the DSITEMI art or at another size)."""
	if not win or not GemRB.HasResource(BG, RES_PNG):
		return False
	f = win.GetFrame()
	if (f['w'], f['h']) != (W, H):
		return False
	win.SetBackground(BG)
	for cid in LABELS:
		lab = win.GetControl(cid)
		if lab:
			lab.SetColor(INK)
	name = win.GetControl(NAME)
	if name:
		name.SetFrame(NAME_FRAME)
	ta = win.GetControl(TEXT)
	if ta:
		ta.SetColor(INK, TA_COLOR_NORMAL)    # before the text is set: the markup takes it then
		ta.SetFrame(TEXT_FRAME)
	sb = win.GetControl(SCROLL)
	if sb:
		sf = sb.GetFrame()
		sb.SetFrame({'x': SCROLL_X, 'y': sf['y'], 'w': sf['w'], 'h': sf['h']})
	return True


def _display(Window, slotItem, itemtype):
	Dress(Window)
	_orig["UpdateItemDisplay"](Window, slotItem, itemtype)


def Install():
	"""Called once by DSUIMix.Install (Game.EnterGame)."""
	if "UpdateItemDisplay" not in _orig:
		_orig["UpdateItemDisplay"] = InventoryCommon.UpdateItemDisplay
		InventoryCommon.UpdateItemDisplay = _display
