# Dark Sun port: notes on DS2's paper sheet (task note-window-paper-frame).
#
# DS2 shows a note (Matthias' orders to Bakula, a journal page, a letter) on a full-width torn parchment
# sheet with dark red text when its item is used (capture 020 in .okf/reference/ds2-captures.md). The build
# reads each note's text from the item's USE handler (tools/notes.py) into override/dsnotes.2da (item resref
# -> strref) and writes the sheet as DSNOTE (tools/dialogui.py, RESOURCE.GFF BMP 12001 at 3x).
#
# GemRB runs no script when an inventory item is used, so the note is read from the item's info window
# (right click in the inventory, InventoryCommon.UpdateItemDisplay): its right button, which has nothing to
# do for such an item, becomes Read and opens the note here. Done, Esc or Enter closes it.
import GemRB
import InventoryCommon
from GUIDefines import *
from ie_restype import RES_2DA, RES_PNG
import DSUIMix

ALIAS = "WIN_NOTE"
WIN_ID = DSUIMix.WINDOW_IDS[ALIAS]
BG = "DSNOTE"
TABLE = "dsnotes"
W, H = 876, 525                  # DSNOTE: the 292x175 sheet at dialogui.SCALE
PAD_X, PAD_TOP, PAD_BOTTOM = 54, 42, 84
TEXT_ID, DONE_ID = 1, 2
INK = {'r': 113, 'g': 12, 'b': 0, 'a': 255}       # DS2's note text (capture 020)
READ_BUTTON = 9                  # the info window's right button (InventoryCommon.UpdateItemDisplay)
_orig = {}


def NoteRef(resref):
	"""-> the strref of the note an item shows, or None."""
	if not GemRB.HasResource(TABLE, RES_2DA):
		return None
	tab = GemRB.LoadTable(TABLE)
	row = tab.GetRowIndex(resref.upper())
	if row is None or row < 0:           # None: no such row
		return None
	return tab.GetValue(row, 0)


def Open(strref):
	"""Show note `strref` on the paper sheet, modal (a no-op without the DSNOTE art)."""
	if GemRB.GetView(ALIAS) or not GemRB.HasResource(BG, RES_PNG):
		return
	sw, sh = GemRB.GetSystemVariable(SV_WIDTH), GemRB.GetSystemVariable(SV_HEIGHT)
	win = GemRB.CreateView(WIN_ID, 255, {'x': (sw - W) // 2, 'y': (sh - H) // 2, 'w': W, 'h': H})
	win.AddAlias(ALIAS)
	win.SetBackground(BG)
	ta = DSUIMix.TextArea(win, TEXT_ID, PAD_X, PAD_TOP, W - 2 * PAD_X, H - PAD_TOP - PAD_BOTTOM)
	ta.SetColor(INK, TA_COLOR_NORMAL)        # before any text (see DSJournal: the markup needs a colour)
	ta.SetText(strref)
	win.SetEventProxy(ta)                    # the wheel scrolls a long note anywhere on the sheet
	b = win.CreateButton(DONE_ID, W - PAD_X - 120, H - PAD_BOTTOM + 18, 120, 30)
	b.SetFlags(IE_GUI_BUTTON_NO_IMAGE, OP_OR)
	b.SetFont("NORMAL")
	b.SetText("Done")
	b.SetColor(INK)                          # as DSJournal's tabs
	b.OnPress(Close)
	b.MakeEscape(True)
	b.MakeDefault(True)
	win.ShowModal(MODAL_SHADOW_GRAY)
	print("[DSNote] open %d" % strref)


def Close():
	win = GemRB.GetView(ALIAS)
	if win:
		win.Close()
	print("[DSNote] closed")


def _display(Window, slotItem, itemtype):
	_orig["UpdateItemDisplay"](Window, slotItem, itemtype)
	ref = NoteRef(slotItem["ItemResRef"]) if itemtype & 1 else None   # 1: the PC's own inventory
	b = Window.GetControl(READ_BUTTON) if ref is not None else None
	if not b:
		return
	b.SetFlags(IE_GUI_BUTTON_PICTURE, OP_SET)
	b.SetState(IE_GUI_BUTTON_ENABLED)
	b.SetText("Read")

	def read():
		Window.Close()
		Open(ref)
	b.OnPress(read)


def Install():
	"""Called once by DSUIMix.Install (Game.EnterGame)."""
	if "UpdateItemDisplay" not in _orig:
		_orig["UpdateItemDisplay"] = InventoryCommon.UpdateItemDisplay
		InventoryCommon.UpdateItemDisplay = _display
