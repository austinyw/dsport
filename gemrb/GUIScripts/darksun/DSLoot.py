# Dark Sun port: the loot (container) window in DS2's bone frame (task loot-window-bone-frame).
#
# DS2 shows a pile's items in six slots, 3 x 2, inside a frame of lashed bones (capture 018 in
# .okf/reference/ds2-captures.md). GemRB opens a pile with the shared Container.py (GUIW window 8 of the
# demo's window pack): ground items are controls 0-5 in the same 3 x 2 grid, and beside them the PC's
# backpack (10-13, 2 x 2), the two scroll bars (52 ground, 53 backpack), gold (0x10000036), encumbrance
# (0x10000045/46), the container icon (50) and Done (51). Container.py keeps working unchanged: after its
# OpenContainerWindow we only move those controls onto DSLOOT (tools/dialogui.py loot_window: the bone frame
# for the pile, a second copy for the backpack with its third slot column left as room for the scroll bar,
# labels and Done). DS2's window has no backpack half; GemRB's needs it to drop items into a pile.
import GemRB
import Container
import DSUIMix
from GUIDefines import *
from ie_restype import RES_ARE, RES_BAM, RES_PNG

ALIAS = "WIN_LOOT"
BG = "DSLOOT"
W, H, GAP = 411, 255, 12                       # one bone frame at dialogui.SCALE; dialogui.LOOT_GAP
SLOT = (54, 51)                                # dialogui.LOOT_SLOT
SLOTS = {"ds1": ((108, 169, 239), (69, 135)),  # dialogui.LOOT_SLOTS: slot columns' x, rows' y
         "ds2": ((111, 177, 243), (72, 138))}
GOLD_H = 20                                    # the gold label over the backpack scroll bar
DONE_H = 24                                    # the Done button under the backpack scroll bar
GOLD, WEIGHT, LIMIT = 0x10000036, 0x10000045, 0x10000046
BAR_W = 20                                     # DSSCRL's width (tools/storeui.py SCRL_W)
BACKPACK = 54                                  # the demo's backpack icon (the encumbrance labels' parent)
_orig = {}


def _game():
	return "ds2" if GemRB.HasResource("D2RG01", RES_ARE) else "ds1"


def _ds_bar(win, cid):
	"""Swap the CHU scroll bar `cid` for a DS stone one (DSUIMix.SCROLLBAR, as the store and text areas
	use) under the same id, so Container.py's GetControl(cid) / SetVarAssoc keep working. -> the bar."""
	old = win.GetControl(cid)
	if not old or not GemRB.HasResource(DSUIMix.SCROLLBAR[0], RES_BAM):
		return old
	frame = dict(old.GetFrame(), w=BAR_W)
	GemRB.RemoveView(old, True)
	view = GemRB.CreateView(cid, IE_GUI_SCROLLBAR, frame, DSUIMix.SCROLLBAR)
	sb = win.AddSubview(view)
	GemRB.RemoveScriptingRef(view)            # as Window.CreateSubview: the id now lives in the window's group
	sb.OnChange(Container.RedrawContainerWindow)
	return sb


def Dress(win):
	"""Lay the open container window out over the bone frames (a no-op without the DSLOOT art)."""
	if not win or not GemRB.HasResource(BG, RES_PNG):
		return
	win.AddAlias(ALIAS)
	sw, sh = GemRB.GetSystemVariable(SV_WIDTH), GemRB.GetSystemVariable(SV_HEIGHT)
	ww = 2 * W + GAP
	win.SetFrame({"x": (sw - ww) // 2, "y": sh - DSUIMix.CONSOLE_H - H, "w": ww, "h": H})
	msg = GemRB.GetView("MSGWIN")   # the stock container code hides the log: a hole in the console
	if msg:
		msg.SetVisible(True)
	win.SetBackground(BG)
	xs, ys = SLOTS[_game()]
	sw_, sh_ = SLOT
	for i in range(6):                          # the pile, in the frame's own 3 x 2 slots
		b = win.GetControl(i)
		if b:
			b.SetFrame({"x": xs[i % 3], "y": ys[i // 3], "w": sw_, "h": sh_})
			b.SetFlags(IE_GUI_BUTTON_NO_IMAGE, OP_OR)   # the bone frame draws the slot; the item icon stays
	r = W + GAP                                 # the backpack frame's left edge
	for i in range(4):                          # the backpack, in its first two slot columns
		b = win.GetControl(10 + i)
		if b:
			b.SetFrame({"x": r + xs[i % 2], "y": ys[i // 2], "w": sw_, "h": sh_})
			b.SetFlags(IE_GUI_BUTTON_NO_IMAGE, OP_OR)
	top, bottom = ys[0], ys[1] + sh_
	col = r + xs[2] - 4                         # the grey column left where the third slots were
	colw = sw_ + 8
	sb = _ds_bar(win, 52)                       # pile scroll bar: right of its third column, before the pole
	if sb:
		f = sb.GetFrame()
		sb.SetFrame({"x": xs[2] + sw_ + 3, "y": top, "w": f["w"], "h": bottom - top})
	sb = _ds_bar(win, 53)                       # backpack scroll bar: the column's right edge
	if sb:
		sbw = sb.GetFrame()["w"]
		sb.SetFrame({"x": col + colw - sbw, "y": top + GOLD_H, "w": sbw, "h": bottom - top - GOLD_H - DONE_H - 4})
	lab = win.GetControl(GOLD)
	if lab:
		lab.SetFrame({"x": col, "y": top, "w": colw, "h": 16})   # the full column: 5000 needs it
	# hidden: the container type icon (no room), the backpack icon (54: Container.py shades it when the
	# backpack is full; left in place it lay over the pile frame's top bar, above the scroll bar) and the
	# encumbrance labels (Container.py gives them the NUMBER font, which draws nothing here); DS2's loot
	# window shows none of them
	for cid in (50, BACKPACK, WEIGHT, LIMIT):
		c = win.GetControl(cid)
		if c:
			c.SetVisible(False)
	done = win.GetControl(51)                   # Done: the demo's art is missing (no picture), so a text button
	if done:
		done.SetFlags(IE_GUI_BUTTON_NO_IMAGE, OP_OR)
		done.SetText("Done")
		done.SetFrame({"x": col, "y": bottom - DONE_H, "w": colw, "h": DONE_H})


def _bars():
	"""Show a scroll bar only when its list overflows its slots (a pile of 6 or fewer has nothing to scroll)."""
	win = Container.ContainerWindow
	if not win:
		return
	cont = GemRB.GetContainer(0)
	pc = GemRB.GameGetFirstSelectedPC()
	for cid, n, slots in ((52, cont["ItemCount"] if cont else 0, 6), (53, len(GemRB.GetSlots(pc, 0x8000)), 4)):
		sb = win.GetControl(cid)
		if sb:
			sb.SetVisible(n > slots)


def _open():
	_orig["OpenContainerWindow"]()
	Dress(Container.ContainerWindow)
	_orig["UpdateContainerWindow"]()            # set the new bars' ranges (SetVarAssoc) as the stock open did
	_bars()


def _update():
	_orig["UpdateContainerWindow"]()
	_bars()


def Install():
	"""Called once by DSUIMix.Install (Game.EnterGame)."""
	for name, fn in (("OpenContainerWindow", _open), ("UpdateContainerWindow", _update)):
		if name not in _orig:
			_orig[name] = getattr(Container, name)
			setattr(Container, name, fn)
